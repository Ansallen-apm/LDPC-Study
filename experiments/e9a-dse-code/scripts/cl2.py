"""CL2 (E1 LUT unless given) followed by u8 on the same frames. usage: cl2.py code [lut] [seed] [tag] -> data/cl2.jsonl"""
import sys;from lib import *
code=sys.argv[1];lut=sys.argv[2] if len(sys.argv)>2 and sys.argv[2] else H+'/CL2.lut';seed=int(sys.argv[3]) if len(sys.argv)>3 else 9201;tag=sys.argv[4] if len(sys.argv)>4 else 'E1lut'
os.makedirs(W+'/raw',exist_ok=True)
for r,n in((.002,3e5),(.004,3e5),(.006,6e4)):
    p=subprocess.run([W+'/bin/fastbf','sim','--code',cf(code),'--dec','lut','--lut',lut,'--pc','4','--lat','2','--iters','40','--p',str(r),'--pair','12','--frames',str(int(n)),'--errs','1000000000','--seed',str(seed),'--threads','1'],capture_output=True,text=True,cwd=W)
    if p.returncode: print(p.stderr);sys.exit(1)
    o=json.loads(p.stdout);J=o.pop('joint') # [cl2 iterations or cap+1, u8 iterations or 21=fail, count]
    n=o['frames'];ok=[0]*42;u=[0]*42
    for a,b,c in J: ok[a]+=c;u[a]+=c*min(b,20)
    x=dict(name=code,tag=tag,r=r,seed=seed,frames=n,und=o["undetected"] if "undetected" in o else None,bothfail=sum(c for a,b,c in J if b==21 and a==41),cap={})
    for cap in(8,10,12,15,20,25,30,40):
        e=sum(ok[cap+1:]);x['cap'][cap]=dict(esc=e,avg=sum(min(i,cap)*k for i,k in enumerate(ok))/n,u8_per_frame=sum(u[cap+1:])/n if cap>=12 else None)
    add('cl2.jsonl',x);print(json.dumps(x),flush=True)
