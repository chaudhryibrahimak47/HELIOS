import joblib,json,pandas as pd,numpy as np,sys
from pathlib import Path
sys.path.insert(0,'.')
from src.prediction import predict_historical,input_frame
d=Path('results')
m='Logistic · Unweighted'
p=pd.read_parquet(d/'predictions/test_context.parquet')
s=pd.read_parquet(d/'predictions/test_scores.parquet',filters=[('model','==',m)])
j=p.merge(s,on='window_id').sort_values('issue')
print(pd.crosstab(j.target,j.predicted_hss))
print(j.trusted_points.describe());r=j[(j.target==1)&(j.predicted_hss)].sort_values("trusted_points",ascending=False).iloc[0]
print(r[['window_id','harp','issue','score','magnitude']])
w=pd.read_parquet('data/processed/windows_5.parquet',filters=[('window_id','==',int(r.window_id))])
t=pd.read_parquet('data/processed/traces_5.parquet',filters=[('window_id','==',int(r.window_id))]).sort_values('timestamp')
print(t[['MEANSHR','USFLUX','R_VALUE']].describe())
e=json.load(open('models/registry.json',encoding='utf-8'))['models'][m]
a=joblib.load('models/'+e['file'])
print(a.keys(),a['pipeline'])
print(predict_historical(w,a))
x=input_frame(w,a['selected'],None,None)
print(x.columns)
print(pd.Series(a['pipeline'][:-1].transform(x)[0]*a['pipeline'][-1].coef_[0],index=x.columns).sort_values())
q=pd.read_parquet('results/clusters/projections.parquet',filters=[('algorithm','==','K-Means')])
print(q.groupby("cluster").size())
out={'trace':t.MEANSHR.tolist(),'flux':(t.USFLUX/1e22).tolist(),'groups':[q[q.cluster.eq(1)==k][['PC1','PC2']].values.tolist() for k in (False,True)]}
json.dump(out,open('Presentation/work/data.json','w'))
print(pd.read_csv('results/tables/split_population.csv').groupby('partition').retained.sum())
print(json.load(open('data/metadata/final_verification.json'))['dataset'].keys())

