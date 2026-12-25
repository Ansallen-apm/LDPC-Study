"""P(fail | w) curve of one code. usage: fw.py code centre_weight seed -> data/fw.jsonl"""
import sys;from lib import *
code,w0,seed=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]);w=round(w0*1.09);step=max(1,round(w0*.03));k=0
while True:
    p=subprocess.run([W+'/bin/e9','fw','--code',cf(code),'--specs',H+'/specs.txt','--only','u8,u8i40','--w',str(w),'--p','0.01','--frames','3e6','--errs','100','--tmax','150','--seed',str(seed+w)],capture_output=True,text=True)
    r=[json.loads(l) for l in p.stdout.splitlines()];o=dict(name=code,w=w,frames=r[0]['frames'],err20=r[0]['ferr'],err40=r[1]['ferr'],und=r[0]['und'],seed=seed+w,sec=r[1]['sec']);add('fw.jsonl',o);print(o,flush=True);k+=1
    if o['err20']<10 or k>12: break
    w-=step
