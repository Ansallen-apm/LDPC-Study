"""Independent verification of a QC-LDPC file. Shares no code/tables with construct.cpp: works on the EXPANDED H only.
usage: check.py file...   -> one JSON line per code"""
import sys,json,numpy as np,scipy.sparse as sp
def load(f):
    t=open(f).read().split();mb,nb,Z=map(int,t[:3]);B=np.array(t[3:],int).reshape(mb,nb);return mb,nb,Z,B
def expand(mb,nb,Z,B):
    r,c=np.nonzero(B>=0);z=np.arange(Z)
    I=(r[:,None]*Z+z).ravel();J=(c[:,None]*Z+(z+B[r,c][:,None])%Z).ravel()
    return sp.csr_matrix((np.ones(I.size,np.int32),(I,J)),shape=(mb*Z,nb*Z))
def cycles(H,nb,Z):
    """exact counts /Z, by walking from one representative bit of every block column"""
    A=(H.T@H).tocsr();dv=np.asarray(H.sum(0)).ravel();rep=np.arange(nb)*Z
    A=A-sp.diags(A.diagonal(),dtype=np.int32);A.eliminate_zeros();A=A.tocsr().astype(np.int32)
    Ar=A[rep];c4=int((Ar.data*(Ar.data-1)//2).sum())/2
    if c4: return dict(c4=c4)
    dc=np.asarray(H.sum(1)).ravel();P=(Ar@A).tocsr();same=sp.csr_matrix(H[:, rep].T@sp.diags(dc-2,dtype=np.int32)@H) # v,w in the same check as u
    tri=0;c8=0;k23=0;mx=0
    for i in range(nb):
        row=np.zeros(H.shape[1],np.int64);row[P.indices[P.indptr[i]:P.indptr[i+1]]]=P.data[P.indptr[i]:P.indptr[i+1]]
        adj=Ar.indices[Ar.indptr[i]:Ar.indptr[i+1]];s=np.zeros_like(row);s[same.indices[same.indptr[i]:same.indptr[i+1]]]=same.data[same.indptr[i]:same.indptr[i+1]]
        tri+=int((row[adj]-s[adj]).sum());row[adj]=0;row[rep[i]]=0
        n=row;c8+=int((n*(n-1)//2).sum());k23+=int((n*(n-1)*(n-2)//6).sum());mx=max(mx,int(n.max()))
    return dict(c4=0,c6=tri/6,c8=c8/4 if tri==0 else None,k23=k23/2 if tri==0 else None,max_common_nb=mx)
def gf2_rank(D): # D: bool rows
    A=np.packbits(D,axis=1);A=np.pad(A,((0,0),(0,-A.shape[1]%8))).copy().view(np.uint64);n=D.shape[1];r=0;piv=[]
    b=A.view(np.uint8)
    for c in range(n):
        col=(b[:,c>>3]>>(7-(c&7)))&1;p=np.flatnonzero(col[r:])
        if not p.size: continue
        p=p[0]+r
        if p!=r: A[[r,p]]=A[[p,r]];col=(b[:,c>>3]>>(7-(c&7)))&1
        col[r]=0;A[np.flatnonzero(col)]^=A[r];piv.append(c);r+=1
        if r==A.shape[0]: break
    return r,piv,A
def encoder(H,mb,nb,Z,rank):
    """parity = last mb block columns. Solve Hp*P=Hi over one representative info column per block (other columns are cyclic
    shifts), build the circulant encoder, encode random messages, and test H*c=0."""
    k=nb-mb;Hd=H.toarray().astype(bool);Hp=Hd[:,k*Z:];X=np.hstack([Hp,Hd[:,np.arange(k)*Z]])
    r,piv,A=gf2_rank(X);pp=[c for c in piv if c<mb*Z];
    out=dict(rank_Hp=len(pp),consistent=len(pp)==r)
    if not out['consistent']: return out
    U=np.unpackbits(A.view(np.uint8),axis=1)[:,:X.shape[1]];P=np.zeros((mb*Z,k),np.uint8);P[pp]=U[:len(pp),mb*Z:]
    g=np.random.default_rng(5);okc=True
    for _ in range(4):
        u=g.integers(0,2,(k,Z),dtype=np.uint8);p=np.zeros((mb,Z),np.uint8)
        F=np.fft.rfft(u,axis=1)
        for m in range(mb): p[m]=np.rint(np.fft.irfft((F*np.fft.rfft(P[m*Z:(m+1)*Z].T,axis=1)).sum(0),Z)).astype(int)&1
        cw=np.concatenate([u.ravel(),p.ravel()]);okc&=not ((H@cw.astype(np.int32))&1).any()
    out['circulant_encoder_ok']=bool(okc);out['K_systematic']=k*Z;return out
def check(f,enc=True):
    mb,nb,Z,B=load(f);H=expand(mb,nb,Z,B);M=B>=0;o=dict(file=f,mb=mb,nb=nb,Z=Z,N=nb*Z)
    ov=(M.astype(int)@M.T.astype(int))[np.triu_indices(mb,1)]
    o.update(colwt=sorted(set(M.sum(0).tolist())),rowwt=[int(M.sum(1).min()),int(M.sum(1).max())],pairs_disjoint=int((ov==0).sum()),max_overlap=int(ov.max()))
    _,cn=np.unique(M,axis=1,return_counts=True);o.update(distinct_masks=len(cn),max_mask_repeat=int(cn.max()))
    o['connected']=int(sp.csgraph.connected_components(sp.bmat([[None,H],[H.T,None]]),directed=False)[0])==1
    o.update(cycles(H,nb,Z));o['girth8']=o['c4']==0 and o.get('c6')==0
    if enc:
        r,_,_=gf2_rank(H.toarray().astype(bool));o.update(rank=r,K=nb*Z-r);o.update(encoder(H,mb,nb,Z,r))
    return o
if __name__=='__main__':
    import scipy.sparse.csgraph
    for f in sys.argv[1:]: print(json.dumps(check(f)),flush=True)
