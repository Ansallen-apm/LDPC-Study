"""How much could sub-layer splitting help C4? Search (tabu) for the largest set of mutually non-conflicting sub-layers.
A window of D cycles must be such a set, so T >= D*mb*Q/alpha. alpha found by search is a lower estimate, so the T shown is an ESTIMATE, not a proof."""
import sys,random,numpy as np
from check import load
f,D=sys.argv[1],int(sys.argv[2]);mb,nb,Z,B=load(f)
for Q in map(int,sys.argv[3:]):
    n=mb*Q;C=np.zeros((n,n),bool);u=np.arange(Q)
    for a in range(mb):
        for b in range(mb):
            if a!=b:
                for j in np.flatnonzero((B[a]>=0)&(B[b]>=0)): C[a*Q+u,b*Q+(u+B[a,j]-B[b,j])%Q]=1
    rng=np.random.default_rng(1);best=0
    for r in range(6):
        x=np.zeros(n,bool);cnt=np.zeros(n,int);tabu=np.zeros(n,int)
        for it in range(20000):
            sc=np.where(x|(tabu>it),999,cnt)+rng.random(n)*.5;a=int(sc.argmin())
            if sc[a]>=900: continue
            o=np.flatnonzero(C[a]&x)
            for b in o:x[b]=0;cnt-=C[b];tabu[b]=it+7+rng.integers(10)
            x[a]=1;cnt+=C[a];best=max(best,int(x.sum()))
    print(f'Q={Q} sublayers={n} conflict density={C.mean():.2f} largest independent set found={best} -> T >~ {D*n/best:.1f}',flush=True)
