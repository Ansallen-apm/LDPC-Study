"""the waterfall-region 'stuck_small' u8 frames again with 2000 iterations: trapping set or just late convergence? -> data/longrun.jsonl"""
import sys;from lib import *;done={o.get('state') for o in load('longrun.jsonl')}
for s in load('small_sets.jsonl'):
    if s['dec']!='u8' or s['cls'] not in('stuck_small','stuck_large') or s['state'] in done: continue
    f=W+'/out/lr.txt';open(f,'w').write(f"x;0;0;{s['herr']};0;0;-;{s['state']}\n")
    p=subprocess.run([W+'/bin/e9','replay','--code',cf(s['name']),'--specs',H+'/specs.txt','--only','u8i2000','--in',f,'--sel','x','--out',W+'/out/lr.out']+charg(s['chan'],s['rber']),capture_output=True,text=True)
    if p.returncode: print(p.stderr);continue
    o=json.loads(p.stdout);b=open(W+'/out/lr.out').read().split(';');x=dict(name=s['name'],cls200=s['cls'],herr=s['herr'],state=s['state'],chan=s['chan'],rber=s['rber'],ab200=s['ab200'],solved=o['ferr']==0,it=o['avgit'],res2000=int(b[4]) if len(b)>4 else 0);print({k:v for k,v in x.items() if k!='state'});add('longrun.jsonl',x)
