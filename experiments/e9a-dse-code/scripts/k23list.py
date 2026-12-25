"""Independent (python, no shared code with codesearch) list of K2,3 orbits. As a script: counts, checked against an E3-style list when given.
usage: k23list.py code.txt [ts_list.txt]"""
import sys,collections
from itertools import combinations
from ts import Code
def k23(c):
    Z=c.Z;row=collections.defaultdict(list)
    for j,co in enumerate(c.col):
        for r,h in co: row[r].append((j,h))
    nb=lambda b:[(k*Z+(b%Z-h+h2)%Z) for r,h in c.col[b//Z] for k,h2 in row[r] if k!=b//Z]
    S=set();n8=0;ring=collections.Counter()
    for j in range(c.nb):
        u=j*Z;N=nb(u);Ns=set(N);cm=collections.defaultdict(list)
        for v in N:
            for w in nb(v):
                if w!=u: cm[w].append(v)
        for w,L in cm.items():
            if w in Ns: continue
            for a,b in combinations(L,2): ring[sum(len(c.col[x//Z]) for x in (u,w,a,b))-8]+=1/4   # b value of the 4-VN ring
            for t in combinations(L,3): S.add(c.canon((u,w)+t))
    return S,ring
if __name__=='__main__':
    c=Code(sys.argv[1]);S,ring=k23(c);b=collections.Counter(c.ab(T)[1] for T in S)
    print(sys.argv[1],'8-cycles by b',dict(ring),'K2,3 by b',dict(b))
    if len(sys.argv)>2:
        E={tuple(map(int,l.split()[2:7])) for l in open(sys.argv[2]) if l.startswith('5 8 ')};M={T for T in S if c.ab(T)[1]==8}
        print('  list has',len(E),'(5,8); identical sets:',E==M)
