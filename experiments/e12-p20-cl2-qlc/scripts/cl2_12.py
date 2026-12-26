"""cl2_12.py STAGE ... : CL2 tables on common frames (bf12 multi) -> data/cl2.jsonl (one row per table; resumable).
 screen PC | select PC lut lut lut | final PC lut | qlc lut"""
from lib12 import *
OLD={8:E9B+'/CL2_pc8.lut',4:E9B+'/CL2_pc4.lut'};import glob
def multi(stage,luts,pc,r,frames,seed,ch='bsc',refchk=0,chunk=None):
    """frames are split into chunks with seeds seed, seed+10000, ... so that long points can be resumed; one row per table and chunk"""
    chunk=chunk or frames;k=0;out=[]
    while frames>0:
        n=min(chunk,frames);sd=seed+10000*k;k+=1;frames-=n;have=[o for o in load('cl2.jsonl') if (o['stage'],o['pc'],o['r'],o['seed'],o['ch'])==(stage,pc,r,sd,ch)]
        if {o['lut'] for o in have}>={os.path.basename(l) for l in luts}: out+=have;continue
        a=['--chan','bsc','--p',str(r)] if ch=='bsc' else ['--chan','file','--dmc',gen(ch,r)[0]]
        p=subprocess.run([W+'/bin/bf12','multi','--code',CODE['P20'],'--dec','lut','--luts',','.join(luts),'--pc',str(pc),'--lat','2','--iters','20','--frames',str(int(n)),'--seed',str(sd),'--threads','1','--refchk',str(refchk if k==1 else 0)]+a,capture_output=True,text=True,cwd=W)
        if p.returncode: raise RuntimeError(p.stderr)
        for l in p.stdout.splitlines(): o=json.loads(l);o.update(stage=stage,ch=ch,r=r);add('cl2.jsonl',o);out.append(o)
    return out
def pool(rows):
    """sum the chunks: {(lut,ch,r):totals}"""
    D={}
    for o in rows:
        d=D.setdefault((o['lut'],o['ch'],o['r']),dict(n=0,fe=0,und=0,u8=0,it=0.,gr=0.,b01=0,b10=0,d=0.,v=0.,hist=[0]*21,rm=0,rf=0,rc=0));n=o['frames'];d['n']+=n;d['fe']+=o['ferr'];d['und']+=o['undetected'];d['u8']+=o['u8_also_fails'];d['it']+=o['avgit']*n;d['gr']+=o['avggrp']*n
        d['hist']=[a+b for a,b in zip(d['hist'],o['hist'])];d['b01']+=o.get('only_new_fails',0);d['b10']+=o.get('only_ref_fails',0);d['d']+=o.get('dit',0)*n;d['v']+=(o.get('dit_se',0)*n)**2;d['rm']+=o.get('ref_mismatch',0);d['rf']+=o.get('ref_checked_failing',0);d['rc']+=o.get('ref_checked',0)
    return D
def score(D,l,old):
    g=lambda x,r:D[(x,'bsc',r)];it=[(g(l,r)['it']/g(l,r)['n'])/(g(old,r)['it']/g(old,r)['n']) for r in(.002,.004,.006)];e=g(l,.008)['fe']/g(old,.008)['fe'];lo=lambda x:[g(x,r)['fe'] for r in(.002,.004,.006)]
    b01=sum(g(l,r)['b01'] for r in(.002,.004,.006));b10=sum(g(l,r)['b10'] for r in(.002,.004,.006))
    from scipy.stats import binom
    pv=binom.sf(b01-1,b01+b10,.5) if b01+b10 else 1.
    return sum(it)/3+.1*e,it,e,lo(l),pv
def table(rows,old):
    D=pool(rows);T=[(score(D,l,old),l) for l in {k[0] for k in D}];T.sort()
    for (J,it,e,lo,pv),l in T: print(f'{l:22s} J {J:.4f} it ratio {it[0]:.4f} {it[1]:.4f} {it[2]:.4f} esc0.8 ratio {e:.3f} low fails {lo} p {pv:.3g}',flush=True)
    return [l for (J,it,e,lo,pv),l in T if l!=old and e<=1 and pv>=.05]
if __name__=='__main__':
    st=sys.argv[1];pc=int(sys.argv[2]) if st!='qlc' else 8;old=OLD[pc];on=os.path.basename(old)
    if st=='screen':
        L=[old]+sorted(glob.glob(f'{H}/luts/cand/p{pc}_*.lut'));rows=[]
        for r in(.002,.004,.006,.008): rows+=multi('screen',L,pc,r,20000,4101)
        t=table(rows,on);print('TOP',*[x for x in t if 'free' not in x][:3])
    if st=='select':
        L=[old]+[f'{H}/luts/cand/{x}' for x in sys.argv[3:]];rows=[]
        for r,n in((.002,1e5),(.004,2e5),(.006,2e5),(.008,3e4)): rows+=multi('select',L,pc,r,int(n),4201,chunk=100000)
        print('TOP',table(rows,on)[0])
    if st=='final':
        L=[old,sys.argv[3]];s=1 if pc==8 else .2
        for r,n in((.008,1e5),(.007,2e5),(.006,1e6),(.004,1e6),(.002,5e5)): multi('final',L,pc,r,int(n*s),4301,refchk=60 if r>=.006 else 20,chunk=100000)
    if st=='qlc':
        L=[old,sys.argv[2]]
        for ch in('qlc_b0_t10_r1','qlc_b3_t10_r1','qlc_b0_g_r1','qlc_b0_t6_r1'):
            for r,n in((.004,40000),(.006,40000),(.007,40000),(.008,20000),(.009,10000))+(((.001,40000),(.002,40000),(.003,40000),(.005,40000),(.0085,10000),(.0095,10000),(.01,10000),(.011,10000)) if ch=='qlc_b3_t10_r1' else ()): multi('qlc',L,8,r,n,4601,ch,refchk=20 if r==.008 else 0)
        for r in(.006,.007,.008):
            for a in('1','3','0.333333'): multi('asym',L,8,r,40000,4601,'asym_'+a,refchk=20 if r==.008 else 0)
        for p in('b0','b3'):
            for v in('stale','recal'):
                for S in(.1,.15,.2,.25,.3): multi('ret',L,8,S,20000,4601,f'qlc_{p}_ret_{v}_r1')
    print(st,'END')
