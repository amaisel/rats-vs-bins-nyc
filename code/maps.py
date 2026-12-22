# DRAFT neighborhood maps. Run after prep.py. Usage: python3 maps.py <data dir> <out dir>
import sys,pandas as pd,geopandas as gpd,numpy as np,matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt; from matplotlib.colors import LinearSegmentedColormap
D,O=sys.argv[1:3]
r=pd.read_parquet(D+'/r.parquet',columns=['date','descriptor','nta2020']); i=pd.read_parquet(D+'/i.parquet',columns=['date','inspection_type','result','nta2020'])
n=gpd.read_file(D+'/nta.geojson').to_crs(2263); n=n[['nta2020','ntaname','boroname','ntatype','geometry']]
r=r[(r.descriptor=='Rat Sighting')]; i=i[i.inspection_type=='Initial'].copy(); i['rat']=i.result.str.contains('Rat Activity',na=False)
# Jan-Nov only, because Dec 2026 is incomplete
r=r[r.date.dt.month<=11]; i=i[i.date.dt.month<=11]
r['y']=r.date.dt.year; i['y']=i.date.dt.year
s=r.groupby(['nta2020','y']).size().unstack(fill_value=0); g=i.groupby(['nta2020','y']).rat.agg(['sum','size']).unstack(fill_value=0)
print('CITY sightings Jan-Nov',r.groupby('y').size().to_dict()); print('CITY initial fail share',i.groupby('y').rat.mean().round(3).to_dict())
P={'2018-19':[2018,2019],'2022-23':[2022,2023],'2025-26':[2025,2026]}
t=pd.DataFrame(index=n.nta2020)
for k,y in P.items():
    t['sight_'+k]=s.reindex(t.index).fillna(0)[y].mean(axis=1)
    t['insp_'+k]=g['size'].reindex(t.index).fillna(0)[y].sum(axis=1); t['fail_'+k]=g['sum'].reindex(t.index).fillna(0)[y].sum(axis=1)/t['insp_'+k].replace(0,np.nan)
m=n.merge(t.reset_index(),on='nta2020')
C=LinearSegmentedColormap.from_list('d',['#2a78d6','#f0efec','#e34948'])
f,ax=plt.subplots(2,2,figsize=(12,12.5),facecolor='#fcfcfb')
for c,(a,b,l) in enumerate([('2018-19','2022-23','2018–19 to 2022–23'),('2022-23','2025-26','2022–23 to 2025–26')]):
    okS=(m.ntatype=='0')&(m['sight_'+a]+m['sight_'+b]>=20); okI=(m.ntatype=='0')&(m['insp_'+a]>=100)&(m['insp_'+b]>=100)
    m['dS'+str(c)]=np.where(okS,np.log2((m['sight_'+b]+1)/(m['sight_'+a]+1)),np.nan); m['dI'+str(c)]=np.where(okI,100*(m['fail_'+b]-m['fail_'+a]),np.nan)
    for row,(v,lim,ti,cl) in enumerate([('dS'+str(c),1.5,'311 rat sightings','change, log2 (1 = doubled, −1 = halved)'),('dI'+str(c),20,'Initial inspections finding rats','change, percentage points')]):
        x=ax[row,c]; m.plot(column=v,cmap=C,vmin=-lim,vmax=lim,ax=x,edgecolor='#fcfcfb',linewidth=.4,missing_kwds={'color':'#d9d8d4'},legend=True,legend_kwds={'orientation':'horizontal','shrink':.55,'pad':.01,'label':cl}); x.set_axis_off(); x.set_title(f'{ti}\n{l}',fontsize=11,loc='left',color='#0b0b0b')
f.suptitle('DRAFT: where rat complaints and inspection findings rose (red) and fell (blue)',x=.06,ha='left',fontsize=14)
f.text(.06,.015,'Jan–Nov of each year. Gray: parks, or too few sightings (<20/yr combined) or inspections (<100 per period). Raw changes, not adjusted for reporting habits or for which buildings were inspected.',fontsize=8.5,color='#52514e')
f.savefig(O+'/draft-change-maps.png',dpi=130)
m.drop(columns='geometry').round(3).to_csv(O+'/nta-change-table.csv',index=False)
for c in (0,1): print('corr sightings vs inspections',c,m[['dS%d'%c,'dI%d'%c]].corr(method='spearman').iloc[0,1].round(2),'n rose/fell S',(m['dS%d'%c]>0).sum(),(m['dS%d'%c]<0).sum(),'I',(m['dI%d'%c]>0).sum(),(m['dI%d'%c]<0).sum())
for v in ['dS0','dS1','dI0','dI1']:
    q=m[['ntaname','boroname',v]].dropna().sort_values(v); print(v,'LOW',q.head(4).values.tolist(),'HIGH',q.tail(4).values.tolist())
