"""Frozen synthetic TLC/QLC page channels (Gaussian or Student-t nu=6 Vth), written as DMC files.
SYNTHETIC: level spacing/sigma ratio are modelling choices, not measurements of any device.
Usage: python3 channels.py            -> writes channels/*.dmc and channels/index.csv"""
import os,sys
import numpy as np
from scipy import stats,optimize
TLC=dict(gray='111 011 001 000 010 110 100 101'.split(),pages=('MSB','CSB','LSB'))
QLC=dict(gray='1111 1110 1100 1101 1001 1000 0000 0100 0110 0010 1010 1011 0011 0001 0101 0111'.split(),pages=('b0','b1','b2','b3'))
# QLC string order is b3b2b1b0, so page 'b0' is the last character
def bits(cell,k): return [int(g[k] if cell is TLC else g[3-k]) for g in cell['gray']]
def levels(cell,sp,S=0,W=0):
    n=len(cell['gray']);i=np.arange(n);mu=i.astype(float);mu[0]=-.6;sg=np.full(n,sp);sg[0]=1.6*sp
    return mu-S*i/(n-1),sg*(1+W*i/(n-1))
def cdf(x,mu,sg,nu): return stats.norm.cdf((x-mu)/sg) if nu is None else stats.t.cdf((x-mu)/sg*np.sqrt(nu/(nu-2)),nu)
def refs(mu,sg,nu):
    return [optimize.minimize_scalar(lambda x:1-cdf(x,mu[i],sg[i],nu)+cdf(x,mu[i+1],sg[i+1],nu),bounds=(mu[i],mu[i+1]),method='bounded',options=dict(xatol=1e-7)).x for i in range(len(mu)-1)]
def page(cell,k,mu,sg,R,nu,d):
    """P[bit][symbol]; symbols strong0 weak0 weak1 strong1 (3 reads) or 0,1 (hard, d=0)"""
    b=bits(cell,k);n=len(b);soft=d>0;P=np.zeros((2,4 if soft else 2))
    T=[R[i] for i in range(n-1) if b[i]!=b[i+1]];cuts=[];val=b[0];regs=[]
    for t in T:
        if soft: regs+=[(val,0),(val,1),(1-val,1)];cuts+=[t-d,t,t+d]
        else: regs+=[(val,0)];cuts+=[t]
        val=1-val
    regs.append((val,0))
    for i in range(n):
        F=np.r_[0,[cdf(c,mu[i],sg[i],nu) for c in cuts],1]
        for (v,w),p in zip(regs,np.diff(F)): P[b[i],(v*3 if not w else 1+v) if soft else v]+=p/(n/2)
    return P
def mi(P): a=P.mean(0);return .5*np.sum(P*np.log2(np.maximum(P,1e-300)/a))
def rber(P): h=P.shape[1]//2;return .5*(P[0,h:].sum()+P[1,:h].sum())
def llr(P): return np.log(P[0]/P[1])
def avg(cell,sp,nu):
    mu,sg=levels(cell,sp);R=refs(mu,sg,nu);return np.mean([rber(page(cell,k,mu,sg,R,nu,0)) for k in range(len(cell['pages']))])
def solve_page(cell,k,target,nu):
    def f(sp): mu,sg=levels(cell,sp);return rber(page(cell,k,mu,sg,refs(mu,sg,nu),nu,0))-target
    return optimize.brentq(f,.1,.45,xtol=1e-6)
def best_d(cell,k,mu,sg,R,nu): return max(np.arange(.04,.42,.01),key=lambda d:mi(page(cell,k,mu,sg,R,nu,d)))
def write(name,P,L,meta,idx):
    with open(f'channels/{name}.dmc','w') as f:
        f.write('# '+meta+'\n');[f.write(f'{P[0,s]:.9e} {P[1,s]:.9e} {L[s]:.5f}\n') for s in range(P.shape[1])]
    idx.append(f'{name},{rber(P):.6g},{mi(P):.6f},{P[0,P.shape[1]//2:].sum():.4g},{P[1,:P.shape[1]//2].sum():.4g},{meta}')
if __name__=='__main__':
    for c in(TLC,QLC):
        g=c['gray'];assert len(set(g))==len(g) and all(sum(x!=y for x,y in zip(a,b))==1 for a,b in zip(g,g[1:])),'not Gray'
    if len(sys.argv)>1: # self-check against report 03
        for nm,c,sp,nu in(('TLC',TLC,.2138,None),('TLC-t6',TLC,.1916,6),('QLC',QLC,.2191,None),('QLC-t6',QLC,.1999,6)):
            mu,sg=levels(c,sp);R=refs(mu,sg,nu);print(nm,'avg',round(avg(c,sp,nu),6),[f'{rber(page(c,k,mu,sg,R,nu,0)):.3g}' for k in range(len(c["pages"]))])
        mu,sg=levels(TLC,.2138);R=refs(mu,sg,None);print('LLR d=.16',[np.round(llr(page(TLC,k,mu,sg,R,None,.16)),2).tolist() for k in range(3)])
        sys.exit()
    os.makedirs('channels',exist_ok=True);idx=[]
    H=[2,3,4,4.5,5,5.5,6,6.5,7,7.5,8,8.5,9];S3=[8,10,11,12,13,14,15,16,17,18,19,20]
    for cn,c,pg in(('tlc',TLC,(0,1,2)),('qlc',QLC,(0,3))): # qlc b0 (4 refs incl. low states) and b3 (3 refs)
        for k in pg:
            for tn,nu in(('g',None),('t6',6)):
                for rd,grid in((1,H),(3,S3)):
                    for r in grid:
                        sp=solve_page(c,k,r*1e-3,nu);mu,sg=levels(c,sp);R=refs(mu,sg,nu);d=best_d(c,k,mu,sg,R,nu) if rd==3 else 0
                        P=page(c,k,mu,sg,R,nu,d);write(f'{cn}_{c["pages"][k]}_{tn}_r{rd}_{r*1e-3:.4f}',P,llr(P),f'{cn} page {c["pages"][k]} vth={tn} reads={rd} sigma_p={sp:.5f} d={d:.2f}',idx)
            # retention: fresh page RBER 3e-3, stale refs+stale LLR vs recalibrated
            sp=solve_page(c,k,3e-3,None);m0,s0=levels(c,sp);R0=refs(m0,s0,None);d0=best_d(c,k,m0,s0,R0,None);L0=llr(page(c,k,m0,s0,R0,None,d0))
            for S in(.1,.15,.2,.25,.3):
                mu,sg=levels(c,sp,S,S/2);P=page(c,k,mu,sg,R0,None,d0);b=f'{cn}_{c["pages"][k]}_ret{S:.2f}'
                write(b+'_stale',P,L0,f'retention S={S} W={S/2} stale refs, stale LLR',idx);write(b+'_llrfix',P,llr(P),f'retention S={S} stale refs, matched LLR',idx)
                R=refs(mu,sg,None);d=best_d(c,k,mu,sg,R,None);P=page(c,k,mu,sg,R,None,d);write(b+'_recal',P,llr(P),f'retention S={S} recalibrated refs and LLR',idx)
    open('channels/index.csv','w').write('name,rber,mi,p01,p10,meta\n'+'\n'.join(idx)+'\n');print(len(idx),'channels')
