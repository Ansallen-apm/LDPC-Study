# own channel model from the description: 16 levels, unit pitch, erased level mean -.6 sigma x1.6, Gray code of docs; optimal refs, 3-read offset maximising MI
import numpy as np
from scipy.stats import norm,t as T
from scipy.optimize import brentq,minimize_scalar
G='1111 1110 1100 1101 1001 1000 0000 0100 0110 0010 1010 1011 0011 0001 0101 0111'.split()
def F(x,m,s,nu): return norm.cdf((x-m)/s) if nu is None else T.cdf((x-m)/s*np.sqrt(nu/(nu-2)),nu)
def lev(s,S=0): i=np.arange(16);m=i*1.;m[0]=-.6;g=np.full(16,s);g[0]*=1.6;return m-S*i/15,g*(1+S/2*i/15)
def refs(m,g,nu): return np.array([minimize_scalar(lambda x:1-F(x,m[i],g[i],nu)+F(x,m[i+1],g[i+1],nu),bounds=(m[i],m[i+1]),method='bounded',options=dict(xatol=1e-7)).x for i in range(15)])
def P(pg,m,g,r,nu,d):
    b=np.array([int(w[3-pg]) for w in G]);t=[r[i] for i in range(15) if b[i]!=b[i+1]];p=np.zeros((2,4))
    H=lambda y:sum(0 for _ in y)
    # hard value as function of voltage at three offsets -> symbol: strong if all reads agree
    cuts=np.sort(np.r_[[x-d for x in t],t,[x+d for x in t]]) if d else np.array(t);e=np.r_[-50,cuts,50];mid=(e[1:]+e[:-1])/2
    val=lambda x,o:(b[0]+np.searchsorted(np.array(t)+o,x))%2
    for a,z,c in zip(e[:-1],e[1:],mid):
        h=val(c,0);w=d and not(val(c,-d)==h==val(c,d));s=(1+h) if w else 3*h
        for i in range(16): p[b[i],s]+=(F(z,m[i],g[i],nu)-F(a,m[i],g[i],nu))/8
    return p if d else p[:,[0,3]]
rb=lambda p:(p[0,p.shape[1]//2:].sum()+p[1,:p.shape[1]//2].sum())/2
mi=lambda p:.5*np.sum(p*np.log2(p/p.mean(0)))
D=np.arange(.04,.42,.01)
def bd(pg,m,g,r,nu): return max(D,key=lambda d:mi(P(pg,m,g,r,nu,d)))
def sol(pg,R,nu): return brentq(lambda s:rb(P(pg,*lev(s),refs(*lev(s),nu),nu,0))-R,.1,.45,xtol=1e-6)
def put(n,p,L): open(n+'.dmc','w').writelines(f'{a:.9e} {b:.9e} {l:.5f}\n' for a,b,l in zip(p[0],p[1],L));print(n,'rber %.6f mi %.6f'%(rb(p),mi(p)))
lr=lambda p:np.log(p[0]/p[1])
for n,pg,R,nu in(('b0_t10_19847',0,.019847,10),('b0_t10_15646',0,.015646,10),('b3_t10_20269',3,.020269,10)):
    m,g=lev(sol(pg,R,nu));r=refs(m,g,nu);p=P(pg,m,g,r,nu,bd(pg,m,g,r,nu));put(n,p,lr(p))
m0,g0=lev(sol(3,.003,None));r0=refs(m0,g0,None);d0=bd(3,m0,g0,r0,None);L0=lr(P(3,m0,g0,r0,None,d0));s=sol(3,.003,None)
m,g=lev(s,.34);p=P(3,m,g,r0,None,d0);put('b3_stale34',p,L0);put('b3_llrfix34',p,lr(p));r=refs(m,g,None);p=P(3,m,g,r,None,bd(3,m,g,r,None));put('b3_recal34',p,lr(p))
p=P(3,*lev(s,.21),r0,None,0);put('b3_hard_stale21',p,lr(P(3,m0,g0,r0,None,0)))
