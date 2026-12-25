"""FER(p)=sum_w Binom(w;N,p) f(w) from the measured f(w)=P(fail|w) (fw.jsonl). Below the measured range log f is extrapolated linearly with the slope
of the three lowest points (>=10 errors); 'ext' = share of the FER that comes from extrapolated weights. Waterfall only: a floor at low w is invisible here."""
import sys;from lib import *;import numpy as np;from scipy import stats
from collections import defaultdict
NB=lambda n:int(open(cf(n)).readline().split()[1])*256
def curves(key='err20',boot=None):
    D=defaultdict(dict)
    for o in load('fw.jsonl'): a=D[o['name']].setdefault(o['w'],[0,0]);a[0]+=o[key];a[1]+=o['frames']
    out={}
    for n,d in D.items():
        P=[(w,e,m) for w,(e,m) in sorted(d.items()) if e>=5]
        if len(P)<4: continue
        w=np.array([x[0] for x in P],float);e=np.array([x[1] for x in P],float);m=np.array([x[2] for x in P],float)
        if boot is not None: e=np.maximum(boot.poisson(e),1)
        out[n]=(w,np.log(e/m))
    return out
def fer(n,c,p):
    w,l=c;N=NB(n);W=np.arange(0,N//10);s=np.polyfit(w[:3],l[:3],1)[0];L=np.interp(W,w,l);lo=W<w[0];L[lo]=l[0]+s*(W[lo]-w[0]);hi=W>w[-1];s2=(l[-1]-l[-2])/(w[-1]-w[-2]);L[hi]=np.minimum(0,l[-1]+s2*(W[hi]-w[-1]))
    t=np.exp(stats.binom.logpmf(W,N,p)+np.minimum(L,0));return t.sum(),t[lo].sum()/t.sum()
def solve(n,c,F):
    a,b=.001,.02
    for _ in range(50):
        m=(a+b)/2;a,b=(a,m) if fer(n,c,m)[0]>F else (m,b)
    return a
if __name__=='__main__':
    g=np.random.default_rng(1);C=curves();B=[curves(boot=g) for _ in range(200)];C40=curves('err40')
    for n,c in C.items():
        r=dict(name=n)
        for F in(1e-2,1e-4,1e-6,3.3e-11):
            v=solve(n,c,F);q=np.percentile([solve(n,b[n],F) for b in B],[2.5,97.5]) if F in(1e-2,3.3e-11) else [];r['r@%g'%F]=['%.4f%%'%(v*100)]+['%.4f'%(x*100) for x in q]+['ext %.2f'%fer(n,c,v)[1]]
        if n in C40: r['cap40 r@3.3e-11']='%.4f%%'%(solve(n,C40[n],3.3e-11)*100)
        print(r)
    chk=[('P20',.009,18,1.5e7),('C4',.0066,7,6.5e6)]+[(o['name'],o['rber'],o['ferr'],o['frames']) for o in load('floor.jsonl') if o['dec']=='u8' and o['chan']=='bsc' and (o['name'],o['rber'])!=('P20',.009)]+[(o['name'],o['rber'],o['ferr'],o['frames']) for o in load('wf.jsonl') if o['spec']=='u8' and o['chan']=='bsc' and o['ferr']>=30 and o['seed']==9001]
    for n,p,e,m in chk:
        if n not in C: continue
        lo=stats.gamma.ppf(.025,e) if e else 0;hi=stats.gamma.ppf(.975,e+1);f,x=fer(n,C[n],p);b=np.percentile([fer(n,q[n],p)[0] for q in B],[2.5,97.5]);print(f'{n} {p:.6f} MC {e}/{m:.3g}={e/m:.3g} [{lo/m:.3g},{hi/m:.3g}]  fw {f:.3g} [{b[0]:.3g},{b[1]:.3g}] ext {x:.2f}', 'OK' if lo/m<=f<=hi/m else 'OUT')
