import geopandas as g
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from pathlib import Path

Path('figures').mkdir(exist_ok=True)
ink, muted, teal, rust = '#102e40','#4f6471','#006c72','#b64824'
plt.rcParams.update({'font.family':'DejaVu Sans','text.color':ink})
t = g.read_file('.cache/map.geojson')
t['rate'] = t['sum']/t['size']
t['bin'] = pd.cut(t.rate,[0,.6,.7,.8,.9,1.01],right=False,labels=False)
t.loc[t['size']<30,'bin'] = 5
t.loc[t['size'].isna(),'bin'] = 6
palette = ['#bf492d','#ee9162','#f8dba5','#62b8ad','#00656c','#dbe1e5','#fafbfc']
labels = ['Below 60%', '60 to <70%', '70 to <80%', '80 to <90%', '90% or more','1–29 records','No records']
fig = plt.figure(figsize=(11,8.4),facecolor='#fafbfc')
ax = fig.add_axes([.27,.085,.73,.87])
for i,color in enumerate(palette):
    t[t.bin==i].plot(ax=ax,color=color,edgecolor='#ffffff' if i<5 else '#657884',
                    hatch='////' if i==5 else None,linewidth=.45)
g.GeoSeries([t.geometry.union_all()]).boundary.plot(ax=ax,color=ink,linewidth=.85)
ax.set_axis_off()
ax.margins(.016)
ax.plot([496000,501000],[4415050]*2,color=ink,lw=2)
ax.text(498500,4415550,'5 km',ha='center',fontsize=12)
ax.text(502000,4416600,'↑ N',fontsize=14,ha='center')
for code,xy in [('42101001203',(474800,4421300)),('42101017701',(497000,4425500))]:
    row=t[t.GEOID==code].iloc[0]
    point=row.geometry.representative_point()
    ax.scatter(point.x,point.y,s=48,color=ink,edgecolor='white',zorder=4)
    ax.annotate(f'Tract {int(code[5:9])}.{code[-2:]}\n{row.rate:.1%}',(point.x,point.y),
                xytext=xy,fontsize=13,weight='bold',va='center',
                arrowprops={'arrowstyle':'-','color':ink,'lw':1.2},bbox=dict(fc='#fafbfc',ec='none',pad=2))
fig.text(.04,.91,'PHILADELPHIA    /    2024–2025',fontsize=13,color=teal,weight='bold')
fig.text(.04,.795,'False alarms by\ncensus tract',fontsize=24,weight='bold')
fig.text(.04,.704,'Share of recorded fires\nand false alarms',fontsize=15)
for i,(color,label) in enumerate(zip(palette,labels)):
    y=.623-i*.059-(.022 if i>=5 else 0)
    fig.add_artist(Rectangle((.04,y),.037,.035,fc=color,ec='#657884' if i>=5 else 'none',
                             hatch='////' if i==5 else None,transform=fig.transFigure))
    fig.text(.092,y+.017,label,va='center',fontsize=14)
fig.text(.04,.043,'Source: Philadelphia Fire Department, Stat360  •  U.S. Census Bureau, TIGER/Line 2023',color=muted,fontsize=12)
fig.savefig('figures/false-alarm-map.png',dpi=210)
plt.close(fig)

s = pd.read_csv('.cache/scores.csv',index_col=0)
fig,ax = plt.subplots(figsize=(10,4.6))
fig.subplots_adjust(left=.36,right=.90,top=.78,bottom=.24)
fig.text(.035,.88,'How well did each model rank 2025 incidents?',fontsize=19,weight='bold')
names = ['M1   Weather + certificates','M2   Add tract demographics','M3   Add calendar + location']
for y,(name,auc) in enumerate(zip(names,s.auc)):
    color = teal if y==1 else ink
    ax.plot([.5,auc],[y,y],lw=3,color='#b9d9d7')
    ax.scatter(auc,y,s=145,color=color,zorder=3)
    ax.text(auc+.008,y,f'{auc:.4f}',va='center',fontsize=14,color=color,weight='bold')
    ax.text(.494,y,name,ha='right',va='center',fontsize=13,color=color)
ax.set(xlim=(.5,.72),ylim=(2.5,-.5),yticks=[],xticks=[.5,.55,.60,.65,.70])
ax.grid(axis='x',color='#dae3e7')
ax.spines[:].set_visible(False)
ax.tick_params(length=0,labelsize=12,colors=muted)
fig.text(.035,.046,'ROC-AUC  •  0.50 = chance ranking  •  Source: Stat360 linked sample, trained on 2024',fontsize=12,color=muted)
fig.savefig('figures/model-comparison.png',dpi=200)
