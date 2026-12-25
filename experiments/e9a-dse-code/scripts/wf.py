"""Waterfall of one code on one channel: locate FER 1e-2 with seed 7, then the reported points with SEED. usage: wf.py code channel [deep=1] [seed=9001]"""
import sys,math;from lib import *
code,ch=sys.argv[1:3];deep=int(sys.argv[3]) if len(sys.argv)>3 else 1;seed=int(sys.argv[4]) if len(sys.argv)>4 else 9001
nb,mb=[int(x) for x in open(cf(code)).readline().split()[:2]][::-1];R=1-mb/nb
hb=lambda p:-p*math.log2(p)-(1-p)*math.log2(1-p)
lo,hi=1e-4,.2
for _ in range(60):
    m=(lo+hi)/2;lo,hi=(m,hi) if 1-hb(m)>R+.0436 else (lo,m)
r=lo*(1 if ch=='bsc' else 1.91);pts=[]
for k in range(9): # seed 7: locate
    o=mc(code,ch,r,3000,7,'u8')['u8'];pts.append((r,o['ferr'],o['frames']));x=interp(pts,1e-2)
    if x: break
    f=max(o['fer'],2e-4);r*=min(1.05,max(.93,1-.02*math.log(f/1e-2)))if abs(math.log(f/1e-2))>.3 else (1.02 if f<1e-2 else .98)
r=x or min(pts,key=lambda t:abs(math.log(max(t[1],.5)/t[2]/1e-2)))[0];print(code,ch,'start',r,pts,flush=True)
F='wf.jsonl'
for q in(.72,.78,.84,.89,.93,.96,1.03,1.05): mc(code,ch,r*q,20000,seed,file=F,grp='wf')
P=[]
for q in(.985,1.012): o=mc(code,ch,r*q,60000,seed,file=F,grp='wf')['u8'];P.append((r*q,o['ferr'],o['frames']))
if deep:
    o=mc(code,ch,r*.945,3e5,seed,errs=300,file=F,grp='deep')['u8'];a=math.log(max(o['fer'],1e-6));s=(math.log(P[0][1]/P[0][2])-a)/(math.log(.985/.945)) # d ln FER / d ln r, steeper further down
    q=.945*math.exp((math.log(1.6e-4)-a)/(s*1.1));o=mc(code,ch,r*q,2e6,seed,errs=100,tmax=500,file=F,grp='deep')['u8'];b=math.log(max(o['fer'],1e-6))
    s=max(s,(a-b)/math.log(.945/q)) if q!=.945 else s;q*=math.exp((math.log(6e-5 if b>math.log(1.05e-4) else 1.8e-4)-b)/s);mc(code,ch,r*q,3e6,seed,errs=80,tmax=600,file=F,grp='deep')
print(code,ch,'done',flush=True)
