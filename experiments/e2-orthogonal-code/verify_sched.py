"""Independent schedule check: replay 3 iterations cycle by cycle, track last-write cycle per block column, count reads issued too early.
usage: verify_sched.py code slots T D"""
import sys
from check import load
f,s,T,D=sys.argv[1:];mb,nb,Z,B=load(f);s=list(map(int,s.split(',')));T,D=int(T),int(D);assert s==sorted(s) and len(s)==mb
last={};bad=0
for it in range(3):
    for r in range(mb):
        t=it*T+s[r]
        for c in range(nb):
            if B[r,c]>=0:
                bad+=c in last and t-last[c]<D
        for c in range(nb):
            if B[r,c]>=0: last[c]=t
print(f,'T',T,'D',D,'hazards in 3 iterations:',bad)
