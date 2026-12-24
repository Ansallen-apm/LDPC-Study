# prepend degenerate sets: every single VN and every VN pair sharing a check (needed for soft channels)
import sys;sys.path.insert(0,sys.path[0]);from ts import Code
from collections import defaultdict
c=Code(sys.argv[1]);row=defaultdict(list)
for j,x in enumerate(c.col):
    for r,h in x: row[r].append((j,h))
S={(j*c.Z,) for j in range(c.nb)}
for r in row:
    for a,(j,h) in enumerate(row[r]):
        for j2,h2 in row[r][a+1:]: S.add(c.canon((j*c.Z+h%c.Z,j2*c.Z+h2%c.Z)))
with open(sys.argv[3],'w') as f:
    for T in sorted(S,key=lambda t:(len(t),t)): f.write('%d %d %s\n'%(*c.ab(T),' '.join(map(str,T))))
    f.write(open(sys.argv[2]).read())
print(len(S),'small sets')
