"""Download public inputs. Cache each page so interrupted downloads can resume."""
import json, urllib.request, urllib.parse, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

cache = Path('.cache')
cache.mkdir(exist_ok=True)

def get(name, url):
    target = cache / name
    if not target.exists():
        for i in range(5):
            try:
                with urllib.request.urlopen(url, timeout=120) as r:
                    data = r.read()
                if name.endswith('.json'):
                    assert 'features' in json.loads(data), data[:300]
                target.write_bytes(data)
                break
            except Exception:
                if i == 4:
                    raise
                time.sleep(2**i)
    return target

base = 'https://services.arcgis.com/fLeGjb7u4uXqeF9q/ArcGIS/rest/services/stat360_fire_incidents/FeatureServer/0/query?'
def page(offset):
    args = dict(where='incident_year IN (2024,2025)', outFields='objectid,alarm_date_time,incident_year,incident_type_category',
                orderByFields='objectid', resultOffset=offset, resultRecordCount=2000, outSR=4326, f='json')
    return get(f'fire{offset}.json', base + urllib.parse.urlencode(args))

if __name__ == '__main__':
    get('stations.json', 'https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/Fire_Dept_Facilities/FeatureServer/0/query?where=1%3D1&outSR=4326&f=json')
    with ThreadPoolExecutor(4) as pool:
        files = list(pool.map(page, range(0,124000,2000)))
    assert not json.loads(files[-1].read_bytes()).get('exceededTransferLimit')
    get('tract.zip', 'https://www2.census.gov/geo/tiger/TIGER2023/TRACT/tl_2023_42_tract.zip')
    get('wx', 'https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=PHL&data=tmpf&data=p01i&data=sknt&year1=2023&month1=12&day1=30&year2=2026&month2=1&day2=1&tz=Etc%2FUTC&format=onlycomma&report_type=3&report_type=4')
    def table(code):
        get(code, 'https://www2.census.gov/programs-surveys/acs/summary_file/2023/table-based-SF/data/5YRData/acsdt5y2023-' + code + '.dat')
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(table, ['b01003','b02001','b15003','b19013','b23025']))
