import sys,numpy as np,time
# partition columns into nb banks, columns of a bank share no layer, <=CD per bank: tabu search
def load(f):
    v=list(map(int,open(f).read().split()));mb,nb,Z=v[:3];return np.array(v[3:3+mb*nb]).reshape(mb,nb)>=0
def solve(B,K,CD,seed,tmax):
    mb,nb=B.shape;rng=np.random.default_rng(seed);b=np.array([i%K for i in rng.permutation(nb)]);A=B.astype(int).T # col x layer
    C=(A@A.T>0).astype(int);np.fill_diagonal(C,0);n=nb
    G=np.zeros((n,K),int)
    for i in range(n):G[:,b[i]]+=C[:,i]
    sz=np.bincount(b,minlength=K);tabu=np.zeros((n,K),int);it=0;best=1e9;t0=time.time()
    while time.time()-t0<tmax:
        cur=G[np.arange(n),b];f=cur.sum()//2+np.maximum(sz-CD,0).sum()
        if f<best:best=f
        if f==0:return b
        over=(sz[b]>CD).astype(int)
        D=G-cur[:,None]-over[:,None]+(sz>=CD)[None,:]
        act=(cur>0)|(over>0);D=D+np.where(tabu>it,1000,0)*(f+D>=best);D[np.arange(n),b]=9999;D[~act]=9999
        m=D.min();c=np.argwhere(D==m);i,k=c[rng.integers(len(c))];o=b[i]
        G[:,o]-=C[:,i];G[:,k]+=C[:,i];sz[o]-=1;sz[k]+=1;b[i]=k;tabu[i,o]=it+rng.integers(10)+int(.6*act.sum());it+=1
    return None
if __name__=='__main__':
    B=load(sys.argv[1]);CD=int(sys.argv[2]);K=int(sys.argv[3])
    while True:
        r=None
        for s in range(3):
            r=solve(B,K,CD,s,12)
            if r is not None:break
        print(K,r is not None,flush=True)
        if r is None:break
        np.save(sys.argv[4],r);K-=1
