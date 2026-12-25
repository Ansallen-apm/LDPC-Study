"""Natural row order against a slot list. usage: verify_sched.py code.txt D T slots"""
import sys;from check import load
_,_,_,B=load(sys.argv[1]);D,T=int(sys.argv[2]),int(sys.argv[3]);s=list(map(int,sys.argv[4].split(',')));M=B>=0;n=len(s)
print(sys.argv[1],'D',D,'T',T,'violations',sum(bool((M[a]&M[b]).any()) and min(abs(s[a]-s[b]),T-abs(s[a]-s[b]))<D for a in range(n) for b in range(a)))
