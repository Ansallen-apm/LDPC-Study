# list coverage and class counts of direct-MC failures. usage: cover4.py code list dump spec
import sys,collections
from ts import Code
from scipy.stats import beta
code,lst,dump,spec=sys.argv[1:5];c=Code(code);idx=collections.defaultdict(list)
for l in open(lst):
    t=l.split();T=tuple(map(int,t[2:2+int(t[0])]));idx[T[0]//c.Z,T[1]//c.Z,(T[1]-T[0])%c.Z].append(T)
def cov(bs):
    s=set(bs)
    for x in bs:
        for y in bs:
            if y!=x:
                for T in idx.get((x//c.Z,y//c.Z,(y-x)%c.Z),()):
                    d=(x-T[0])%c.Z
                    if all(b//c.Z*c.Z+(b+d)%c.Z in s for b in T): return T
n=big=hit=0;cl=collections.Counter();miss=collections.Counter()
for l in open(dump):
    p=l.split(';')
    if p[0]!=spec: continue
    n+=1
    if p[6].strip()=='-': big+=1;continue
    bs=tuple(map(int,p[6].split()));k=c.ab(bs);cl[k]+=1
    if cov(bs): hit+=1
    else: miss[k]+=1
m=n-big;x=m-hit;hi=1 if x==m else beta.ppf(.975,x+1,m-x);lo=0 if x==0 else beta.ppf(.025,x,m-x+1)
print(f'{dump} {spec}: failures {n}, waterfall-type (>20 bits) {big}, floor-type {m}, contain a listed set {hit}, missed {x} ({x/max(m,1):.2f}, 95% CI {lo:.3f}-{hi:.3f})')
print('  classes',cl.most_common(12),'\n  missed',miss.most_common(12))
