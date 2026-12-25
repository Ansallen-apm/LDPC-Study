import subprocess,json,os,sys,math,fcntl
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));W=os.environ.get('E9W','/tmp/claude-0/s/274633766428/scratchpad/e9a')
sys.path.insert(0,H+'/scripts');from mkch import gen
STD={'C4':H+'/../../sim/codes/C4.txt','C4-orth':H+'/../../sim/codes/C4-orth.txt'}
def cf(n): return STD.get(n) or (H+f'/codes/{n}.txt' if os.path.exists(H+f'/codes/{n}.txt') else W+f'/codes/{n}.txt')
def charg(ch,r): return ['--p',repr(round(r,7))] if ch=='bsc' else ['--chan','file','--dmc',gen(W+'/ch',ch,round(r,5))]
def add(f,o):
    with open(H+'/data/'+f,'a') as h: fcntl.flock(h,2);h.write(json.dumps(o)+'\n')
def load(f):
    p=H+'/data/'+f;return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def mc(code,ch,r,frames,seed,specs='u8,u8i40,u8i200',errs=1e9,tmax=1e9,file=None,grp='',out=None):
    """one direct-MC point; first spec is the base decoder. Returns {spec:row}; appended to data/file when file is given"""
    cmd=[W+'/bin/e9','mc','--code',cf(code),'--specs',H+'/specs.txt','--only',specs,'--frames',str(int(frames)),'--errs',str(errs),'--tmax',str(tmax),'--seed',str(seed)]+charg(ch,r)
    if out: cmd+=['--out',out]
    p=subprocess.run(cmd,capture_output=True,text=True)
    if p.returncode: raise RuntimeError(p.stderr)
    R={}
    for l in p.stdout.splitlines():
        o=json.loads(l);o['chan']=ch;o['r']=r;o['grp']=grp;o['name']=code;R[o['spec']]=o
        for k in('txt','eps','retry','saved','tag','mode'):o.pop(k,None)
        if file: add(file,o)
    return R
def caps(R):
    """FER for every iteration cap 1..40 from the 20- and 40-iteration histograms (same frames)"""
    h=R['u8']['hist'];g=R['u8i40']['hist'];n=R['u8']['frames'];f={};c=0
    ok=[0]*41
    for i in range(min(20,len(h))): ok[i]=h[i]
    ok[20]=(h[20] if len(h)>20 else 0)-R['u8']['ferr']
    for i in range(21,min(41,len(g))): ok[i]=g[i]
    if len(g)>40: ok[40]-=R['u8i40']['ferr']
    for i in range(41): c+=ok[i];f[i]=(n-c)
    return f,n
def interp(pts,t):
    """pts sorted (r,errors,frames); log-linear RBER at FER t; needs a bracket with >=10 errors each side"""
    pts=sorted(p for p in pts if p[1]>=10) # points with <10 errors are dropped, so the bracket is between usable points
    for (r0,e0,n0),(r1,e1,n1) in zip(pts,pts[1:]):
        if e0>=10 and e1>=10 and e0/n0<=t<=e1/n1: a,b=e0/n0,e1/n1;return r0+(math.log(t/a)/math.log(b/a))*(r1-r0) if b>a else r0
    return None
