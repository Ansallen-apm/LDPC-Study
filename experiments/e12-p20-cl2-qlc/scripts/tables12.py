"""tables12.py : every table of REPORT.md from data/*.jsonl -> stdout (saved as data/tables.txt)"""
from lib12 import *
from cl2_12 import pool,table
from scipy.stats import binomtest,norm
wf=load('wf.jsonl');codes=('P20','C4-orth')
print('== waterfalls (u8, 20 iterations): RBER %, [95% CI], MI at threshold, errors either side')
TH={}
for ch in dict.fromkeys(o['ch'] for o in wf):
    for c in codes:
        q=[(o['r'],o['ferr'],o['frames']) for o in wf if o['name']==c and o['ch']==ch];s=''
        for t in(1e-2,1e-4):
            x=cross(q,t)
            if x: TH[(ch,c,t)]=x;s+=f' | {t:g}: {100*x[0]:.4f} [{100*x[1]:.4f},{100*x[2]:.4f}] MI {gen(ch,x[0])[2]:.4f} err {x[3]}'
        if q: print(f'{ch:16s} {c:8s}',s,'| frames',sum(n for _,_,n in q))
    for t in(1e-2,1e-4):
        a,b=TH.get((ch,'P20',t)),TH.get((ch,'C4-orth',t))
        if a and b:
            sa,sb=[(x[2]-x[1])/3.92/x[0] for x in(a,b)];g=a[0]/b[0];e=1.96*math.hypot(sa,sb);print(f'   gain at {t:g}: {100*(g-1):.1f}% [{100*(g*(1-e)-1):.1f},{100*(g*(1+e)-1):.1f}]')
print('undetected in u8 runs:',{f:sum(o['und'] for o in load(f)) for f in('wf.jsonl','ret.jsonl')},'frames',{f:sum(o['frames'] for o in load(f)) for f in('wf.jsonl','ret.jsonl')})
print('== retention');rt=load('ret.jsonl')
for ch in dict.fromkeys(o['ch'] for o in rt):
    for c in codes:
        q=sorted((o['r'],o['ferr'],o['frames']) for o in rt if o['name']==c and o['ch']==ch)
        if q:
            x=cross(q,1e-2);g=[gen(ch,round(v,6)) for v in x[:3]] if x else 0
            print(f'{ch:24s} {c:8s}',f'S@1e-2 {x[0]:.4f} [{x[1]:.4f},{x[2]:.4f}] rber {100*g[0][1]:.3f}% mi {g[0][2]:.4f}' if x else 'not bracketed',{S:f'{e}/{n}' for S,e,n in q if S in(.1,.2,.3,.4,.5,.6)})
print('== CL2');cl=load('cl2.jsonl')
for st in('screen','select'):
    for pc in(8,4):
        r=[o for o in cl if o['stage']==st and o['pc']==pc]
        if r: print('--',st,pc);table(r,f'CL2_pc{pc}.lut')
for st in('final','refchk','finalfree','qlc','asym','asym2','ret'):
    for pc in(8,4):
        D=pool([o for o in cl if o['stage']==st and o['pc']==pc]);old=f'CL2_pc{pc}.lut';new=f'CL2_P20_pc{pc}.lut' if st!='finalfree' else next((o['lut'] for o in cl if o['stage']==st and 'free' in o['lut']),'')
        if D: print('--',st,pc,'| old fails, new fails / n [CI new] | McNemar (new only, old only) p2 | mean iterations old new, paired diff (se), 99% one-sided upper, relative')
        for (l,ch,r),b in sorted(D.items(),key=lambda k:(k[0][1],k[0][2])):
            if l!=new: continue
            a=D[(old,ch,r)];n=b['n'];p=binomtest(b['b01'],b['b01']+b['b10'],.5).pvalue if b['b01']+b['b10'] else 1;d=b['d']/n;se=math.sqrt(b['v'])/n;lo,hi=cp(b['fe'],n);l1,h1=cp(a['fe'],n);w=[next(k for k in range(21) if sum(q['hist'][:k+1])>=.999*n) for q in(a,b)]
            nr=gen(ch,r)[1] if ch!='bsc' else r
            print(f"{ch:20s} {r:<8g} rber {100*nr:.3f}% {a['fe']} {b['fe']}/{n} old[{l1:.2g},{h1:.2g}] new[{lo:.2g},{hi:.2g}] ({b['b01']},{b['b10']}) p={p:.2g} | {a['it']/n:.3f} {b['it']/n:.3f} d {d:.4f} ({se:.4f}) up {d+2.326*se:.4f} {100*d*n/a['it']:.2f}% p99.9 {w} grp {a['gr']/n:.1f} {b['gr']/n:.1f} | und {a['und']},{b['und']} u8fail {a['u8']},{b['u8']} | ref {b['rc']} ({b['rf']} failing) mism {a['rm']}+{b['rm']}")
