"""Runs every evaluation point (report seed 2026, tuning used seed 7) -> raw/runs.jsonl (resumable). 2 worker threads.
Usage: python3 run_all.py [main|fine|ext|soft ...]"""
import subprocess,json,sys,os,threading
from concurrent.futures import ThreadPoolExecutor
D=os.path.dirname(os.path.abspath(__file__));os.chdir(D)
DEC={'CL2':'--dec lut --lut luts/CL2.lut --pc 4 --lat 2 --iters 30','CL1':'--dec lut --lut luts/CL1.lut --pc 4 --lat 2 --iters 30',
 'CL2i':'--dec lut --lut luts/CL2.lut --pc 1 --lat 0 --iters 30','CL2p9':'--dec lut --lut luts/CL2.lut --pc 9 --lat 2 --iters 30',
 'FL2':'--dec lut --lut luts/FL2.lut --pc 146 --iters 30','FL1':'--dec lut --lut luts/FL1.lut --pc 146 --iters 30',
 'clbf':'--dec clbf --iters 60','PGDBF':'--dec pgdbf --pflip 0.9 --iters 100','NMS':'--dec nms --qm 4 --qp 6 --amp 7 --iters 20',
 'MS1':'--dec nms --qm 4 --qp 5 --amp 5 --thr 9 --rec 2,2 --iters 20',
 'MS2':'--dec nms --qm 4 --qp 5 --amp 5 --thr 4 --rec 1,3 --iters 20','MS3':'--dec nms --qm 4 --qp 5 --amp 5 --thr 1,3,5 --rec 0,1,2,4 --iters 20',
 'CL2S':'--dec lut --lut luts/CL2S.lut --pc 4 --lat 2 --iters 30 --bfw 1,0','PGDBFS':'--dec pgdbf --pflip 0.9 --iters 100 --bfw 2,0'}
J=[]
def add(grp,dec,chan,r,frames,errs=10**9,pair=1,code='C4',extra=''): J.append((grp,dec,chan,r,int(frames),int(errs),pair,code,extra))
CH=['tlc_CSB','tlc_MSB','qlc_b0','qlc_b3']
for c in CH:
    for t in('g','t6'):
        for r in(2,3,4,5,6,7,7.5):
            ch=f'{c}_{t}_r1'
            for d,n in(('CL2',12000),('CL1',5000),('FL2',4000),('FL1',4000),('MS2',4000),('MS3',4000),('PGDBF',2000 if r<6 else 400)): add('main',d,ch,r,n)
for ch in('tlc_CSB_g_r1','qlc_b0_t6_r1'):
    for r in(4,4.5,5,5.5,6,6.5,7,7.5,8):
        for d in('CL2','CL1','FL2','FL1','MS2','MS3','NMS','PGDBF'):
            lim={'CL2':(4,6.5),'CL1':(4,6),'FL2':(4,5.5),'FL1':(4,5),'MS2':(5.5,7),'MS3':(6,7.5),'NMS':(7,8),'PGDBF':(4.5,5.5)}[d]
            if lim[0]<=r<=lim[1]: add('fine',d,ch,r,40000 if d!='PGDBF' else 15000,100,0)
for r in(2,3,4): add('ext','CL2','tlc_CSB_g_r1',r,300000,100,0)
for r in(2,4,5,6):
    for d in('CL2i','CL2p9','clbf','MS1'): add('ext',d,'tlc_CSB_g_r1',r,3000)
    for ch in('tlc_LSB_g_r1','tlc_LSB_t6_r1'): add('ext','CL2',ch,r,10000)
    add('ext','CL2','tlc_CSB_g_r1',r,10000,code='C4b'); add('ext','NMS','tlc_CSB_g_r1',r,2000,10**9,0,'C4','--layerstat 1')
for t in('g','t6','t10'):
    for c in('tlc_CSB','qlc_b0'):
        for r in(8,10,11,12):
            add('soft','CL2S',f'{c}_{t}_r3',r,4000);add('soft','PGDBFS',f'{c}_{t}_r3',r,600)
# At equal page RBER the 1-read channels are nearly the same DMC: one common seed would replay the same frames on every channel,
# so pooled counts would not be independent. Main-grid channels therefore get distinct seeds (decoders stay paired per channel).
def seed(g,ch): return 2026 if g!='main' else 2100+['tlc_CSB_g_r1','tlc_CSB_t6_r1','tlc_MSB_g_r1','tlc_MSB_t6_r1','qlc_b0_g_r1','qlc_b0_t6_r1','qlc_b3_g_r1','qlc_b3_t6_r1'].index(ch)
def key(j): return '|'.join(map(str,j[:4]+j[7:]+(j[4],)))
if __name__=='__main__':
    want=sys.argv[1:] or['main','fine','ext','soft'];done=set()
    if os.path.exists('raw/runs.jsonl'): done={json.loads(l)['key'] for l in open('raw/runs.jsonl')}
    lk=threading.Lock()
    def go(j):
        g,d,ch,r,n,e,p,code,x=j
        o=subprocess.run(f'./fastbf sim --code ../../sim/codes/{code}.txt --chan file --dmc ../../sim/channels/{ch}_{r*1e-3:.4f}.dmc {DEC[d]} --pair {p} --frames {n} --errs {e} --seed {seed(g,ch)} --threads 1 {x}',shell=True,capture_output=True,text=True)
        if o.returncode: print(j,o.stderr);return
        v=json.loads(o.stdout);v.update(key=key(j),grp=g,dec=d,chan=ch,r=r*1e-3,code=code)
        with lk: open('raw/runs.jsonl','a').write(json.dumps(v)+'\n')
    todo=[j for j in J if j[0] in want and key(j) not in done];print(len(todo),'jobs');
    with ThreadPoolExecutor(int(os.environ.get('W','2'))) as ex: list(ex.map(go,todo))
