"""CL2 escalation versus RBER (no fallback run), to find where it reaches 1% and 10%. usage: cl2wf.py code... -> data/cl2wf.jsonl"""
import sys;from lib import *
R0=dict(C4=.0064,P15=.0058,P17=.0069,P18=.0074,P20=.0084,P22=.0094);R0['C4-orth']=.0064
for n in sys.argv[1:]:
    for q in(.86,.92,.97,1.02,1.08,1.15):
        r=R0[n]*q;p=subprocess.run([W+'/bin/fastbf','sim','--code',cf(n),'--dec','lut','--lut',H+'/CL2.lut','--pc','4','--lat','2','--iters','40','--p',str(r),'--frames','15000','--errs','1000000000','--seed','9211','--threads','1'],capture_output=True,text=True,cwd=W);o=json.loads(p.stdout);h=o['hist']
        h[40]-=o['ferr'];x=dict(name=n,r=r,frames=o['frames'],avg40=o['avgit'],esc={c:o['frames']-sum(h[:c+1]) for c in(8,10,12,15,20,25,30,40)});add('cl2wf.jsonl',x);print(x,flush=True)
