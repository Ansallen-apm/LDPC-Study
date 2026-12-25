"""Does any u8 residual of the BSC floor runs (at 20 / 40 / 200 iterations) contain a (5,8) set?  Full residuals from e9 mc --out."""
import sys,glob;sys.argv=sys.argv[:1]
from classify import *
W='/tmp/claude-0/s/274633766428/scratchpad/e9a/out/'
T={}
for f in sorted(glob.glob(W+'*_bsc_*_910[23]_u8.txt')):
    n=f.split('/')[-1].split('_')[0];g=G(n)
    for l in open(f):
        v=l.rstrip('\n').split(';')
        if v[0] not in('u8','u8i40','u8i200'): continue
        k=(n,v[0]);t=T.setdefault(k,[0,0,0]);
        if int(v[4])==0: continue
        if v[6]=='-' : t[2]+=1;continue
        b=list(map(int,v[6].split()))
        if len(b)!=int(v[4]): t[2]+=1;continue
        t[0]+=1;t[1]+=bool(g.k23(b))
print('code spec residuals_checked with_(5,8) not_checkable')
for k,t in T.items(): print(*k,*t)
