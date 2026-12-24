"""Grid search for low-precision layered MS (tuning seed 7, BSC RBER 0.6%), then confirm the best. Writes raw/tune_ms.csv"""
import subprocess,json,itertools,csv
from concurrent.futures import ThreadPoolExecutor
def run(o,p,n):
    d=json.loads(subprocess.run(f'./fastbf sim --code ../../sim/codes/C4.txt --dec nms --iters 20 --p {p} --frames {n} --errs 100 --threads 1 --seed 7 {o}',shell=True,capture_output=True,text=True).stdout);return d['fer'],d['avgit']
G=[]
for amp,qp,a in itertools.product((3,5,7,9),(5,),(1,2,3)): G.append(('ms1',f'--qm 5 --qp {qp} --amp {amp} --thr 15 --rec {a},{a}'))
for t,(a,b),amp in itertools.product((3,4,5),((1,2),(1,3),(1,4),(0,3),(2,4)),(3,5,7)): G.append(('ms2',f'--qm 4 --qp 5 --amp {amp} --thr {t} --rec {a},{b}'))
for th,re,amp in itertools.product(('1,3,6','1,3,5','2,4,6'),('0,1,3,5','0,1,2,4','1,2,3,5'),(5,7)): G.append(('ms3',f'--qm 4 --qp 5 --amp {amp} --thr {th} --rec {re}'))
with ThreadPoolExecutor(2) as ex:
    R=[(k,o,*r) for (k,o),r in zip(G,ex.map(lambda x:run(x[1],.006,192),G))]
    out=[]
    for k in('ms1','ms2','ms3'):
        for _,o,_,_ in sorted([r for r in R if r[0]==k],key=lambda r:(r[3]+30*r[2]))[:4]:
            r=list(ex.map(lambda p:run(o,p,2000),(.004,.006,.007)));out.append((k,o,*sum(r,())));print(out[-1],flush=True)
csv.writer(open('raw/tune_ms.csv','w')).writerows([('kind','opts','fer@.4%','it@.4%','fer@.6%','it@.6%','fer@.7%','it@.7%')]+out)
