from pathlib import Path
import json,sys,shutil,hashlib
import numpy as np,pandas as pd
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt, font_manager as fm
from matplotlib.ticker import PercentFormatter
from sklearn.metrics import average_precision_score,confusion_matrix
from PIL import Image
root=Path('../..').resolve();sys.path.insert(0,str(root))
from src.prediction import input_frame,predict_historical
import joblib
F=Path('../Figures')
def csv(x):return pd.read_csv(root/'results'/x)
def par(x,**kw):return pd.read_parquet(root/x,**kw)
def meta(x):return json.loads((root/x).read_text(encoding='utf8'))
from matplotlib.patches import Rectangle
N='#0F1D36';O='#EA6A12';D='#BA4609';T='#0D9488';G='#0F766E';S='#526277';B='#9CAFBF';L='#DFE5E8';C='#F3EEE6'
fm.fontManager.addfont('C:/Windows/Fonts/segoeui.ttf');fm.fontManager.addfont('C:/Windows/Fonts/segoeuib.ttf')
mpl.rcParams.update({'font.family':'Segoe UI','font.size':9.2,'text.color':N,'axes.labelcolor':N,'axes.edgecolor':L,'xtick.color':S,'ytick.color':N,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'xtick.major.size':0,'ytick.major.size':0,'axes.titleweight':'bold','axes.titlesize':10.2,'axes.titlecolor':N,'axes.axisbelow':True,'grid.color':L,'grid.linewidth':.55,'axes.titlepad':7})
def fig(h):return plt.figure(figsize=(6.5,h))
def save(name):
 plt.savefig(F/(name+'.png'),dpi=330,facecolor='white',bbox_inches='tight',pad_inches=.045)
 plt.close()
def bars(ax,cats,vals,colors,fmt='{:.1%}',title='',xmax=None):
 ax.barh(cats,vals,color=colors,height=.57)
 ax.invert_yaxis();lim=xmax or max(vals)*1.26;ax.set_xlim(0,lim);ax.set_xticks([])
 if title:ax.set_title(title,loc='left')
 for i,(v,col) in enumerate(zip(vals,colors)):
  ax.text(v+lim*.017,i,fmt.format(v),va='center',weight='bold',color=G if col==T else D if col==O else N,fontsize=9.3)
def words(ax,x,y,t,c=N,size=10,bold=False,align='left'):
 ax.text(x,y,t,ha=align,va='center',color=c,fontsize=size,weight='bold' if bold else 'normal',transform=ax.transAxes)
def band(ax,labels,colors,sizes=None):
 ax.axis('off');x=0
 for a,b,w in zip(labels,colors,sizes or [1/len(labels)]*len(labels)):
  ax.add_patch(Rectangle((x,0),w,1,transform=ax.transAxes,color=b,ec='white',lw=1))
  words(ax,x+w/2,.5,a,'white',9.1,True,'center');x+=w
def check(msg):
 print(msg);log.append(msg)
