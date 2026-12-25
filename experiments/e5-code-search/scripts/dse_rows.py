import json,csv,collections
from scipy.stats import beta
H='exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',')
rows=[];J=lambda f:[json.loads(l) for l in open('data/'+f)]
def mi(p): 
    from math import log2; return round(1+p*log2(p)+(1-p)*log2(1-p),6)
def add(code,metric,value,**k):
    r=dict.fromkeys(H,'');r.update(exp='E5',config_id=f"{code}{'_a'+str(k['amp']) if 'amp' in k else ''}",code=code,payload_bytes=4096,rate=0.8904,dv='4+5' if 'M14' in code else 4,Z=256,metric=metric,value=value,evidence='measured');r.update(k)
    if 'amp' in k: r.update(dec='nms',qm=4,qp=6,num=12,iters=20,channel='BSC')
    if r['rber']!='' and r['channel']=='BSC': r['mi']=mi(float(r['rber']))
    rows.append(r)
def nm(c): return c.split('/')[-1].replace('.txt','')
for x in J('counts.jsonl'):
    for m,k in(('ts58_orbits','ts58'),('k23_orbits','k23'),('c8_orbits','c8')): add(nm(x['code']),m,x[k],note='exact count / Z')
for x in J('rate_sweep.jsonl'): add('E5-rate-mb%d'%x['mb'],'ts58_orbits',x['ts58'],rate=x['rate'],note='75 s search, exact count / Z')
for x in J('condfail.jsonl'): add('E5-'+x['code'].replace('_','-'),'fer_58_union',x['fer_58_union'],amp=7,rber=.005,rate=.8784 if '18' in x['code'] else .8667,seed=7,evidence='modelled',note='conditional failure MC x union of (5,8) sets')
for x in J('schedule.jsonl'): add(nm(x['code']),'cycles_per_iter',x['cycles_per_iter_per_frame'],D=x['D'],par='1 layer',evidence='modelled',note='F=%d frames interleaved, layer hazards only'%x['F'])
g=collections.defaultdict(list)
for x in J('is.jsonl'): g[x['code'],x['amp'],x['rber']].append(x)
for (c,a,p),v in g.items():
    m=sum(x['fer'] for x in v)/len(v);se=sum(x['se']**2 for x in v)**.5/len(v);add(c,'fer_is',f'{m:.4g}',ci_lo=f'{m-1.96*se:.4g}',ci_hi=f'{m+1.96*se:.4g}',n=sum(x['samples'] for x in v),errors=sum(x['fails'] for x in v),seed='+'.join(str(x['seed']) for x in v),amp=a,rber=p,evidence='is',note='listed sets; max weight share %.3f'%max(x['maxshare'] for x in v))
def cp(k,n): return (0 if k==0 else beta.ppf(.025,k,n-k+1)),beta.ppf(.975,k+1,n-k)
g=collections.defaultdict(list)
for x in J('mc.jsonl'): g[x['tag']].append(x)
for c,v in g.items():
    k=sum(x['ferr'] for x in v);n=sum(x['frames'] for x in v);lo,hi=cp(k,n);add(c,'fer_mc',f'{k/n:.4g}',ci_lo=f'{lo:.3g}',ci_hi=f'{hi:.3g}',n=n,errors=k,seed='+'.join(str(x['seed']) for x in v),amp=7,rber=.005,note='floor');print(c,k,n,f'{k/n:.3g} [{lo:.2g},{hi:.2g}] one-sided95 {beta.ppf(.95,k+1,n-k):.2g}')
best={}
for x in J('waterfall_summary.jsonl'):
    if x['code'] not in best or x['frames']>best[x['code']]['frames']: best[x['code']]=x
for c,x in best.items():
    add(c,'rber_at_fer1e-2',x['rber_at_fer1e2'],amp=7,n=2*x['frames'],errors=sum(x['errors']),seed=2026,note=f"vs C4 {x['delta_pct']}% CI {x['ci']} (paired, same run)")
    for p,e in zip(x['p'],x['errors']): lo,hi=cp(e,x['frames']);add(c,'fer_mc',e/x['frames'],ci_lo=f'{lo:.4g}',ci_hi=f'{hi:.4g}',n=x['frames'],errors=e,seed=2026,amp=7,rber=p,note='waterfall')
U=dict(dec='nms_u8',qm=4,qp=6,num='',amp=7,iters=20)
def addu(code,metric,value,**k): add(code,metric,value,**k);rows[-1].update(U);rows[-1]['config_id']=code+'_u8'
CH={'bsc':'BSC'};M={x['rber']:x['mi'] for x in J('wf_u8.jsonl')}
for x in J('wf_u8_summary.jsonl'):
    ch=CH.get(x['channel'],x['channel']);addu(x['code'],'rber_at_fer1e-2',round(x['rber_at_fer1e2'],7),channel=ch,n=2*x['frames'],errors=sum(x['errors']),seed=2027,note=f"vs C4 u8 {x['delta_pct']}% CI {x['ci']} (paired)")
    for p_,e in zip(x['rbers'],x['errors']): lo,hi=cp(e,x['frames']);addu(x['code'],'fer_mc',e/x['frames'],channel=ch,rber=p_,mi=M[p_],ci_lo=f'{lo:.4g}',ci_hi=f'{hi:.4g}',n=x['frames'],errors=e,seed=2027,note='waterfall')
for x in J('mc_u8.jsonl'): lo,hi=cp(x['ferr'],x['frames']);addu(x['code'],'fer_mc',x['fer'],channel='BSC',rber=x['rber'],mi=x['mi'],ci_lo=f'{lo:.3g}',ci_hi=f'{hi:.3g}',n=x['frames'],errors=x['ferr'],seed=x['seed'],note='floor check, upper limit only');print(x['code'],'u8',x['ferr'],x['frames'],'one-sided95 %.2g'%beta.ppf(.95,x['ferr']+1,x['frames']-x['ferr']))
w=csv.DictWriter(open('dse_rows.csv','w'),H);w.writeheader();w.writerows(rows);print(len(rows),'rows')
