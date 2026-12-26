"""system12.py : E9b's system model (system9.py, unchanged except for the escalation rate and the source of the statistics) with the old and the new P20 table.
Needs $E9BW (E9b work directory: res9.json, cycfit.json, stats/) -> system12.csv. All outputs are MODELLED."""
from lib12 import *
import csv
E9=os.environ.get('E9BW','/tmp/claude-0/s/274633766428/scratchpad/e9b');src=open(E9B+'/scripts/system9.py').read().split("if __name__ == '__main__':")[0]
a="if len(fail) < 5: esc = max(esc, K['esc_low'].get(r, 1e-4) if b['code'] != 'P20' else 7e-5)";assert a in src
src=src.replace(a,"esc = ESC[r] if ESC else esc if len(fail) >= 5 else max(esc, 7e-5)");a="for q in fail)/len(s)/m['o']";assert a in src;src=src.replace(a,"for q in fail)/(len(fail)/esc if ESC and fail else len(s))/m['o']") # min-sum energy of the unsolved frames scaled to the measured rate
sys.argv=['x',E9,'/tmp'];G=dict(ESC=None,__name__='m');exec(src,G)
K=G['K'];tb=K['trend'];RB=['0.001','0.002','0.004','0.005','0.006','0.007','0.008','0.009','0.01']
lin=lambda t,r:t[r] if r in t else float(np.interp(float(r),[float(x) for x in sorted(t)],[t[x] for x in sorted(t)])) if float(r)<.008 else t['0.008']+(t['0.008']-t['0.006'])/.002*(float(r)-.008)
T={k:{r:lin(tb[k],r) for r in RB} for k in tb};rows=[]
rd=lambda f:[{k:int(v) for k,v in x.items()} for x in csv.DictReader(open(f))]
esc={}
from cl2_12 import pool
for o,d in pool([o for o in load('cl2.jsonl') if o['pc']==8 and (o['stage']=='final' or o['stage']=='qlc' and o['ch']=='qlc_b3_t10_r1')]).items():
    k=('old' if o[0]=='CL2_pc8.lut' else 'new',o[2]);p=o[1]=='bsc'
    if k not in esc or p: esc[k]=(d['fe']/d['n'],d['fe'],d['n'],d['it']/d['n'],p)
CF=[('p4f4','bp8',1),('p4','bp8',6),('p4','bp8',1)]
for tag in('e9c_repro','old','new'):
    for r in(['0.002','0.004','0.006','0.008'] if tag=='e9c_repro' else RB):
        if tag=='e9c_repro': G['S'].clear();G['ESC']=None
        else:
            G['S'].clear();G['S'][f'P20_pc8_{r}']=rd(f'{W}/stats/{tag}_{r}.csv');G['S'][f'P20_pc4_{r}']=rd(f'{W}/stats/ms_{r}.csv');e=esc[(tag,float(r))];G['ESC']={r:max(e[0],1/e[2])} # no failure seen: 1/frames
            for k in T: tb[k].update(T[k])
        for wk in('x1',) if tag!='new' else('x0','x0.5','x1','x2'):
            for m,b,N in CF: x=G['A'](G['ms_eng'](m,wk),G['bf_eng'](b,wk),N,r);rows.append(dict(table=tag,ms=m,cl2=b,N=N,rber=r,wire=wk,**x))
            if tag=='old' or tag=='new' and wk!='x1':
                for m in('p4f4','p4'): rows.append(dict(table='B',ms=m,cl2='',N=0,rber=r,wire=wk,**G['B'](G['ms_eng'](m,wk),r)))
hd=['table','ms','cl2','N','rber','wire','gbs','area','pj','pj_rtlstop','lat','p999','worst','util','esc','wait999','msmax']
with open(H+'/system12.csv','w',newline='') as f:
    w=csv.DictWriter(f,hd,restval='');w.writeheader();[w.writerow({k:f'{v:.5g}' if isinstance(v,float) else v for k,v in x.items()}) for x in rows]
ref={(x['ms'],x['cl2'],x['N'],x['rber']):x for x in csv.DictReader(open(R+'/experiments/e9c-selection/selected.csv')) if x['wire']=='x1' and x['arch']=='A'}
for x in rows:
    if x['wire']!='x1': continue
    s=''
    if x['table']=='e9c_repro':
        q=ref.get((x['ms'],x['cl2'],str(x['N']),x['rber']));s=' E9c: '+' '.join(q[k] for k in('gbs','pj','lat','worst')) if q else ' (not in selected.csv)'
    print(f"{x['table']:9s} {x['ms']}+{x['N']} {x['rber']} GB/s {x['gbs']:.4g} pJ/bit {x['pj']:.4g} lat {x['lat']:.4g} p999 {x['p999']:.4g} worst {x['worst']:.5g} esc {x['esc']}"+s)
