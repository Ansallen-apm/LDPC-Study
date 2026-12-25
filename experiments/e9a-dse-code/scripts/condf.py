"""P(a7 fails | the 5 bits of a (5,8) set are wrong) -> predicted (5,8) FER, no Monte Carlo of the event itself. data/condfail.jsonl"""
import sys;from lib import *;from k23list import k23;from ts import Code
for n,ps in(('C4',(.005,.006,.007)),('P18',(.005,.006,.007)),('U18',(.006,)),('P20',(.005,.006,.007,.008)),('P22',(.006,.008)),('C4-orth',(.006,)),('P15',(.006,))):
    f=f'{W}/out/{n}_k23.txt'
    if not os.path.exists(f):
        c=Code(cf(n));S=[T for T in k23(c)[0] if c.ab(T)[1]==8]
        with open(f,'w') as h: [h.write('5 8 '+' '.join(map(str,T))+'\n') for T in S]
    for p in ps:
        o=json.loads(subprocess.run([W+'/bin/condfail','run','--code',cf(n),'--list',f,'--amp','7','--p',str(p),'--n',str(max(16,int(6e4/sum(1 for _ in open(f))))),'--out','/dev/null'],capture_output=True,text=True).stdout);o.update(name=n,p=p);add('condfail.jsonl',o);print(json.dumps(o),flush=True)
