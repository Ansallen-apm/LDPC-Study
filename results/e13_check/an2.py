import re,collections,json,bisect
S='/tmp/claude-0/s/274633766428/scratchpad/e13/'
import statistics as st
D={}
for n in 'bf_phase bf_synd0 bf_lane1 bf_flane1 bf_slice0_0 ms_cmem0 ms_cnu0'.split():
    t=collections.defaultdict(dict)
    for l in open(f'u_{n}.log'):
        w=l.split()
        if len(w)==4 and w[0]=='I':
            try:
                v=float(w[3]); 
                if abs(v)<1e6: t[w[2].split('[')[0]].setdefault(w[2],{})[int(w[1])]=v
            except: pass
    # per-pin loss
    D[n]={p:q for b in t.values() for p,q in b.items()}
    print(n,{b:[round(st.mean(q[20]-q[s] for q in v.values())) for s in (100,200,320)] for b,v in t.items() if v and all(len(q)==4 for q in v.values())})
def loss(q,s):
    xs=[20,100,200,320]; ys=[0]+[q[20]-q[x] for x in xs[1:]]
    if s<=20: return 0
    for i in range(3):
        if s<=xs[i+1] or i==2: return ys[i]+(ys[i+1]-ys[i])*(s-xs[i])/(xs[i+1]-xs[i])
M=[('bf_phase','bf_phase'),('bf_synd','bf_synd0'),('rdlane','bf_lane1'),('bf_flane','bf_flane1'),('bf_slice','bf_slice0_0'),('ms_cmem','ms_cmem0'),('ms_cnu','ms_cnu0')]
for c in ('bp8c','p4f4c'):
    P={};s={}
    for l in open(f'sl_{c}.log'):
        w=l.split()
        if l[:2]=='P ':
            try:P[w[2]]=(w[1],float(w[3]))
            except: pass
        elif 'VIOL' in l: s[w[0]]=float(w[2])
    r=collections.defaultdict(list)
    for p,(m,k) in P.items():
        if abs(k)>1e6 or p not in s: continue
        pin=p.split('/')[1]
        if pin=='clk': continue
        for a,n in M:
            if m.startswith(a):
                q=D[n].get(pin)
                if q is None or len(q)<4:
                    b=pin.split('['); q=next((v for x,v in D[n].items() if x.split('[')[0]==b[0] and len(v)==4),None)
                    if q is None: break
                r[a+'.'+pin.split('[')[0]].append((k-loss(q,s[p]),k,s[p],p)); break
    print('##',c)
    for k,v in sorted(r.items(),key=lambda x:min(x[1]))[:9]: w=min(v); print(f'{k:16s} before {min(a[1] for a in v):7.1f} after {w[0]:7.1f} (slack {w[1]:.0f} slew {w[2]:.0f} {w[3]}) neg {sum(a[0]<0 for a in v)}; <-52.6: {sum(a[0]<-52.6 for a in v)}')
