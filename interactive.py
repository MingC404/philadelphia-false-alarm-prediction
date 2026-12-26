"""Render aggregate-only chart fragments for Quarto, without a tile or JS service."""
from pathlib import Path
from html import escape
import pandas as pd
import geopandas as g

cache = Path('.cache')

def save(name, markup):
    (cache / (name + '.md')).write_text('```{=html}\n' + markup + '\n```\n', encoding='utf8')

def tip(title, *lines):
    value = escape(' | '.join((title, *lines)))
    return f'data-tip="{value}" aria-label="{value}"'

q = pd.read_csv(cache/'quarters.csv').groupby('quarter').sum(numeric_only=True)
alarms, total = q['sum'].sum(), q['size'].sum()
assert (alarms, total) == (60542, 78428)
bar = []
for label, n in [('False alarms',alarms), ('Fires',total-alarms)]:
    share = n/total
    info = tip(label, f'{n:,} records ({share:.1%})', f'{total:,} eligible records')
    bar.append(f'<button {info} style="width:{share:%}">{share:.1%}</button>')
save('mix', '<div class="mix">' + ''.join(bar) + '</div>'
     '<div class="ends"><span>False alarms</span><span>Fires</span></div>')

plot = []
for tick in range(0,101,25):
    plot.append(f'<div class="tick" style="bottom:{tick}%"><span>{tick}%</span></div>')
for i, row in q.iterrows():
    k, n = row['sum'], row['size']
    share = k/n
    info = tip(f'Q{i} · 2024 and 2025', f'{k:,} false alarms', f'{n:,} eligible records', f'{share:.1%} false alarms')
    plot.append(f'<button {info} style="height:{share:%}"><b>{share:.1%}</b><span>Q{i}</span></button>')
save('season','<div class="quarters">'+''.join(plot)+'</div>')

tracts = g.read_file(cache/'map.geojson')
assert len(tracts)==408 and tracts['size'].sum()==78263 and tracts['sum'].sum()==60484
x0, y0, x1, y1 = tracts.total_bounds
def path(poly):
    # Keep every vertex. Flip the projected northing for SVG screen coordinates.
    def ring(r):
        return 'M' + ' '.join(f'{(x-x0)/30:.2f},{(y1-y)/30:.2f}' for x,y in r.coords) + 'Z'
    return ''.join(ring(r) for r in [poly.exterior, *poly.interiors])

colors = ['#d9e7f1','#a5cbdc','#62a8bd','#227e94','#06485f','url(#hatch)','#e7e6e3']
labels = ['<60%', '60–<70%', '70–<80%', '80–<90%', '90–100%', '1–29 records', 'No records']
legend = ''.join(f'<span><i style="background:{color}"></i>{escape(label)}</span>'
                 for color,label in zip(colors,labels))
shapes = []
options = []
for row in tracts.sort_values('GEOID').itertuples():
    n = int(row.size) if pd.notna(row.size) else 0
    k = int(row.sum) if n else 0
    name = f'{int(row.GEOID[5:9])}.{row.GEOID[-2:]}'.removesuffix('.00')
    idx = 6 if not n else 5 if n<30 else sum(k/n >= v for v in [.6,.7,.8,.9])
    rate = f'{k/n:.1%} false alarms' if n else 'Rate unavailable'
    if 0<n<30:
        rate += ' · small sample'
    info = tip('Tract '+name, rate, f'{k:,} false alarms', f'{n:,} eligible records')
    shapes.append(f'<path id="t{row.GEOID}" {info} fill="{colors[idx]}" d="{path(row.geometry)}"/>')
    options.append(f'<option value="t{row.GEOID}">{name}</option>')
save('spatial', f"""
<div class="key">{legend}</div>
<div class="geoview">
<svg viewBox="-4 -4 {(x1-x0)/30+8} {(y1-y0)/30+8}" aria-label="Philadelphia false alarm shares by tract">
<defs><pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse">
<rect width="10" height="10" fill="#fafafa"/><path d="M0 10L10 0" stroke="#878e91" stroke-width="3"/>
</pattern></defs>
<g fill-rule="evenodd">{''.join(shapes)}</g>
</svg>
<label>Find a tract <select id="tract"><option value="">Select</option>{''.join(options)}</select></label>
</div>""")

scores = pd.read_csv(cache/'scores.csv',index_col=0)
rows = []
for (model, s), label in zip(scores.iterrows(), ['Weather + certificates','Add tract characteristics','Add calendar + location']):
    info = tip(model+' · 2025 test', f'ROC-AUC {s.auc:.4f}', f'Brier score {s.brier:.4f}', '39,922 eligible test records')
    rows.append(f'<button {info}><span>{model} · {label}</span>'
                f'<i style="--position:{(s.auc-.5)/.2:%}"></i><b>{s.auc:.4f}</b></button>')
save('auc','<div class="scores">'+''.join(rows)+
     '<div class="scale"><span>0.50</span><span>0.55</span><span>0.60</span><span>0.65</span><span>0.70</span></div></div>')
