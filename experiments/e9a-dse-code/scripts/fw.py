"""P(fail | w) curve of one code. usage: fw.py code centre_weight|w1,w2,.. seed -> data/fw.jsonl"""
import sys;from lib import *
code,seed=sys.argv[1],int(sys.argv[3]);fine=[int(x) for x in sys.argv[2].split(',')] if ',' in sys.argv[2] else None;w0=float(fine[0] if fine else sys.argv[2]);w=round(w0*1.09);step=max(1,round(w0*.03));k=0
while True:
    if fine is not None:
        if not fine: break
        w=fine.pop(0)
    p=subprocess.run([W+'/bin/e9','fw','--code',cf(code),'--specs',H+'/specs.txt','--only','u8,u8i40','--w',str(w),'--p','0.01','--frames','3e6','--errs','100','--tmax','150','--seed',str(seed+w)],capture_output=True,text=True)
    r=[json.loads(l) for l in p.stdout.splitlines()];o=dict(name=code,w=w,frames=r[0]['frames'],err20=r[0]['ferr'],err40=r[1]['ferr'],und=r[0]['und'],seed=seed+w,sec=r[1]['sec']);add('fw.jsonl',o);print(o,flush=True);k+=1
    if fine is None and (o['err20']<10 or k>12): break
    w-=step
