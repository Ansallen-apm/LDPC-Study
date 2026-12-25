"""Classify the failures of one mc output file. usage: classify.py code file base(u8|a7) -> dict (PREREG classes)"""
import sys;from collections import defaultdict
from itertools import combinations
from lib import *
class G:
    def __init__(s,n):
        t=open(cf(n)).read().split();s.mb,s.nb,s.Z=map(int,t[:3]);B=[list(map(int,t[3+r*s.nb:3+(r+1)*s.nb])) for r in range(s.mb)]
        s.col=[[(r,B[r][c]) for r in range(s.mb) if B[r][c]>=0] for c in range(s.nb)]
    def checks(s,v): c,x=divmod(v,s.Z);return [r*s.Z+(x-h)%s.Z for r,h in s.col[c]]
    def ab(s,bits):
        n=defaultdict(int)
        for v in bits:
            for k in s.checks(v): n[k]+=1
        return len(bits),sum(x&1 for x in n.values())
    def k23(s,bits):
        """(5,8) sets (K2,3 in the VN graph) inside the residual"""
        N={v:set(s.checks(v)) for v in bits};adj={v:{w for w in bits if w!=v and N[v]&N[w]} for v in bits};o=[]
        for a,b in combinations(bits,2):
            for t in combinations(sorted(adj[a]&adj[b]),3): o.append(tuple(sorted((a,b)+t)))
        return [x for x in set(o) if s.ab(x)==(5,8)]
def classify(code,f,base):
    g=G(code);D=defaultdict(dict)
    for l in open(f):
        v=l.rstrip('\n').split(';');D[v[1]][v[0]]=v
    C=dict(n=0,undetected=0,slow40=0,slow200=0,stuck_small=0,stuck_large=0,small20=0,small20_58=0,small200_58=0);sets=[]
    for i,d in D.items():
        if base not in d: continue
        C['n']+=1;b=d[base];C['undetected']+=any(x[2]=='1' for x in d.values());bits=[] if b[6]=='-' or int(b[4])>20 else list(map(int,b[6].split()))
        rec=dict(id=i,herr=int(b[3]),res20=int(b[4]),state=b[7])
        if bits:
            C['small20']+=1;rec['ab20']=g.ab(bits);k=g.k23(bits);C['small20_58']+=bool(k);rec['n58']=len(k)
        L=d.get(base+'i200')
        if L is None: rec['cls']='slow40' if base+'i40' not in d else 'slow200'
        else:
            rec['res200']=int(L[4])
            if int(L[4])<=20: b2=list(map(int,L[6].split()));rec['cls']='stuck_small';rec['ab200']=g.ab(b2);rec['bits']=b2;k=g.k23(b2);C['small200_58']+=bool(k);rec['n58_200']=len(k)
            else:
                rec['cls']='stuck_large'
                if L[6]!='-': b2=list(map(int,L[6].split()));rec['ab200']=g.ab(b2);rec['bits']=b2
        if base+'i40' in d or rec['cls']!='slow200': C[rec['cls']]+=1
        else: C['slow200']+=1
        if bits or 'bits' in rec: sets.append(rec)
    return C,sets
if __name__=='__main__':
    C,S=classify(*sys.argv[1:4]);print(json.dumps(C));[print(json.dumps(x)) for x in S]