log=[]
df=csv('tables/verified_partitions.csv');pop=csv('tables/partition_statistics.csv');ev=meta('data/metadata/final_verification.json')['dataset']
windows=pd.concat([par(f'data/processed/windows_{i}.parquet',columns=['issue','target','harp','event_id','window_id','flare_class']) for i in range(1,6)])
assert windows.window_id.is_unique and len(windows)==df.windows.sum()==331185
assert windows.target.sum()==6234 and windows.harp.nunique()==3205
check(f"Archive {len(windows):,} windows, {windows.target.sum()} positives, {windows.target.mean():.6%}, {1/windows.target.mean():.4f} per positive. Verified major events {ev['verified_major_events']}. {df.raw_rows.sum()} slots, {pop.untrusted.sum()} untrusted ({pop.untrusted.sum()/df.raw_rows.sum():.3%}).")
check(f"Dates {windows.issue.min()} to {windows.issue.max()}. Retained {df.retained.sum()}, purged {len(windows)-df.retained.sum()}. M, X: {df.class_M.sum()}, {df.class_X.sum()}.")
assert (csv('tables/verified_boundaries.csv')[['observation_crossings','horizon_crossings','shared_harps','shared_event_ids']]==0).all().all()
for name in ['earth','kdd','logo']:shutil.copyfile(root/f'Presentation/work/{name}.png',F/({'earth':'01-radiation','kdd':'04-method','logo':'HELIOS'}[name]+'.png'))
f=fig(1.07);a=f.add_axes([0,.29,1,.45]);band(a,['12 h of measurements','24 h for an M- or X-class flare'],[G,D],[1/3,2/3])
for x,t,al in [(0,'−12 h','left'),(1/3,'Forecast issued','center'),(1,'+24 h','right')]:words(a,x,-.38,t,N,9.3,True,al)
words(a,.16,1.36,'60 slots, 12 minutes apart',G,9,True,'center');words(a,.67,1.36,'Future data stay hidden until evaluation',D,9,True,'center')
save('02-forecast')
f=fig(2.9);a=f.add_axes([0,.65,1,.29]);a.axis('off');v=windows.target.mean();a.barh([0],[1],height=.42,color='#D2E8E6');a.barh([0],[v],height=.42,color=O);a.set(xlim=(0,1),ylim=(-.5,.5));words(a,0,.92,'6,234 major-flare windows (1.88%)',D,10,True);words(a,1,.92,'324,951 other windows',G,9.5,True,'right')
a=f.add_axes([.065,.105,.9,.45]);m=windows.groupby(windows.issue.dt.to_period('M')).target.agg(['sum','size','mean']);x=m.index.to_timestamp()
a.plot(x,m['mean'],color=D,lw=1.35);a.fill_between(x,0,m['mean'],color=O,alpha=.2);a.set_ylim(bottom=0);a.grid(axis='y');a.yaxis.set_major_formatter(PercentFormatter(1,0));a.margins(x=.01);a.set_title('Share of windows followed by a major flare, by issue month',loc='left')
save('03-archive')
w=par('data/processed/windows_5.parquet',filters=[('window_id','==',5000332)])
t=par('data/processed/traces_5.parquet',filters=[('window_id','==',5000332)]).sort_values('timestamp')
v=t.MEANSHR
check(f"Window 5000332 shear n={v.count()}, min={v.min():.4f}, max={v.max():.4f}, mean={v.mean():.4f}, range={v.max()-v.min():.4f}.")
for k in ('min','mean','max'):assert np.isclose(getattr(v,k)(),w['MEANSHR__'+k].iat[0])
f=fig(3.03);a=f.add_axes([0,.79,1,.2]);band(a,['60 time slots','59 trusted readings','Window summaries','Model inputs'],[S,G,N,D],[.2,.28,.3,.22])
a=f.add_axes([.075,.17,.88,.46]);a.plot(np.arange(60)/5,v,color=G,lw=1.5,marker='o',ms=2.5);a.axvspan(.91,1.09,color=O,alpha=.4);a.grid(axis='y');a.set(xlim=(0,12),xticks=range(0,13,2),xlabel='Hours since observation began',ylabel='Shear angle (°)');a.set_title(f'Mean {v.mean():.2f}°      Minimum {v.min():.2f}°      Maximum {v.max():.2f}°      Range {v.max()-v.min():.2f}°',loc='left')
a.annotate('Masked slot',xy=(1,36.6),xytext=(1.55,36.7),color=D,arrowprops=dict(arrowstyle='->',color=D))
save('05-cleaning')
sel=csv('tables/feature_selection.csv').sort_values('validation_ap',ascending=False);s=meta('data/metadata/selected.json')
assert sel.method.iloc[0]==s['method']=='SFS' and sel.features.iloc[0].split('|')==s['features']
check(f"SFS {len(s['features'])}/292 inputs, reduction {1-12/292:.5%}, AP {(s['linear_val_ap']+s['tree_val_ap'])/2:.7f}. Chi-square minimum adjusted p {csv('tables/chi_square.csv').bh_adjusted_p.min()}.")
def ranked(df,col,field,name,title):
 f=fig(3.82);a=f.add_axes([.35,.03,.635,.87])
 bars(a,df[col].str.replace(' · ',' / ',regex=False),df[field],[O,T]+[B]*(len(df)-2),'{:.3f}',title)
 a.tick_params(axis='y',labelsize=9)
 save(name)
