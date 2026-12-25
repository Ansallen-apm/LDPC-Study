"""u8 waterfall against C4, same frames for every code (paired bootstrap). usage: wf_u8.py frames seed"""
import subprocess,json,numpy as np,sys
F,seed=int(float(sys.argv[1])),sys.argv[2];C=[('C4','../../sim/codes/C4.txt')]+[(x,f'codes/{x}.txt') for x in('E5-U','E5-P22','E5-M14')]
ch={'bsc':[(.0077,['--p','0.0077']),(.0081,['--p','0.0081'])],'tlc_MSB_t10_r3':[(p,['--chan','file','--dmc',f'../../sim/channels/tlc_MSB_t10_r3_{p:.4f}.dmc']) for p in(.0145,.0150)]}
raw=open('data/wf_u8.jsonl','a');out=open('data/wf_u8_summary.jsonl','a');g=np.random.default_rng(1)
for cn,pts in ch.items():
    E={};P=[]
    for i,(p,arg) in enumerate(pts):
        for n,f in C:
            o='data/wfu8.tmp';r=json.loads(subprocess.run(['./bin/e4','wf','--code',f,'--specs','specs_u8.txt','--only','u8','--frames',str(F),'--seed',seed,'--out',o]+arg,capture_output=True,text=True,check=True).stdout.splitlines()[-1])
            x=np.zeros(F,bool);x[[int(l.split(';')[1]) for l in open(o)]]=True;E[n,i]=x;raw.write(json.dumps(r)+'\n');raw.flush()
        P.append(r['rber'])
    at=lambda a,b:P[0]+(np.log(1e-2)-np.log(a))*(P[1]-P[0])/(np.log(b)-np.log(a))
    pt={n:at(E[n,0].mean(),E[n,1].mean()) for n,_ in C};ix=[np.flatnonzero(np.any([E[n,k] for n,_ in C],axis=0)) for k in(0,1)];B={n:[] for n,_ in C}
    for b in range(1000):
        w=[g.poisson(1,i.size) for i in ix]
        for n,_ in C: B[n].append(at(*[(w[k]*E[n,k][ix[k]]).sum()/F for k in(0,1)]))
    for n,_ in C:
        d=(np.array(B[n])/np.array(B['C4'])-1)*100;s=dict(code=n,dec='u8',channel=cn,rbers=P,errors=[int(E[n,k].sum()) for k in(0,1)],frames=F,seed=int(seed),rber_at_fer1e2=float(pt[n]),delta_pct=round((pt[n]/pt['C4']-1)*100,3),ci=[round(float(q),3) for q in np.percentile(d,[2.5,97.5])]);print(json.dumps(s),flush=True);out.write(json.dumps(s)+'\n')
