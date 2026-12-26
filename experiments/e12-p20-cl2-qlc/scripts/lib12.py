"""Channel files at any RBER (same model as sim/channels.py), decoder calls, resumable JSONL output, interpolation with confidence limits."""
import sys,os,json,math,subprocess,fcntl
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));R=os.path.abspath(H+'/../..');W=os.environ.get('E12W','/tmp/claude-0/s/274633766428/scratchpad/e12')
sys.path.insert(0,R+'/sim')
from channels import *
from scipy.stats import beta
NU=dict(g=None,t6=6,t10=10);CELL=dict(tlc=TLC,qlc=QLC);CODE={'P20':R+'/experiments/e9b-dse-hw/codes/P20.txt','C4-orth':R+'/sim/codes/C4-orth.txt'}
E9B=R+'/experiments/e9b-dse-hw'
def put(f,P,L,meta):
    with open(f+'.tmp','w') as h:
        h.write('# '+meta+'\n');[h.write(f'{P[0,s]:.9e} {P[1,s]:.9e} {L[s]:.5f}\n') for s in range(P.shape[1])]
    os.replace(f+'.tmp',f)
def gen(name,r):
    """name = qlc_b0_t10_r3 (optimal reads at page RBER r) | qlc_b0_ret_stale_r3 (r = retention shift S; fresh page RBER 3e-3, Gaussian, as sim/channels.py)
    | asym_<ratio p10/p01> (hard read, average RBER r). Returns (file, rber, mi, p01, p10)"""
    os.makedirs(W+'/ch',exist_ok=True);f=f'{W}/ch/{name}_{r:.6f}.dmc';v=name.split('_')
    if v[0]=='asym':
        a=float(v[1]);p01=2*r/(1+a);p10=a*p01;P=np.array([[1-p01,p01],[p10,1-p10]]);L=llr(P);meta=f'hard read, p01={p01:.6g} p10={p10:.6g}'
    else:
        c=CELL[v[0]];k=c['pages'].index(v[1]);hard=v[-1]=='r1'
        if v[2]=='ret':
            S=r;sp=solve_page(c,k,3e-3,None);m0,s0=levels(c,sp);R0=refs(m0,s0,None);d0=0 if hard else best_d(c,k,m0,s0,R0,None);L0=llr(page(c,k,m0,s0,R0,None,d0));mu,sg=levels(c,sp,S,S/2)
            if v[3]=='recal': R1=refs(mu,sg,None);P=page(c,k,mu,sg,R1,None,0 if hard else best_d(c,k,mu,sg,R1,None));L=llr(P)
            else: P=page(c,k,mu,sg,R0,None,d0);L=L0 if v[3]=='stale' else llr(P)
            meta=f'{name} S={S} W={S/2}'
        else:
            nu=NU[v[2]];sp=solve_page(c,k,r,nu);mu,sg=levels(c,sp);R1=refs(mu,sg,nu);d=0 if hard else best_d(c,k,mu,sg,R1,nu);P=page(c,k,mu,sg,R1,nu,d);L=llr(P);meta=f'{name} rber={r} sigma_p={sp:.5f} d={d:.2f}'
    if not os.path.exists(f): put(f,P,L,meta)
    h=P.shape[1]//2;return f,float(rber(P)),float(mi(P)),float(P[0,h:].sum()),float(P[1,:h].sum())
def load(f): p=f'{H}/data/{f}';return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
def add(f,o):
    with open(f'{H}/data/{f}','a') as h: fcntl.flock(h,2);h.write(json.dumps(o)+'\n')
def mc(f,code,ch,r,frames,seed,errs=1e9,tmax=1e9,grp=''):
    """one u8 point with e9; skipped when the same point is already in data/f"""
    r=round(r,6)
    for o in load(f) if f else []:
        if (o['name'],o['ch'],o['r'],o['seed'],o['grp'])==(code,ch,r,seed,grp): return o
    dm,rb,m,a,b=gen(ch,r);p=subprocess.run([W+'/bin/e9','mc','--code',CODE[code],'--specs',H+'/specs.txt','--only','u8','--chan','file','--dmc',dm,'--frames',str(int(frames)),'--errs',str(errs),'--tmax',str(tmax),'--seed',str(seed)],capture_output=True,text=True)
    if p.returncode: raise RuntimeError(p.stderr)
    o=json.loads(p.stdout);[o.pop(k,None) for k in('txt','eps','retry','saved','tag','mode','code','chan','spec')];o.update(name=code,ch=ch,r=r,grp=grp,rber=rb,mi=m,p01=a,p10=b);
    if f: add(f,o)
    return o
def cp(e,n): return (beta.ppf(.025,e,n-e+1) if e else 0.,beta.ppf(.975,e+1,n-e) if e<n else 1.)
def cross(pts,t,emin=10):
    """pts (x,e,n); log-linear crossing of FER t in x between neighbouring points with >=emin errors; (mid,lo,hi,errors of the two points)"""
    q=sorted((x,e,n) for x,e,n in pts if e>=emin);F=lambda s:[e/n if s==0 else cp(e,n)[0 if s<0 else 1] for x,e,n in q]
    m=F(0);i=next((i for i in range(len(q)-1) if m[i]<=t<=m[i+1]),None)
    if i is None: return None
    (a,ea,_),(b,eb,_)=q[i],q[i+1];g=lambda s:a+(b-a)*(math.log(t)-math.log(F(s)[i]))/(math.log(F(s)[i+1])-math.log(F(s)[i]))
    return g(0),g(1),g(-1),(ea,eb)
