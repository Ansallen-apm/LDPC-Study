"""runs/*.json + *.err -> results.csv, summary.csv (RBER at matched FER, paired bootstrap CI), gap to normal-approximation limit"""
import json,glob,re,os,numpy as np
from scipy.stats import beta,norm
from scipy.optimize import brentq
rng=np.random.default_rng(1);R={}
for f in sorted(glob.glob('runs/*.json')):
    try:o=json.load(open(f))
    except Exception:continue
    t=os.path.basename(f)[:-5];g,c=t.split('__',1);m=re.match(r'(.*)_(0\.\d+)$',g);e=np.array([int(l.split()[0]) for l in open(f[:-5]+'.err')],int)
    o.update(chan=m[1],code=c,err=e);R[m[1],float(m[2]),c]=o
with open('results.csv','w') as w:
    w.write('channel,rber,code_or_mode,seed,frames,frame_errors,fer,ci95_lo,ci95_hi,undetected,avg_iter,it99.9\n')
    for (ch,p,c),o in sorted(R.items()):
        n,k=o['frames'],o['ferr'];lo=beta.ppf(.025,k,n-k+1) if k else 0;hi=beta.ppf(.975,k+1,n-k);o['ci']=(lo,hi)
        assert len(o['err'])==k
        w.write(f"{ch},{p},{c},2026,{n},{k},{k/n:.4g},{lo:.3g},{hi:.3g},{o['undetected']},{o['avgit']},{o['it999']}\n")
def cv(P):
    a=P.mean(0);L=np.log2(P/a);C=.5*(P*L).sum();return C,.5*(P*(L-C)**2).sum()
def dmc(p): return np.array([[1-p,p],[p,1-p]])
def na_bsc(N,K,fer): return brentq(lambda p:(lambda C,V:norm.sf((N*C-K+.5*np.log2(N))/np.sqrt(N*V)))(*cv(dmc(p)))-fer,.004,.03)
def cross(x,k,n,ft): # RBER where log FER = log ft, line through two points
    y=np.log(np.maximum(k,.5)/n);return x[0]+(np.log(ft)-y[0])*(x[1]-x[0])/(y[1]-y[0])
out=[]
for ch in sorted({k[0] for k in R}):
    codes=sorted({k[2] for k in R if k[0]==ch})
    for c in codes:
        if c=='C4' or (ch,)==(): continue
        ps=sorted(p for p in {k[1] for k in R if k[0]==ch} if (ch,p,c) in R and (ch,p,'C4') in R and p>.0065)
        if len(ps)<2: continue
        ps=ps[-2:];A=[R[ch,p,'C4'] for p in ps];B=[R[ch,p,c] for p in ps];n=[min(a['frames'],b['frames']) for a,b in zip(A,B)]
        ea=[np.bincount(a['err'][a['err']<m],minlength=m) for a,m in zip(A,n)];eb=[np.bincount(b['err'][b['err']<m],minlength=m) for b,m in zip(B,n)]
        ka=np.array([x.sum() for x in ea]);kb=np.array([x.sum() for x in eb]);nn=np.array(n)
        ft=1e-2;d=lambda ka,kb:100*(cross(ps,kb,nn,ft)/cross(ps,ka,nn,ft)-1)
        # paired bootstrap over frames: multinomial on (both, C4 only, other only, none)
        cells=[[int((x&y).sum()),int((x&~y&1).sum()),int((~x&1&y).sum())] for x,y in zip(ea,eb)];bs=[]
        for _ in range(4000):
            q=[rng.multinomial(m,np.r_[z,m-sum(z)]/m) for z,m in zip(cells,n)];bs.append(d(np.array([z[0]+z[1] for z in q]),np.array([z[0]+z[2] for z in q])))
        lo,hi=np.percentile(bs,[2.5,97.5]);out.append((ch,c,ps,ka,kb,n,cross(ps,ka,nn,ft),cross(ps,kb,nn,ft),d(ka,kb),lo,hi,cells))
with open('summary.csv','w') as w:
    w.write('channel,code_or_mode,rber_points,C4_errors,code_errors,frames,C4_rber@fer1e-2,code_rber@fer1e-2,delta_pct,ci95_lo,ci95_hi\n')
    for o in out:
        s=f"{o[0]},{o[1]},{'/'.join(map(str,o[2]))},{'/'.join(map(str,o[3]))},{'/'.join(map(str,o[4]))},{'/'.join(map(str,o[5]))},{o[6]:.6f},{o[7]:.6f},{o[8]:+.2f},{o[9]:+.2f},{o[10]:+.2f}";w.write(s+'\n');print(s,'both/C4only/codeonly',o[11])
print('BSC normal-approximation limit at FER 1e-2: N=37376 K=33280',f'{na_bsc(37376,33280,1e-2):.5f}','| N=36864 K=32768',f'{na_bsc(36864,32768,1e-2):.5f}')
for o in out:
    if o[0]=='bsc': N,K=(36864,32768) if o[1]=='n144' else (37376,33280);print(' BSC fraction of limit',o[1],f'{o[7]/na_bsc(N,K,1e-2):.4f}','C4',f'{o[6]/na_bsc(37376,33280,1e-2):.4f}')
