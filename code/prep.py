# Usage: python3 prep.py <raw dir>/   (writes r.parquet and i.parquet one level up)
import sys, pandas as pd, geopandas as gpd, glob
R=sys.argv[1].rstrip('/')+'/'
r=pd.concat([pd.read_csv(f,dtype=str) for f in sorted(glob.glob(R+'311_*.csv'))]).drop_duplicates('unique_key')
i=pd.concat([pd.read_csv(f,dtype=str) for f in sorted(glob.glob(R+'insp_*.csv'))]).drop_duplicates()
nta=gpd.read_file(R+'nta.geojson'); cd=gpd.read_file(R+'cd.geojson')
print(nta.columns.tolist(),cd.columns.tolist(),len(nta),len(cd))
def loc(d,datecol):
    d=d.copy(); d['date']=pd.to_datetime(d[datecol]); print('missing coords',d.latitude.isna().mean())
    p=d[['latitude','longitude']].astype(float).drop_duplicates().dropna(); p=p[(p.latitude>40.4)&(p.longitude.between(-74.3,-73.6))]
    g=gpd.GeoDataFrame(p,geometry=gpd.points_from_xy(p.longitude,p.latitude),crs=4326)
    n=gpd.sjoin(g,nta[['nta2020','geometry']],predicate='within').drop(columns='index_right').drop_duplicates(['latitude','longitude'])
    n=gpd.sjoin(n,cd[['boro_cd','geometry']],predicate='within',how='left').drop_duplicates(['latitude','longitude'])[['latitude','longitude','nta2020','boro_cd']]
    d[['latitude','longitude']]=d[['latitude','longitude']].astype(float)
    return d.merge(n,how='left',on=['latitude','longitude'])
r=loc(r,'created_date'); i=loc(i,'inspection_date')
print('no nta',r.nta2020.isna().mean(),i.nta2020.isna().mean(), 'dup jobs',i.duplicated(['job_id','inspection_date']).mean())
r.to_parquet(R+'../r.parquet'); i.to_parquet(R+'../i.parquet')
nta.to_file(R+'../nta.geojson',driver='GeoJSON')