ranked(sel,'method','validation_ap','06-selection','Inner validation average precision')
f=fig(.78);a=f.add_axes([0,0,1,1]);a.axis('off');a.barh(0,292,height=.4,color=L);a.barh(0,12,height=.4,color=O);a.set(xlim=(0,292),ylim=(-.6,.85));words(a,0,.85,'12 retained out of 292 inputs',D,10,True);words(a,1,.85,'95.9% fewer features',G,10,True,'right');save('07-reduction')
cl=csv('clusters/profiles.csv').query("algorithm=='K-Means'").set_index('cluster')
pp=par('results/clusters/projections.parquet',filters=[('algorithm','==','K-Means')]);ct=(cl.flare_prevalence*cl.population).round().astype(int)
check(f"Cluster positives {ct.to_dict()} / sizes {cl.population.to_dict()}. Overall {ct.sum()}/{cl.population.sum()} = {ct.sum()/cl.population.sum():.6%}. Map {len(pp)} points. Median adjusted Rand {csv('clusters/kmeans_stability_audit.csv').adjusted_rand.median():.5f}.")
f=fig(3.2);a=f.add_axes([.055,.16,.49,.73]);a.set_title('Two-component projection',loc='left')
for focus in (False,True):
 z=pp[pp.cluster.eq(1)==focus];a.scatter(z.PC1,z.PC2,c=O if focus else B,marker='D' if focus else 'o',s=10 if focus else 4,alpha=.85 if focus else .49,lw=0)
a.set(xlabel='PC1',ylabel='PC2');a.grid();a.tick_params(labelsize=8)
a=f.add_axes([.68,.18,.32,.64]);bars(a,['Group 1','Group 0','Group 2','Group 3','All'],[cl.loc[k].flare_prevalence for k in [1,0,2,3]]+[ct.sum()/cl.population.sum()],[O,B,B,B,T],title='Major-flare rate',xmax=.215)
save('08-regimes')
an=csv('clusters/anomaly_summary.csv');nv=par('results/clusters/validation_anomalies.parquet')
f=fig(3.27)
for j,(col,lab) in enumerate([('isolation_score','Isolation Forest'),('lof_score','Local Outlier Factor')]):
 r=an[an.score.eq(col)];cut=r.discovery_threshold.iat[0];mask=nv[col]>=cut
 for i,g in enumerate([mask,~mask]):
  yy=nv.loc[g,'target'];check(f"{lab}, {'above' if not i else 'within'} {cut:.6f}: {yy.sum()}/{len(yy)} = {yy.mean():.6%}")
  assert len(yy)==r.windows.iat[i] and np.isclose(yy.mean(),r.major_rate.iat[i])
 a=f.add_axes([.14,.58-j*.47,.84,.25]);bars(a,['At or above','Below'],r.major_rate,[O,T],'{:.2%}',lab+f'    /    cutoff {cut:.4f}',.175)
save('09-anomaly')
rules=csv('rules/association_rules.csv')
rule=rules[(rules.antecedent=='ABSNJZH__range=Extreme + R_VALUE__max=Extreme')&(rules.consequent=='Outcome=Major')&(rules.algorithm=='Apriori')].iloc[0]
seq=csv('rules/sequential_patterns.csv');pat=seq[(seq.pattern=='Helicity:Extreme/Shear:Extreme → Helicity:Extreme/Shear:Extreme')&(seq.algorithm=='N-gram')].iloc[0]
base=1076/50732
for row in (rule,pat):
 conf=row.validation_joint_count/row.validation_matches
 assert np.isclose(conf/base,row.validation_lift)
 check(f"{row.algorithm} validation {row.validation_joint_count}/{row.validation_matches} confidence {conf:.6%}, lift {conf/base:.4f}, support {row.validation_joint_count/50732:.6%}, matched regions {row.validation_harp_matches}.")
