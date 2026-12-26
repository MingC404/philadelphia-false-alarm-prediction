"""Construct one row per eligible incident. No incident rows leave .cache."""
import io, json, os
from pathlib import Path
import pandas as pd
import geopandas as g

c = Path('.cache')
tract = g.read_file('zip://.cache/tract.zip',
                    columns=['GEOID']).to_crs(26918)
tract = tract[tract.GEOID.str.startswith('42101')].set_index('GEOID')
assert len(tract) == 408 and tract.index.is_unique
acs = {}
for code, nums in {'b01003':[1], 'b02001':[3], 'b15003':[1,22],
                   'b19013':[1], 'b23025':[3,5]}.items():
    with open(c/code, 'rb') as f:
        data = io.BytesIO(next(f) + b''.join(row for row in f if row.startswith(b'1400000US42101')))
    a = pd.read_csv(data, sep='|', index_col=0)
    a.index = a.index.str[-11:]
    for n in nums:
        v = a[f'{code.upper()}_E{n:03}']
        acs[code,n] = v.where(v >= 0)
tract['income'] = acs['b19013',1] / 10000
tract['ba'] = acs['b15003',22] / acs['b15003',1]
tract['black'] = acs['b02001',3] / acs['b01003',1]
tract['unemployed'] = acs['b23025',5] / acs['b23025',3]
if 'ALARM_DATA' in os.environ:
    src = Path(os.environ['ALARM_DATA'])
    buildings = g.read_file(src/'LI_BUILDING_FOOTPRINTS.shp', columns=['bin'])
    cert = pd.read_csv(src/'BUILDING_CERT_SUMMARY.csv', dtype=str,
                       usecols=['structure_id','fire_alarm_status'])
    joined = buildings.merge(cert, left_on='bin', right_on='structure_id').to_crs(26918)
    matches = joined.sjoin(tract[['geometry']], predicate='intersects')
    active = matches.fire_alarm_status.eq('Active').fillna(False).groupby(matches.GEOID).mean()
    print('matched footprints, tract pairs',len(joined),len(matches))
    active.rename('active').to_csv('active.csv')
tract['active'] = pd.read_csv('active.csv',index_col=0,dtype={'GEOID':str}).active
print('tracts', tract.count())
rows = []
for path in sorted(c.glob('fire*.json')):
    for item in json.loads(path.read_bytes())['features']:
        a = item['attributes']
        p = item.get('geometry') or {}
        rows.append((a['objectid'],a['incident_year'],a['alarm_date_time'],
                     a['incident_type_category'],p.get('x'),p.get('y')))
df = pd.DataFrame(rows,columns=['id','year','time','type','x','lat'])
assert len(df)==123672 and df.id.is_unique
df['date'] = pd.to_datetime(df.time,unit='ms').dt.normalize()
assert (df.date.dt.year==df.year).all()
print(df.groupby('year').date.agg(['min','max','nunique','size']))
df = df[df.type.isin(['1 - Fire','7 - False Alarm & False Call'])].copy()
df['y'] = df.type.str.startswith('7').astype(int)
print('eligible',df.groupby('year').y.agg(['sum','size']),df.x.isna().sum())
# Count both categories before any spatial or complete-case exclusion.
quarter = df.groupby(['year', df.date.dt.quarter.rename('quarter')]).y.agg(['sum','size'])
assert set(quarter.index) == {(y,q) for y in (2024,2025) for q in range(1,5)}
print(quarter, quarter.groupby(level='quarter').sum())
quarter.to_csv(c/'quarters.csv')
df = df.dropna(subset=['x','lat'])

events = g.GeoDataFrame(df,geometry=g.points_from_xy(df.x,df.lat),crs=4326).to_crs(26918)
events = events.sjoin(tract,how='left',predicate='within')
assert events.id.is_unique
print('unmatched',events.GEOID.isna().sum())
counts = events.groupby('GEOID').y.agg(['sum','size'])
tract.join(counts).to_file(c/'map.geojson',driver='GeoJSON')
print(counts.describe(),(counts['size'] < 30).sum(), counts['sum'].sum())
wx = pd.read_csv(c/'wx',parse_dates=['valid'],na_values=['M'])
wx['p01i'] = wx.p01i.replace('T',0).astype(float)
wx = wx.dropna().sort_values('valid').drop_duplicates('valid')
events = pd.merge_asof(events.sort_values('date'),wx,on=None,left_on='date',right_on='valid',
                       tolerance=pd.Timedelta('4h'),allow_exact_matches=False)
events['weekend'] = (events.date.dt.day_of_week >= 5).astype(int)
events['quarter'] = events.date.dt.quarter
def project(x,y):
    return g.GeoSeries(g.points_from_xy(x,y),crs=4326).to_crs(26918)
events['km'] = events.geometry.distance(project([-75.165222],[39.952583]).iloc[0])/1000
stations = pd.DataFrame([r['geometry'] for r in json.loads((c/'stations.json').read_bytes())['features']])
print('stations',len(stations))
events['near'] = (events.geometry.distance(project(stations.x,stations.y).union_all()) <= 100/0.3).astype(int)
model = events['year y tmpf p01i sknt active income ba black unemployed weekend quarter near km'.split()]
print(model.isna().sum(),model.dropna().groupby('year').y.agg(['sum','size','mean']))
model.dropna().to_csv(c/'model.csv',index=False)
