"""Extract appendix codes C4/C4b from report 05 into ldpcsim format and check cycles / layer overlap."""
import re, itertools, collections
t=open('research/05-code-and-floor.md').read()
for name,head,mb,nb,Z in(('C4','### A.1',16,146,256),('C4b','### A.2',8,73,512)):
    body=t.split(head,1)[1].split('```text',1)[1].split('```',1)[0]
    cols=[dict((int(a),int(b)) for a,b in re.findall(r'(\d+):(\d+)',c)) for l in body.strip().splitlines() for c in l.split('|',1)[1].split('|')]
    assert len(cols)==nb
    B=[[c.get(r,-1) for c in cols] for r in range(mb)]
    open(f'sim/codes/{name}.txt','w').write(f'{mb} {nb} {Z}\n'+'\n'.join(' '.join(map(str,r)) for r in B)+'\n')
    D=collections.defaultdict(collections.Counter)
    for c in cols:
        for a,b in itertools.permutations(c,2): D[a,b][(c[a]-c[b])%Z]+=1
    c4=sum(v>1 for (a,b),d in D.items() if a<b for v in d.values())
    c6=sum(D[c,a][(-x-y)%Z] for a,b,c in itertools.combinations(range(mb),3) for x in D[a,b] for y in D[b,c])
    tri=sum(len(list(itertools.combinations(c,3))) for c in cols)
    ov=[sum(D[a,b].values()) for a,b in itertools.combinations(range(mb),2)]
    print(name,'4cyc',c4,'6cyc',c6-tri,'columns shared per layer pair: min',min(ov),'max',max(ov),'disjoint pairs',ov.count(0))
