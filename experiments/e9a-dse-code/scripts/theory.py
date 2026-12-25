"""Capacity and normal-approximation (Polyanskiy) limits per rate: RBER on a BSC and MI on tlc_MSB t10 3-read at FER 1e-2."""
import sys;from lib import *;import numpy as np;from scipy import stats
from summ import summary
def bsc(p): return np.array([[1-p,p],[p,1-p]])
def cv(P): # symmetric-input MI and dispersion
    P=P/P.sum(1,keepdims=True);a=P.mean(0);i=np.log2(P/a);c=.5*(P*i).sum();return c,.5*(P*(i-c)**2).sum()
def tlc(r): return np.array([list(map(float,l.split()[:2])) for l in open(gen(W+'/ch','tlc_MSB',round(r,5))) if l[0]!='#']).T
def need(fn,N,K,eps,cap):
    a,b=.003,.04
    for _ in range(18):
        m=(a+b)/2;c,v=cv(fn(m));R=c if cap else c-np.sqrt(v/N)*stats.norm.isf(eps)+np.log2(N)/(2*N);a,b=(m,b) if R>K/N else (a,m)
    return a,cv(fn(a))[0]
S=summary()
for (n,ch),d in sorted(S.items(),key=lambda t:(t[0][1],-t[1]['mb'])):
    if n=='C4' or not d['r2']: continue
    N=d['nb']*256;f=bsc if ch=='bsc' else tlc;c,_=need(f,N,33280,0,True);q,mq=need(f,N,33280,1e-2,False)
    x=dict(name=n,chan=ch,rate=d['R'],r2=d['r2'],mi2=cv(f(d['r2']))[0],cap_rber=c,na_rber=q,na_mi=mq,eff_cap=d['r2']/c,eff_na=d['r2']/q);add('theory.jsonl',x);print({k:(round(v,5) if isinstance(v,float) else v) for k,v in x.items()})
