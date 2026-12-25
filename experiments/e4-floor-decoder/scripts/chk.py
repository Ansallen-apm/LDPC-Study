import sys,collections
from ts import Code
code,crit,dump=sys.argv[1:4];c=Code(code);K={}
for l in open(crit):
    t=l.split();a=int(t[0]);K[c.canon(tuple(map(int,t[2:2+a])))]=(t[-2],t[-1])
C=collections.Counter()
for l in open(dump):
    p=l.split(';')
    if p[0]!='a7' or p[6].strip()=='-':continue
    b=tuple(map(int,p[6].split()))
    if c.ab(b)==(5,8): C[K.get(c.canon(b))]+=1
print(dump,'(5,8) MC failures by noise-free (critical number, fraction) of their orbit:',dict(C))
