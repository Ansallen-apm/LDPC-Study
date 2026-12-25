"""structure + schedule of every delivered code -> data/codes.jsonl"""
import sys;from lib import *
import check
done={o['name'] for o in load('codes.jsonl')}
for n in sys.argv[1:]:
    if n in done: continue
    k=check.check(cf(n));o={x:k.get(x) for x in('mb','nb','N','rowwt','colwt','pairs_disjoint','connected','c4','c6','c8','girth8','rank','K')};o['name']=n;o['enc']={x:v for x,v in k.items() if x not in o and x!='file'}
    for D in(3,4):
        for F in(1,2): s=json.loads(subprocess.run([W+'/bin/schedule',cf(n),str(D),str(F),'1','1','8'],capture_output=True,text=True).stdout);o[f'T_D{D}_F{F}']=s['T'];o[f'opt_D{D}_F{F}']=s['optimal']
    s=json.loads(subprocess.run([W+'/bin/codesearch6','--in',cf(n),'--report','1'],capture_output=True,text=True).stdout or '{}');o['ts58']=s.get('ts58');o['k23']=s.get('k23')
    add('codes.jsonl',o);print(json.dumps(o),flush=True)
