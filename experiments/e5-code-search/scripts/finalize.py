"""Pick mb parity block columns with rank(Hp)==rank(H), move them last, write file. usage: finalize.py in out"""
import sys,numpy as np,random
from check import load,expand,gf2_rank
f,o=sys.argv[1:];mb,nb,Z,B=load(f);H=expand(mb,nb,Z,B).toarray().astype(bool);r=gf2_rank(H)[0];M=B>=0;random.seed(1);full=gf2_rank(M)[0]
for t in range(100000):
    s=random.sample(range(nb),mb)
    if gf2_rank(M[:,s])[0]<full: continue
    if gf2_rank(H[:,np.concatenate([np.arange(c*Z,c*Z+Z) for c in s])])[0]==r: break
else: sys.exit('no parity set')
B=B[:,[c for c in range(nb) if c not in s]+s]
open(o,'w').write(f'{mb} {nb} {Z}\n'+'\n'.join(' '.join(map(str,x)) for x in B.tolist())+'\n');print(o,'rank',r,'tries',t+1)
