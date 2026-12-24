"""Find slot patterns (which cycles of a period T carry a layer) giving the easiest masks, then try construction.
usage: explore.py mb nb Z lanes D T ntry secs seed"""
import sys,itertools,random,subprocess,json
mb,nb,Z,lanes,D,T,ntry,secs,seed=[int(x) for x in sys.argv[1:]]
random.seed(seed)
def score(sl):
    # expected-6-cycle proxy: uniform weight over allowed masks, after a few multiplicative row-balancing steps
    ok=[[min(abs(a-b),T-abs(a-b))>=D for b in sl] for a in sl];M=[]
    for a in range(mb):
        for b in range(a+1,mb):
            if ok[a][b]:
                for c in range(b+1,mb):
                    if ok[a][c] and ok[b][c]:
                        for d in range(c+1,mb):
                            if ok[a][d] and ok[b][d] and ok[c][d]: M.append((a,b,c,d))
    if len(M)<8: return 1e9,len(M)
    x=[1.]*mb
    for _ in range(25):
        w=[x[a]*x[b]*x[c]*x[d] for a,b,c,d in M];s=sum(w);r=[1e-9]*mb
        for q,m in zip(w,M):
            for a in m:r[a]+=q/s*mb/4
        x=[min(1e6,max(1e-6,v*(1/u)**.25)) for v,u in zip(x,r)]
    imb=max(r)-min(r);n=[[0]*mb for _ in sl]
    for q,m in zip(w,M):
        for a,b in itertools.combinations(m,2):n[a][b]+=q/s*nb
    e=sum(n[a][b]*n[b][c]*n[a][c] for a,b,c in itertools.combinations(range(mb),3))/Z
    return e+3000*max(0,imb-.15),len(M)
C=T*lanes;seen={}
def ev(s):
    sl=tuple(s)
    if sl not in seen: seen[sl]=score(sl)
    return seen[sl]
best=[]
starts=[[i*T//mb for i in range(mb)]]+[sorted(random.sample([t for t in range(T) for _ in range(lanes)],mb)) for _ in range(6 if mb<=16 else 1)]
for s in starts:
    cur=ev(s)
    for _ in range(120 if mb<=16 else 15):
        t=s[:];i=random.randrange(mb);t[i]=random.randrange(T);t.sort()
        if any(t.count(v)>lanes for v in t): continue
        n=ev(t)
        if n[0]<=cur[0]: s,cur=t,n
seenl=sorted(seen.items(),key=lambda x:x[1][0]);out=0;last=[]
for sl,sc in seenl:
    if any(abs(sc[0]-q)<1e-3 for q in last): continue   # rotations/reflections
    last.append(sc[0]);out+=1
    if out>ntry: break
    f=f'codes/x{mb}_D{D}_T{T}_{out}.txt'
    r=subprocess.run(['./construct',str(mb),str(nb),str(Z),'4',str(D),str(T),','.join(map(str,sl)),str(seed),str(secs),f],capture_output=True,text=True).stdout.strip()
    j=json.loads(r);print(f'T={T} D={D} proxyE6={sc[0]:.0f} masks={sc[1]} used={j.get("used")} maxrep={j.get("maxrep")} rowwt={j.get("rowwt")} mrank={j.get("maskrank")} placed={j.get("placed")}/{nb} t={j.get("sec")}s slots={",".join(map(str,sl))} {f}',flush=True)
