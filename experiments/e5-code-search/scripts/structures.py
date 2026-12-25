"""Small structures for experiment E3. Counts are divided by Z (orbits; a structure with symmetry counts fractionally).
1) complete bipartite sub-graphs in the bit graph: K2,3=(5,8), K3,3=(6,6), K3,4=(7,4), K4,4=(8,0)=weight-8 codeword.
2) explicit low-weight codewords from r+1 block columns confined to r block rows (determinant construction), verified with H*c=0 -> dmin UPPER bounds only."""
import sys,json,itertools,numpy as np,scipy.sparse as sp
from math import comb
from check import load,expand
def bip(H,nb,Z):
    A=(H.T@H).tocsr();A=(A-sp.diags(A.diagonal(),dtype=np.int32)).tocsr();A.eliminate_zeros();nbr=lambda v:A.indices[A.indptr[v]:A.indptr[v+1]]
    c23=c33=c34=c44=0;ex=[]
    for j in range(nb):
        u=j*Z;N=nbr(u);cnt=np.bincount(np.concatenate([nbr(v) for v in N]),minlength=H.shape[1]);cnt[u]=0;cnt[N]=0
        W=np.flatnonzero(cnt>=3);c23+=sum(comb(int(x),3) for x in cnt[W]);NS=set(N.tolist());A_={w:set(nbr(w).tolist()) for w in W.tolist()};S={w:NS&A_[w] for w in A_}
        for a,b in itertools.combinations(W.tolist(),2):
            I=S[a]&S[b] if b not in A_[a] else ()
            if len(I)>=3:
                c33+=comb(len(I),3);c34+=comb(len(I),4)
                if len(I)>=4:
                    for d in W.tolist():
                        if d>b and d not in A_[a] and d not in A_[b]: k=len(I&S[d]);c44+=comb(k,4)
                if len(ex)<20: ex.append(dict(side1=[u,a,b],side2=sorted(I)))
    return dict(K23=c23/2,K33=c33/6,K34_3side=c34/3,K44=c44/8,K33_examples=ex[:5])
def det(cols,rows,B,Z): # polynomial determinant over GF(2)[x]/(x^Z-1)
    c=np.zeros(Z,np.uint8);n=len(rows)
    def go(i,used,s):
        if i==n: c[-s%Z]^=1;return
        for k in range(n):
            if not used>>k&1 and B[rows[i],cols[k]]>=0: go(i+1,used|1<<k,s+int(B[rows[i],cols[k]]))
    go(0,0,0);return c
def lowcw(B,mb,nb,Z,H,rng):
    M=[frozenset(np.flatnonzero(B[:,j]>=0).tolist()) for j in range(nb)];best=(10**9,)
    out={}
    for r in(4,5,6):
        b=10**9;nset=0
        for R in itertools.combinations(range(mb),r):
            C=[j for j in range(nb) if M[j]<=set(R)]
            if len(C)<=r: continue
            nset+=1;al=list(itertools.combinations(C,r+1))
            if len(al)>3: al=[al[i] for i in rng.choice(len(al),3,replace=False)]
            for S in al:
                x=np.zeros(nb*Z,np.int32)
                for i,j in enumerate(S): d=det([k for k in S if k!=j],R,B,Z);x[j*Z:(j+1)*Z]=d
                w=int(x.sum())
                if not w: continue
                if ((H@x)&1).any():
                    raise SystemExit('determinant codeword failed parity check')
                b=min(b,w)
        out[f'rows{r}']=dict(row_sets=nset,min_weight_found=b if b<10**9 else None)
    return out
for f in sys.argv[1:]:
    mb,nb,Z,B=load(f);H=expand(mb,nb,Z,B);o=dict(file=f);o.update(bip(H,nb,Z));o['dmin_upper_from_dets']=lowcw(B,mb,nb,Z,H,np.random.default_rng(1)) if mb<=16 else None
    print(json.dumps(o,default=int),flush=True)
