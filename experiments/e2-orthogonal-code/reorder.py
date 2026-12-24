"""reorder.py mode in out ... : 'stale D' = C4 row order minimising column overlap between layers closer than D; 'slots s0,s1,..' = sort rows by slot"""
import sys,random,math,numpy as np
from check import load
mode,arg,f,o=sys.argv[1:5];mb,nb,Z,B=load(f)
if mode=='stale':
    D=int(arg);M=(B>=0).astype(int);O=M@M.T;random.seed(1);cost=lambda p:sum(O[p[i],p[(i+k)%mb]] for i in range(mb) for k in range(1,D))
    p=list(range(mb));c=c0=cost(p);b=(c,p[:])
    for t in range(150000):
        i,j=random.sample(range(mb),2);p[i],p[j]=p[j],p[i];n=cost(p)
        if n<=c or random.random()<math.exp((c-n)/(20*(1-t/150000)+.01)): c=n;b=min(b,(c,p[:]))
        else: p[i],p[j]=p[j],p[i]
    p=b[1];print('stale (layer pair, column) reads per iteration: file order',c0,'optimised',b[0],'of',int(M.sum()),'edges')
else:
    s=list(map(int,arg.split(',')));p=sorted(range(mb),key=lambda r:s[r]);print('slots',','.join(str(s[r]) for r in p))
B=B[p];open(o,'w').write(f'{mb} {nb} {Z}\n'+'\n'.join(' '.join(map(str,x)) for x in B.tolist())+'\n')
