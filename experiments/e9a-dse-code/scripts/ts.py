import sys,collections
class Code:
    def __init__(s,f):
        t=open(f).read().split();s.mb,s.nb,s.Z=map(int,t[:3]);v=list(map(int,t[3:]));s.col=[[(r,v[r*s.nb+c]) for r in range(s.mb) if v[r*s.nb+c]>=0] for c in range(s.nb)]
    def checks(s,b): c,z=divmod(b,s.Z);return [r*s.Z+(z-h)%s.Z for r,h in s.col[c]]   # check z' connects to bit z'+h
    def ab(s,T): k=collections.Counter(x for b in T for x in s.checks(b));return len(T),sum(v&1 for v in k.values())
    def canon(s,T): return min(tuple(sorted(b//s.Z*s.Z+(b+d)%s.Z for b in T)) for d in range(s.Z))
def fails(f):
    for l in open(f):
        p=l.rstrip('\n').split(';');g=lambda x:None if x=='-' else tuple(map(int,x.split()));yield dict(frame=int(p[0]),ok=int(p[1]),e=int(p[2]),fin=g(p[3]),un=g(p[4]),bs=g(p[5]))
if __name__=='__main__':
    c=Code(sys.argv[1])
    for f in sys.argv[2:]:
        k=collections.Counter();n=0;osc=0;orb=collections.Counter()
        for x in fails(f):
            n+=1
            if x['bs'] is None or len(x['bs'])>20: k['big']+=1;continue
            osc+=x['un']!=x['fin'];k[c.ab(x['bs'])]+=1;orb[c.canon(x['bs'])]+=1
        print(f,n,'oscillating(small)',osc,'distinct orbits',len(orb),'repeats',sum(v>1 for v in orb.values()));print('  ',k.most_common(25))
