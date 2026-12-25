"""Paired waterfall comparison against the first code. usage: waterfall.py amp frames seed name=code.txt ...
Runs `e3 mc` with the same noise positions for all codes at two RBERs; log-FER interpolation to 1e-2; paired bootstrap over frames."""
import sys,subprocess,json,os,numpy as np
amp,F,seed=sys.argv[1],int(float(sys.argv[2])),sys.argv[3];P=(.0075,.0078) if amp=='7' else (.0073,.0077)
R={}
for a in sys.argv[4:]:
    n,c=a.split('=');R[n]=[]
    for p in P:
        o=f'data/wf_{n}_a{amp}_{p}.txt';r=json.loads(subprocess.run(['./bin/e3','mc','--tag','wf','--code',c,'--amp',amp,'--p',str(p),'--frames',str(F),'--seed',seed,'--out',o],capture_output=True,text=True).stdout)
        x=np.zeros(F,bool);x[[int(l.split(';')[0]) for l in open(o)]]=True;R[n].append(x)
        open('data/waterfall.jsonl','a').write(json.dumps(dict(code=n,amp=int(amp),**r))+'\n')
def at(a,b):
    a,b=np.log(a),np.log(b);return P[0]+(np.log(1e-2)-a)*(P[1]-P[0])/(b-a)
base=sys.argv[4].split('=')[0];g=np.random.default_rng(1);B=1000
W=[g.poisson(1,(F,)).astype(np.float32) for _ in range(0)]
est={n:at(x[0].mean(),x[1].mean()) for n,x in R.items()}
bs={n:[] for n in R}
idx=[np.flatnonzero(np.any([R[n][k] for n in R],axis=0)) for k in(0,1)]
for b in range(B):
    w=[g.poisson(1,i.size) for i in idx]
    for n in R: bs[n].append(at(*[max((w[k]*R[n][k][idx[k]]).sum(),.5)/F for k in(0,1)]))
for n in R:
    d=(np.array(bs[n])/np.array(bs[base])-1)*100;o=dict(code=n,amp=int(amp),p=P,errors=[int(x.sum()) for x in R[n]],frames=F,seed=int(seed),rber_at_fer1e2=round(float(est[n]),7),delta_pct=round((est[n]/est[base]-1)*100,3),ci=[round(float(q),3) for q in np.percentile(d,[2.5,97.5])])
    print(json.dumps(o),flush=True);open('data/waterfall_summary.jsonl','a').write(json.dumps(o)+'\n')
