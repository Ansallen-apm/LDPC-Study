"""Student-t nu=10 3-read channels at any page RBER (same model as sim/channels_measured_tail.py), without its fixed grid.
usage: mkch.py outdir tlc_MSB:0.0150 qlc_b0:0.016 ..."""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../../sim'))
from channels import *
def gen(out,page_,r):
    cn,pn=page_.split('_');c=dict(tlc=TLC,qlc=QLC)[cn];k=c['pages'].index(pn);f=f'{out}/{page_}_t10_r3_{r:.5f}.dmc'
    if not os.path.exists(f):
        sp=solve_page(c,k,r,10);mu,sg=levels(c,sp);R=refs(mu,sg,10);d=best_d(c,k,mu,sg,R,10);P=page(c,k,mu,sg,R,10,d);L=llr(P)
        with open(f,'w') as h:
            h.write(f'# {page_} vth=t10 reads=3 sigma_p={sp:.5f} d={d:.2f}\n');[h.write(f'{P[0,s]:.9e} {P[1,s]:.9e} {L[s]:.5f}\n') for s in range(4)]
    return f
if __name__=='__main__':
    for a in sys.argv[2:]: p,r=a.split(':');print(gen(sys.argv[1],p,float(r)))
