# mixture weights from (i) noise-free critical patterns and (ii) pilot; choice affects variance only, not bias
import sys,collections
crit,pilot,p,Z,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
A=[l.split() for l in open(crit)];B=[l.split() for l in open(pilot)];assert len(A)==len(B)
rows=[];cm=collections.defaultdict(list)
for a,b in zip(A,B):
    n=int(a[0]);assert a[:2+n]==b[:2+n];k=int(a[-2]);c1=float(a[-1])*Z*p**k if k<99 else 0;c2=float(b[-1]);rows.append((a[:2+n],c1,c2));cm[a[0],a[1]].append(c2)
s1=sum(r[1] for r in rows) or 1;s2=sum(r[2] for r in rows);cap=s2*.001
rows=[(r[0],r[1],min(r[2],cap)) for r in rows];s2=sum(r[2] for r in rows);S=sum(sum(v) for v in cm.values())
M={k:sum(v)/len(v)/S for k,v in cm.items()}
with open(out,'w') as f:
    for h,c1,c2 in rows: f.write(' '.join(h)+' %.4g\n'%(.55*c1/s1+.3*c2/s2+.15*M[h[0],h[1]]))
print('crit-union %.3g pilot-union(capped) %.3g'%(s1,s2))
