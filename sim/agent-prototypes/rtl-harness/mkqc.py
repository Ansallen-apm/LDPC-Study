# greedy girth-6 QC-LDPC: mb x nb, col weight dv, circulant Z; AFF3CT .qc output
import random,sys
mb,nb,Z,dv=map(int,sys.argv[1:5]); random.seed(1)
seen=[[set() for _ in range(mb)] for _ in range(mb)]
H=[[-1]*nb for _ in range(mb)]; deg=[0]*mb
for c in range(nb):
    for t in range(100000):
        rows=sorted(range(mb),key=lambda r:(deg[r],random.random()))[:dv]; rows.sort()
        s=[random.randrange(Z) for _ in rows]
        d=[(rows[i],rows[j],(s[i]-s[j])%Z) for i in range(dv) for j in range(i+1,dv)]
        if all(x not in seen[a][b] for a,b,x in d):
            for a,b,x in d: seen[a][b].add(x)
            for r,x in zip(rows,s): H[r][c]=x; deg[r]+=1
            break
    else: sys.exit("fail col %d"%c)
print(nb,mb,Z);print()
for r in H: print(*r)
print("row deg",deg,file=sys.stderr)