f=fig(2.8);a=f.add_axes([0,.67,1,.25]);band(a,['One 3-hour block\nExtreme helicity and shear','Next 3-hour block\nExtreme helicity and shear','24 h after issue\nCheck the flare label'],[G,G,D],[.34,.34,.32])
a=f.add_axes([.23,0,.77,.45]);bars(a,['Joint rule','Adjacent pair','All windows'],[rule.validation_confidence,pat.validation_confidence,base],[B,O,T],'{:.2%}','Major-flare share on validation',.5)
save('10-patterns')
metrics=csv('metrics/classification.csv');leader=metrics[metrics.split=='Validation'].sort_values('average_precision',ascending=False);best=leader.model.iloc[0]
ranked(leader,'model','average_precision','11-models','Validation average precision')
reg=meta('models/registry.json');assert best==reg['best_validation'];entry=reg['models'][best];obj=joblib.load(root/'models'/entry['file'])
test=par('results/predictions/test_context.parquet',columns=['window_id','target']).merge(par('results/predictions/test_scores.parquet',filters=[('model','==',best)]),on='window_id',validate='one_to_one')
ap=average_precision_score(test.target,test.score);check(f"{best} validation AP {leader.average_precision.iloc[0]:.7f}. Test AP recomputed {ap:.7f}.")
row=metrics[(metrics.model==best)&(metrics.split=='Test')].iloc[0]
assert np.isclose(ap,row.average_precision)
scores,flags=predict_historical(w,obj);assert np.isclose(scores[0],test[test.window_id==5000332].score.iat[0])
x=input_frame(w,obj['selected'],None,None);pipe=obj['pipeline'];terms=pd.Series(pipe[:-1].transform(x)[0]*pipe[-1].coef_[0],index=x.columns)
assert np.isclose(scores[0],1/(1+np.exp(-terms.sum()-pipe[-1].intercept_[0])))
check(f"5000332 raw score {scores[0]:.8f}, label {w.magnitude.iat[0]}, top terms {terms.reindex(terms.abs().nlargest(3).index).to_dict()}.")
f=fig(1.36);a=f.add_axes([0,.4,1,.54]);band(a,['12 hours\nobserved','12 selected\nfeatures','Logistic\nregression',f'Raw score\n{scores[0]:.3f}',f'Alert cutoff\n{entry["threshold"]:.4f}'],[S,G,N,G,D])
words(a,.5,-.38,'Region 7115, 8 September 2017 at 05:00 UTC. The archive recorded an M8.1 flare.',N,9.3,True,'center');save('12-call')
f=fig(2.95)
for i,(col,key) in enumerate([('predicted','threshold'),('predicted_hss','hss_threshold')]):
 assert np.array_equal(test[col],test.score>=entry[key])
 cm=confusion_matrix(test.target,test[col]);tn,fp,fn,tp=cm.ravel();prec=tp/(tp+fp);rec=tp/(tp+fn)
 assert np.isclose(prec,row.precision if i==0 else row.precision_at_hss) and np.isclose(rec,row.recall if i==0 else row.recall_at_hss)
 check(f'{key} {entry[key]:.7f}, TN FP FN TP {cm.ravel().tolist()}, N {cm.sum()}, precision {prec:.6%}, recall {rec:.6%}, F1 {2*tp/(2*tp+fn+fp):.6f}.')
 a=f.add_axes([.03+i*.515,.065,.423,.76]);a.axis('off');a.set(xlim=(0,2),ylim=(0,2));a.set_title(('TSS' if i==0 else 'HSS')+f' cutoff {entry[key]:.4f}',loc='left')
 for j,(ct,label) in enumerate([(tp,'Caught'),(fn,'Missed'),(fp,'False alerts'),(tn,'Correct negatives')]):
  xx,yy=j%2,1-j//2;a.add_patch(Rectangle((xx,yy),1,1,facecolor=['#D3EFE9','#FCE9D5','#F9DFCE','#EEF1F3'][j],edgecolor='white',linewidth=2))
  a.text(xx+.5,yy+.63,f'{ct:,}',fontsize=14,weight='bold',color=[G,D,D,N][j],ha='center',va='center');a.text(xx+.5,yy+.28,label,fontsize=8.7,ha='center',va='center')
save('13-errors')
ab=csv('metrics/ablation.csv').query("split=='Test'").sort_values('model')
ci=csv('metrics/ablation_harp_intervals.csv').iloc[1];assert ci.contrast=='C − A'
f=fig(2.55)
for i,(field,title,fmt) in enumerate([('average_precision','Average precision','{:.3f}'),('precision_at_hss','Precision at HSS cutoff','{:.1%}')]):
 a=f.add_axes([.055+.51*i,.1,.41,.73]);bars(a,['A','B','C'],ab[field],[T,B,O],fmt,title,.74)
 check(f"{field} A B C = {ab[field].tolist()}. C minus A {ab[field].iloc[-1]-ab[field].iloc[0]:+.6f}.")
save('16-ablation')
check(f"AP interval {ci.lower_95:.6f} to {ci.upper_95:.6f}, {ci.bootstrap_replicates} draws, {ci.harp_groups} HARP groups.")
check('Counts of saved sequences by algorithm '+str(seq.groupby('algorithm').size().to_dict()))
for x in sorted(F.glob('*.png')):print(x.name,Image.open(x).size)
Path('arithmetic.txt').write_text('\n'.join(log),encoding='utf8')
