"""all measured points -> dse_rows.csv; a7 / u8 floor tables printed"""
import csv,sys;from lib import *;from scipy import stats;from summ import summary,rate
cp=lambda e,n:(0 if e==0 else stats.beta.ppf(.025,e,n-e+1),stats.beta.ppf(.95 if e==0 else .975,e+1,n-e))
H_='exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',')
rows=[]
def r(code,dec,it,ch,rb,mi,met,v,lo='',hi='',n='',e='',seed='',ev='measured',note=''):
    R=rate(code)[0];rows.append(dict(zip(H_,['E9a',f'{code}-{dec}-i{it}',code,4096,round(R,4),4,256,'cl2' if dec=='cl2' else 'nms','' if dec=='cl2' else 4,'' if dec=='cl2' else 6,'' if dec=='cl2' else 7,12 if dec=='a7' else '',it,'4 columns' if dec=='cl2' else '1 layer','','','',ch,rb,mi,met,v,lo,hi,n,e,seed,ev,note])))
ut='u8 table (E4)'
for o in load('codes.jsonl'):
    for k in('T_D3_F1','T_D4_F1'): r(o['name'],'any','','','','','cycles_per_iter',o[k],note=f"D={k[3]}, 1 frame, row weight {o['rowwt'][0]}-{o['rowwt'][1]}, c6 orbits {o['c6']}")
    if o['ts58'] is not None: r(o['name'],'any','','','','','ts58_orbits',o['ts58'],note='exact count')
for o in load('wf.jsonl')+load('avg.jsonl'):
    if o['spec']!='u8': continue
    e,n=o['ferr'],o['frames'];lo,hi=cp(e,n);r(o['name'],'u8',20,o['chan'],round(o['rber'],7),o['mi'],'fer_mc',e/n,lo,hi,n,e,o['seed'],note=ut+('; indicative' if e<30 else ''));r(o['name'],'u8',20,o['chan'],round(o['rber'],7),o['mi'],'avg_iters',o['avgit'],n=n,seed=o['seed'],note=ut)
for o in load('floor.jsonl'):
    lo,hi=cp(o['ferr'],o['frames']);r(o['name'],o['dec'],20,o['chan'],o['rber'],o['mi'],'fer_mc',o['ferr']/o['frames'],lo,hi,o['frames'],o['ferr'],o['seed'],note='floor run; stuck_small=%d'%o['cls']['stuck_small'])
for sd in(9001,9901):
    for k,d in summary((sd,)).items():
        for c,(a,b) in d['caps'].items():
            for m,v in(('rber_at_fer1e-2',a),('rber_at_fer1e-4',b)):
                if v: r(k[0],'u8',c,k[1],'','',m,round(v,7),seed=sd,note=ut)
        if d['mi2']: r(k[0],'u8',20,k[1],'','','mi_at_fer1e-2',round(d['mi2'],5),seed=sd,note=ut)
for o in load('cl2.jsonl'):
    for c,x in o['cap'].items(): lo,hi=cp(x['esc'],o['frames']);r(o['name'],'cl2',int(c),'bsc',o['r'],'','escalation_rate',x['esc']/o['frames'],lo,hi,o['frames'],x['esc'],o['seed'],note='E1 CL2.lut, Pc=4, lat 2');r(o['name'],'cl2',int(c),'bsc',o['r'],'','avg_iters',x['avg'],n=o['frames'],seed=o['seed'],note='E1 CL2.lut')
for o in load('fw.jsonl'): lo,hi=cp(o['err20'],o['frames']);r(o['name'],'u8',20,'fixed weight','','','p_fail_given_weight',o['err20']/o['frames'],lo,hi,o['frames'],o['err20'],o['seed'],note=f"exactly {o['w']} channel errors")
csv.DictWriter(open(H+'/dse_rows.csv','w'),H_).writeheader();csv.DictWriter(open(H+'/dse_rows.csv','a'),H_).writerows(rows);print(len(rows),'rows')
ts={o['name']:o['ts58'] for o in load('codes.jsonl')};cfd={(o['name'],o['p']):o['fer_58_union'] for o in load('condfail.jsonl')};from collections import defaultdict
P=defaultdict(lambda:[0,0,defaultdict(int)])
for o in load('floor.jsonl'):
    q=P[o['dec'],o['name'],o['chan'],round(o['rber'],5)];q[0]+=o['ferr'];q[1]+=o['frames']
    for k,v in o['cls'].items(): q[2][k]+=v
for k,(e,n,c) in sorted(P.items()):
    lo,hi=cp(e,n)
    if k[0]=='a7': t=ts[k[1]];print(*k,f'{e}/{n:.3g} = {e/n:.2e} [{lo:.2e},{hi:.2e}] per(5,8) {e/n/t:.2e} [{lo/t:.2e},{hi/t:.2e}] pred {cfd.get((k[1],k[3]))} contains58 {c["small20_58"]}')
    else: s=c['stuck_small'];print(*k,f'{e}/{n:.3g} = {e/n:.2e} [{lo:.2e},{hi:.2e}] slow {c["slow40"]+c["slow200"]} large {c["stuck_large"]} small {s} (<{cp(s,n)[1]:.1e}) und {c["undetected"]}')
