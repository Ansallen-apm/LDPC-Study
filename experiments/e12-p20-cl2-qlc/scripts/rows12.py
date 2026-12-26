"""rows12.py : dse_rows.csv in the format of dse/README.md"""
from lib12 import *
from cl2_12 import pool
import csv
HD='exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',');T=[]
RT={'P20':.8667,'C4-orth':.8904};g6=lambda x:f'{x:.6g}'
def row(**k): b=dict(exp='E12',payload_bytes=4096,dv=4,Z=256);b.update(k);T.append({a:(g6(v) if isinstance(v,float) else v) for a,v in b.items()})
U=dict(dec='nms',qm=4,qp=6,amp=7,iters=20)
for f in('wf.jsonl','ret.jsonl'):
    for o in load(f): lo,hi=cp(o['ferr'],o['frames']);row(config_id=o['name']+'-u8',code=o['name'],rate=RT[o['name']],channel=o['ch']+(f"_S{o['r']:g}" if 'ret' in o['ch'] else ''),rber=o['rber'],mi=o['mi'],metric='fer_mc',value=o['ferr']/o['frames'],ci_lo=lo,ci_hi=hi,n=o['frames'],errors=o['ferr'],seed=o['seed'],evidence='measured',note='' if o['ferr']>=30 else 'indicative',**U)
wf=load('wf.jsonl')
for ch in dict.fromkeys(o['ch'] for o in wf):
    for c in RT:
        q=[(o['r'],o['ferr'],o['frames']) for o in wf if o['name']==c and o['ch']==ch]
        for t,s in((1e-2,'1e-2'),(1e-4,'1e-4')):
            x=cross(q,t)
            if x:
                row(config_id=c+'-u8',code=c,rate=RT[c],channel=ch,metric='rber_at_fer'+s,value=float(x[0]),ci_lo=float(x[1]),ci_hi=float(x[2]),seed=4401,evidence='measured',note='log-linear interpolation; bracket errors %d/%d'%x[3],**U)
                m=[gen(ch,v)[2] for v in x[:3]];row(config_id=c+'-u8',code=c,rate=RT[c],channel=ch,metric='mi_at_fer'+s,value=m[0],ci_lo=m[2],ci_hi=m[1],seed=4401,evidence='measured',**U)
for st in('final','qlc','asym','asym2','ret'):
    for pc in(8,4):
        for (l,ch,r),d in pool([o for o in load('cl2.jsonl') if o['stage']==st and o['pc']==pc]).items():
            lo,hi=cp(d['fe'],d['n']);k=dict(config_id=f'P20-{l[:-4]}-pc{pc}',code='P20',rate=RT['P20'],dec='cl2',iters=20,par=f'{pc} columns',channel=ch+(f'_S{r:g}' if '_ret_' in ch else ''),rber=r if ch=='bsc' else gen(ch,r)[1],n=d['n'],seed=dict(final=4301).get(st,4601),evidence='measured')
            row(metric='escalation_rate',value=d['fe']/d['n'],ci_lo=lo,ci_hi=hi,errors=d['fe'],note='' if d['fe']>=30 else 'indicative',**k);row(metric='avg_iters',value=d['it']/d['n'],**k)
if os.path.exists(H+'/system12.csv'):
    for x in csv.DictReader(open(H+'/system12.csv')):
        if x['wire']=='x1' and x['table']!='e9c_repro':
            for m,k in(('throughput_gbs','gbs'),('energy_pj_per_bit','pj'),('latency_avg_ns','lat'),('latency_p999_ns','p999'),('latency_worst_ns','worst')):
                row(config_id=f"P20-{x['ms']}+{x['N']}x{x['cl2']}-{x['table']}" if x['cl2'] else f"P20-{x['ms']}",code='P20',rate=RT['P20'],dec='cl2+nms' if x['cl2'] else 'nms',iters=20,D=4,fclk_mhz=1000,lib='asap7',channel='bsc',rber=x['rber'],metric=m,value=float(x[k]),seed=3301,evidence='modelled',note='E9b system model; above 0.8% the CL2 and min-sum energy per iteration is extrapolated' if float(x['rber'])>.008 else 'E9b system model')
with open(H+'/dse_rows.csv','w',newline='') as f: w=csv.DictWriter(f,HD,restval='');w.writeheader();w.writerows(T)
print(len(T),'rows')
