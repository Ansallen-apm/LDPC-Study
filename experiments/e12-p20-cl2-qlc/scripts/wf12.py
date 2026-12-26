"""wf12.py CODE CHANNEL [deep=1]: u8 waterfall. Locates FER 1e-2 with seed 7, then reports with seed 4401 -> data/wf.jsonl. Resumable."""
from lib12 import *
code,ch=sys.argv[1:3];deep=int(sys.argv[3]) if len(sys.argv)>3 else 1;SD=4401;F='wf.jsonl'
r={('P20','r1'):.01036,('C4-orth','r1'):.00783,('P20','r3'):.0192,('C4-orth','r3'):.0151}[(code,ch[-2:])];pts=[];x=None
for _ in range(9):
    o=mc('locate.jsonl',code,ch,r,3000,7);pts.append((r,o['ferr'],o['frames']));x=cross(pts,1e-2)
    if x: r=x[0];break
    f=max(o['fer'],2e-4);r*=min(1.05,max(.93,1-.02*math.log(f/1e-2))) if abs(math.log(f/1e-2))>.3 else (1.02 if f<1e-2 else .98)
print(code,ch,'start',r,flush=True)
A=[(q,mc(F,code,ch,r*q,n,SD,grp='wf')) for q,n in((.985,40000),(1.012,40000),(.96,20000),(1.03,10000))]
if deep:
    o=mc(F,code,ch,r*.94,3e5,SD,errs=200,grp='deep');a=math.log(max(o['fer'],1e-6));s=(math.log(A[0][1]['fer'])-a)/math.log(.985/.94)*1.1
    q=.94*math.exp((math.log(1.8e-4)-a)/s);o=mc(F,code,ch,r*q,1.5e6,SD,errs=120,tmax=420,grp='deep');b=math.log(max(o['fer'],1e-6));s=max(s,(a-b)/math.log(.94/q)) if abs(q-.94)>1e-3 else s
    q*=math.exp((math.log(6e-5 if b>math.log(1.02e-4) else 1.8e-4)-b)/s);mc(F,code,ch,r*q,2e6,SD,errs=100,tmax=500,grp='deep')
P=[(o['r'],o['ferr'],o['frames']) for o in load(F) if o['name']==code and o['ch']==ch];print(code,ch,'1e-2',cross(P,1e-2),'1e-4',cross(P,1e-4),'done',flush=True)
