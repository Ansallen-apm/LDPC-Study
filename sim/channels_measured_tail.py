"""Adds *_t10_* channels: Student-t nu=10, which matches pooled tails (3-5 sigma) of the public QCFlash QLC data
(Micron 96L QLC, 3 wordlines, low-wear; CC BY 4.0, https://zenodo.org/records/21517028).
Only the tail SHAPE is measured; widening it to RBER ~1e-2 is an assumption."""
import numpy as np
from scipy import stats
from channels import *
f=lambda t,nu:stats.t.sf(t*stats.t.ppf(.8413,nu),nu)
print('tail 3/4/5 sigma measured 5.1e-3 7.8e-4 2.2e-4');[print('nu',n,*['%.1e'%f(t,n) for t in(3,4,5)]) for n in(6,8,10,12)]
idx=[]
for cn,c,pg in(('tlc',TLC,(0,1,2)),('qlc',QLC,(0,3))):
    for k in pg:
        for rd,grid in((1,[2,3,4,4.5,5,5.5,6,6.5,7,7.5,8]),(3,[8,10,11,12,13,14,15,16,17,18])):
            for r in grid:
                sp=solve_page(c,k,r*1e-3,10);mu,sg=levels(c,sp);R=refs(mu,sg,10);d=best_d(c,k,mu,sg,R,10) if rd==3 else 0;P=page(c,k,mu,sg,R,10,d)
                write(f'{cn}_{c["pages"][k]}_t10_r{rd}_{r*1e-3:.4f}',P,llr(P),f'{cn} page {c["pages"][k]} vth=t10 reads={rd} sigma_p={sp:.5f} d={d:.2f}',idx)
                if rd==3 and r in(12,14,16) : print(idx[-1],'P(strong err)=%.2e'%((P[0,3]+P[1,0])/2))
open('channels/index_t10.csv','w').write('name,rber,mi,p01,p10,meta\n'+'\n'.join(idx)+'\n')
