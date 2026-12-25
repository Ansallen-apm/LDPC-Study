"""waterfall summary: RBER / MI at FER 1e-2 and 1e-4 per iteration cap, gap to capacity"""
import sys;from lib import *;from collections import defaultdict
import numpy as np
from scipy import stats
def rate(n): mb,nb=[int(x) for x in open(cf(n)).readline().split()[:2]];return 1-mb/nb,mb,nb
def summary(seeds=(9001,)):
    P=defaultdict(dict);mi={}
    for o in load('wf.jsonl'):
        if o['seed'] in seeds: P[o['name'],o['chan'],o['rber'],o['seed']][o['spec']]=o;mi[o['chan'],o['rber']]=o['mi']
    C=defaultdict(lambda:defaultdict(list));I=defaultdict(list)
    for (n,ch,r,s),R in P.items():
        f,N=caps(R)
        for c,e in f.items(): C[n,ch][c].append((r,e,N))
        I[n,ch].append((r,R['u8']['avgit'],R['u8']['frames'],R['u8']['ferr'],R['u8i40']['ferr'],R['u8i200']['ferr']))
    out={}
    for k in C:
        ch=k[1];xs=sorted((r,m) for (c,r),m in mi.items() if c==ch);x=[a for a,_ in xs];y=[b for _,b in xs];M=lambda r:float(np.interp(r,x,y))
        R,mb,nb=rate(k[0]);d=dict(name=k[0],chan=ch,R=R,mb=mb,nb=nb,caps={})
        for c in(8,10,12,15,20,25,30,40):
            d['caps'][c]=[interp(C[k][c],1e-2),interp(C[k][c],1e-4)]
        d['r2'],d['r4']=d['caps'][20];d['mi2']=M(d['r2']) if d['r2'] else None;d['mi4']=M(d['r4']) if d['r4'] else None
        d['its']=sorted(I[k]);it=[(a,b) for a,b,*_ in d['its']];d['avgit_at_r2']=float(np.interp(d['r2'],*zip(*it))) if d['r2'] else None;out[k]=d
    return out
if __name__=='__main__':
    S=summary(tuple(map(int,sys.argv[1:])) or (9001,))
    for k,d in sorted(S.items(),key=lambda t:(t[0][1],-t[1]['mb'])):
        p=lambda v,f='%.4f%%',s=100:'-' if v is None else f%(v*s)
        print(d['name'],d['chan'],'R=%.4f'%d['R'],'r2',p(d['r2']),'r4',p(d['r4']),'mi2',p(d['mi2'],'%.4f',1),'gap',p(d['mi2'] and d['mi2']-d['R'],'%.4f',1),'MI/R',p(d['mi2'] and d['mi2']/d['R'],'%.4f',1),'it',p(d['avgit_at_r2'],'%.2f',1),'caps',[p(d['caps'][c][0],'%.3f') for c in d['caps']],[p(d['caps'][c][1],'%.3f') for c in d['caps']])
