# lower-RBER 3-read Student-t nu=10 channels, same model/functions as sim/channels.py (imported read-only, not modified)
import sys,os
sys.dont_write_bytecode=True
here=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(here,'../../../sim'))
import channels as C
def one(cn,c,k,r,nu):
    sp=C.solve_page(c,k,r,nu);mu,sg=C.levels(c,sp);R=C.refs(mu,sg,nu);d=C.best_d(c,k,mu,sg,R,nu);P=C.page(c,k,mu,sg,R,nu,d);L=C.llr(P)
    return P,L,f'{cn} page {c["pages"][k]} vth=t{nu} reads=3 sigma_p={sp:.5f} d={d:.2f}'
def txt(P,L,m): return '# '+m+'\n'+''.join(f'{P[0,s]:.9e} {P[1,s]:.9e} {L[s]:.5f}\n' for s in range(P.shape[1]))
assert txt(*one('tlc',C.TLC,0,.008,10))==open(os.path.join(here,'../../../sim/channels/tlc_MSB_t10_r3_0.0080.dmc')).read(),'does not reproduce shared file'
for r in (.004,.005,.006,.007):
    for cn,c,k in(('tlc',C.TLC,0),('qlc',C.QLC,0)):
        open(os.path.join(here,'../channels',f'{cn}_{c["pages"][k]}_t10_r3_{r:.4f}.dmc'),'w').write(txt(*one(cn,c,k,r,10)))
print('ok, shared 0.0080 file reproduced exactly')
