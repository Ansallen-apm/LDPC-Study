# independent check written from the documented definitions (no project code imported)
import sys,numpy as np
M32=0xffffffff
ror=lambda x,r:((x>>r)|(x<<(32-r)))&M32
rol=lambda x,r:((x<<r)|(x>>(32-r)))&M32
def sched(k0,k1,k2,k3):
    L=[k1,k2,k3];k=k0;out=[]
    for i in range(27):
        out.append(k);n=((k+ror(L[i],8))&M32)^i;L.append(n);k=rol(k,3)^n
    return out
def enc(x,y,rk):
    for k in rk: x=((ror(x,8)+y)&M32)^k; y=rol(y,3)^x
    return x,y
rk=sched(0x03020100,0x0b0a0908,0x13121110,0x1b1a1918)
assert enc(0x3b726574,0x7475432d,rk)==(0x8c6fa548,0x454e028b); print("Speck64/128 published vector ok")
def sm(s):
    M=(1<<64)-1
    while True:
        s=(s+0x9E3779B97F4A7C15)&M;z=s;z=((z^z>>30)*0xBF58476D1CE4E5B9)&M;z=((z^z>>27)*0x94D049BB133111EB)&M;yield z^z>>31
code,bk,cw,p,seed,dump,nmax=sys.argv[1:8];p=float(p);nmax=int(nmax)
v=list(map(int,open(code).read().split()));mb,nb,Z=v[:3];H=np.array(v[3:3+mb*nb]).reshape(mb,nb)
b=list(map(int,open(bk).read().split()));NL,CD=b[:2];B=np.array(b[2:2+NL*CD]).reshape(NL,CD)
assert sorted(B[B>=0])==list(range(nb))
W=[np.array([int(c,16)>>(3-j)&1 for c in l.strip() for j in range(4)],dtype=np.uint8).reshape(-1)[:nb*Z].reshape(nb,Z) for l in open(cw)]
assert len(W)==16
for w in W:
    for r in range(mb):
        s=np.zeros(Z,np.uint8)
        for c in np.where(H[r]>=0)[0]: s^=np.roll(w[c],-H[r,c])
        assert not s.any()
print("16 stored words are codewords, distinct:",len({w.tobytes() for w in W}))
g=sm(seed^0x4531300000000000 if isinstance(seed,int) else int(seed)^0x4531300000000000);a=next(g);c_=next(g);rk=sched(a&M32,a>>32,c_&M32,c_>>32)
from fractions import Fraction
from decimal import Decimal,getcontext;getcontext().prec=50
P=Decimal(repr(p));Q=[int((((1-P)**k)*2**32).to_integral_value()) for k in range(257)];Q[0]=2**32-1
def noise(fr):
    e=np.zeros((nb,Z),bool)
    for s in range(4):
        order=[B[k,q] for q in range(4) for k in range(s,NL,4)];n=len(order)*256;pos=0;d=0
        while pos<n:
            t=(fr<<17)|(s<<14)|d;d+=1;u,_=enc(t>>32,t&M32,rk)
            if u<Q[256]: pos+=256;continue
            pos+=sum(u<Q[k] for k in range(1,256)) if False else gap(u)
            if pos>=n:break
            c=order[pos//256]
            if c>=0:e[c,pos%256]=1
            pos+=1
    return e
Qa=np.array(Q[1:256],dtype=np.int64)
gap=lambda u:int((u<Qa).sum())
TH=np.array([1,3,4,5,6,7,11]);RE=np.array([0,1,2,3,3,4,5,8])
phi=RE[np.searchsorted(TH,np.arange(64),side='right')]
def dec(y,x):
    L=np.where(y,-7,7).astype(int);R={};run=0
    for t in range(20*mb):
        r=t%mb;cs=np.where(H[r]>=0)[0];idx=(np.arange(Z)[None]+H[r,cs][:,None])%Z
        l=L[cs[:,None],idx];q=np.clip(l-R.get(r,0),-31,31);m=np.abs(q);o=np.argsort(m,0,kind='stable');m1=np.take_along_axis(m,o[:1],0);m2=np.take_along_axis(m,o[1:2],0)
        first=np.arange(len(cs))[:,None]==o[:1];mag=phi[np.where(first,m2,m1)]
        neg=((q<0).sum(0)[None]-(q<0))%2;rr=np.where(neg,-mag,mag);n=np.clip(q+rr,-31,31)
        ok=not ((l<0).sum(0)%2).any() and not ((n<0)!=(l<0)).any();R[r]=rr;L[cs[:,None],idx]=n;run=run+1 if ok else 0
        if run>=mb:return True,t+1,int(((L<0)!=x).sum())
    return False,20*mb,int(((L<0)!=x).sum())
rec=[tuple(map(int,l.split())) for l in open(dump)][:nmax];bad=fail=0
for fr,ok,sl,res,w in rec:
    e=noise(fr);x=(W[fr&7]^W[8+(fr>>3&7)]).astype(bool);r=dec(e^x,x);fail+=(not r[0]) or r[2]>0
    if (int(e.sum()),*r)!=(w,bool(ok),sl,res):
        bad+=1
        if bad<4:print("DIFF",fr,(w,ok,sl,res),int(e.sum()),r)
print(f"frames {len(rec)} failures {fail} mismatches {bad}")
