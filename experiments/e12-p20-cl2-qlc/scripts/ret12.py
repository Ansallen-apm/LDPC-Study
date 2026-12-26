"""Retention mismatch, u8, 3 reads and hard read: stale / llrfix / recal against the shift S -> data/ret.jsonl. usage: ret12.py [codes]"""
from lib12 import *
F='ret.jsonl'
for code in(sys.argv[1].split(',') if len(sys.argv)>1 else ['P20','C4-orth']):
    for pg in('b0','b3'):
        for rd in('r3','r1'):
            for v in('stale','llrfix','recal') if rd=='r3' else('stale','recal'):
                ch=f'qlc_{pg}_ret_{v}_{rd}';above=0
                for S in(.1,.15,.2,.25,.3,.35,.4,.45,.5,.55,.6,.65,.7,.8,.9,1.0):
                    o=mc(F,code,ch,S,20000,4501,errs=2000)
                    if o['fer']>.5: break
                q=[(o['r'],o['ferr'],o['frames']) for o in load(F) if o['name']==code and o['ch']==ch];q.sort()
                a=max([x for x,e,n in q if e/n<.01],default=None);b=min([x for x,e,n in q if e/n>=.01],default=None)
                if a and b: # refine around FER 1e-2
                    for S in np.linspace(a,b,6)[1:-1]: mc(F,code,ch,float(S),20000,4501,errs=2000)
                q=[(o['r'],o['ferr'],o['frames']) for o in load(F) if o['name']==code and o['ch']==ch];c=cross(q,1e-2);g=gen(ch,round(c[0],6)) if c else None
                print(code,ch,'S@1e-2',c,'rber,mi there',g and g[1:3],flush=True)
print('RETEND')
