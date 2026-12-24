# collects every run into results.csv and prints the IS vs MC comparison
import json,csv,os,sys
from math import sqrt
from scipy.stats import beta
def cp(k,n): return (0 if k==0 else beta.ppf(.025,k,n-k+1)),beta.ppf(.975,k+1,n-k)
D='data/';rows=[]
def L(f): return [json.loads(l) for l in open(D+f)] if os.path.exists(D+f) else []
def isextra(path,a0=.1):
    s=d=0
    if os.path.exists(path):
        for l in open(path):
            w=float(l.split(';')[1]);s+=w;d+=w*a0*w
    return d/s if s else ''
def meanW(path):
    v=[float(l.rstrip().split(';')[6]) for l in open(path)] if os.path.exists(path) else [];return sum(v)/len(v) if v else ''
def add(code,dec,ch,rnd,x,path):
    if 'samples' in x:
        lo,hi=x['fer']-1.96*x['se'],x['fer']+1.96*x['se'];rows.append(dict(code=code,decoder=dec,channel=ch,rber=x['rber'],method='IS',round=rnd,seed=x['seed'],frames=x['samples'],failures=x['fails'],fer=x['fer'],lo95='%.4g'%lo,hi95='%.4g'%hi,rel_se=x['rel'],max_weight_share=x['maxshare'],ess=x['ess'],defensive_share='%.3g'%isextra(path),mean_W='',gate='ok' if x['rel']<=.2 and x['maxshare']<=.1 else 'FAIL'))
    else:
        lo,hi=cp(x['ferr'],x['frames']);m=meanW(path);rows.append(dict(code=code,decoder=dec,channel=ch,rber=x['rber'],method='MC',round=rnd,seed=x['seed'],frames=x['frames'],failures=x['ferr'],fer='%.4g'%(x['ferr']/x['frames']),lo95='%.4g'%lo,hi95='%.4g'%hi,rel_se='',max_weight_share='',ess='',defensive_share='',mean_W='' if m=='' else '%.3g'%m,gate='' if x['ferr']>=30 else 'indicative(<30)'))
F='NMS qm4 qp6 num12 it20 '
for x in L('calib_bsc.jsonl'):
    r='%.4f'%x['rber'];mc='samples' not in x
    add('F1',F+'amp4','BSC',1,x,D+((('val2' if x['seed']==102 else 'val')+f'_bsc_{r}.txt') if mc else f'is_bsc_{r}_{x["seed"]}.txt'))
for x in L('calib_bsc_is2.jsonl'): add('F1',F+'amp4','BSC',2,x,D+f'is2_bsc_{x["rber"]:.4f}_{x["seed"]}.txt')
for x in L('calib_soft.jsonl'):
    r='%.4f'%x['rber'];n=x['tag'].rsplit('_',1)[0];add('F1',F+'amp5',n+'_t10_r3',1,x,D+(f'val_{n}_{r}.txt' if 'samples' not in x else f'is_{n}_{r}_{x["seed"]}.txt'))
for x in L('c4_bsc.jsonl'):
    r='%.4f'%x['rber'];add('C4',F+x.get('dec','amp7'),'BSC',1,x,D+(f'valc4_{r}.txt' if 'samples' not in x else f'isc4_{r}_{x["seed"]}.txt'))
for x in L('c4_soft.jsonl'):
    r='%.4f'%x['rber'];n=x['tag'].rsplit('_',1)[0];add('C4',F+'amp7',n+'_t10_r3',1,x,D+(f'valc4_{n}_{r}.txt' if 'samples' not in x else f'isc4_{n}_{r}_{x["seed"]}.txt'))
for x in L('c4_amp.jsonl'):
    a=x['dec'];add('C4',F+a,'BSC',1,x,D+(f'valc4a{a[3:]}.txt' if 'samples' not in x else f'isc4a{a[3:]}_{x["seed"]}.txt'))
for x in L('orth_bsc.jsonl'):
    r='%.4f'%x['rber'];add('C4-orth (E2)',F+'amp7','BSC',1,x,D+(f'valorth_{r}.txt' if 'samples' not in x else f'isorth_{r}_{x["seed"]}.txt'))
with open('results.csv','w',newline='') as f: w=csv.DictWriter(f,rows[0].keys());w.writeheader();w.writerows(rows)
for r in rows: print(*[r[k] for k in ('code','channel','rber','method','round','seed','frames','failures','fer','lo95','hi95','rel_se','max_weight_share','defensive_share','mean_W','gate')],sep=' | ')
