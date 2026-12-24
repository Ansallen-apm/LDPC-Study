import sys
# crit pilot p Z keep_extra out : keep crit<=4 orbits + keep_extra best others (by pilot), same weighting rule as mkweights
crit,pilot,p,Z,ke,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),sys.argv[6]
R=[]
for a,b in zip(open(crit),open(pilot)):
    a=a.split();b=b.split();n=int(a[0]);k=int(a[-2]);R.append((a[:2+n],float(a[-1])*Z*p**k if k<99 else 0,float(b[-1])))
A=[r for r in R if r[1]>0];B=sorted((r for r in R if r[1]==0),key=lambda r:-r[2])[:ke];K=A+B
s1=sum(r[1] for r in K) or 1;s2=sum(r[2] for r in K) or 1;K=[(h,x/s1,min(y/s2,.001)) for h,x,y in K];s2=sum(r[2] for r in K) or 1
open(out,'w').writelines(' '.join(h)+' %.4g\n'%(.6*x+.4*y/s2) for h,x,y in K);print(len(K),'sets')
