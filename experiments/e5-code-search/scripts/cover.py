# class shares: MC (count) vs IS (weighted); list coverage of MC failures
import sys,collections,glob
sys.path.insert(0,sys.path[0]);from ts import Code,fails
from math import sqrt
from scipy.stats import beta
def cp(k,n): return (0 if k==0 else beta.ppf(.025,k,n-k+1)),(1 if k==n else beta.ppf(.975,k+1,n-k))
if __name__=='__main__':
    code,lst,mcf=sys.argv[1:4];isf=sys.argv[4:];c=Code(code)
    L=collections.defaultdict(list)           # anchor column -> sets (as bits), representative
    allT=set()
    for l in open(lst):
        t=l.split();a=int(t[0]);allT.add(tuple(map(int,t[2:2+a])))
    # subset test by enumerating connected subsets is costly; use the inverted index on first two elements instead
    idx=collections.defaultdict(list)
    for T in allT:
        idx[(T[0]//c.Z,T[1]//c.Z,(T[1]-T[0])%c.Z) if len(T)>1 else (T[0]//c.Z,)].append(T)
    def covered(bs):
        s=set(bs);best=None
        for x in bs:
            keys=[(x//c.Z,)]+[(x//c.Z,y//c.Z,(y-x)%c.Z) for y in bs if y!=x]
            for k in keys:
                for T in idx.get(k,()):
                    d=(x-T[0])%c.Z
                    if all(b//c.Z*c.Z+(b+d)%c.Z in s for b in T): 
                        if best is None or len(T)>len(best): best=T
        return best
    n=0;cov=0;ex=0;big=0;w0=0;cl=collections.Counter();miss=[];orb=collections.Counter()
    for l in open(mcf):
        p=l.rstrip('\n').split(';');n+=1;w=float(p[6])
        if p[5]=='-' or len(p[5].split())>20: big+=1;continue
        bs=tuple(map(int,p[5].split()));b=covered(bs);cl[c.ab(bs)]+=1;orb[c.canon(bs)]+=1
        if b is None: miss.append((c.ab(bs),w))
        else: cov+=1;ex+=len(b)==len(bs)
        w0+=min(1,w*.1)
    m=n-big;print(f'{mcf}: failures {n}, waterfall-like {big}, floor {m}; contains listed set {cov} ({cov/max(m,1):.3f}), exact match {ex}; missing {len(miss)} share95CI {tuple(round(x,4) for x in cp(len(miss),max(m,1)))}; mean defensive share {w0/max(m,1):.3f}; distinct orbits {len(orb)}')
    print('  missing:',miss[:20])
    W=collections.Counter();tot=0
    for f in isf:
        for l in open(f):
            p=l.split(';')
            if int(p[3])<=20: W[int(p[3]),int(p[4])]+=float(p[1]);tot+=float(p[1])
    print('  class   MC n  MC share [95% CI]   IS share')
    for k in sorted(set(cl)|{k for k in W if W[k]>.01*tot},key=lambda k:-W[k]):
        lo,hi=cp(cl[k],max(m,1));print(f'  {str(k):8s} {cl[k]:4d} {cl[k]/max(m,1):.3f} [{lo:.3f},{hi:.3f}]  {W[k]/max(tot,1e-99):.3f}')
