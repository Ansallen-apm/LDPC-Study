"""Extra t10 RBER grid points (same generator as sim/channels.py, imported read-only), written to ./dmc. 0.0150 doubles as a reproduction check."""
import sys;sys.path.insert(0,'../../sim');sys.dont_write_bytecode=True
import channels as C
def lines(f): return [l for l in open(f) if l[0]!='#']
for cn,c,k in(('tlc',C.TLC,0),('tlc',C.TLC,1),('qlc',C.QLC,0),('qlc',C.QLC,3)):
    for r in(.0145,.0150,.0155):
        sp=C.solve_page(c,k,r,10);mu,sg=C.levels(c,sp);R=C.refs(mu,sg,10);d=C.best_d(c,k,mu,sg,R,10);P=C.page(c,k,mu,sg,R,10,d);L=C.llr(P)
        n=f'{cn}_{c["pages"][k]}_t10_r3_{r:.4f}.dmc'
        open('dmc/'+n,'w').write(f'# {cn} page {c["pages"][k]} vth=t10 reads=3 sigma_p={sp:.5f} d={d:.2f} (E2 extra point)\n'+''.join(f'{P[0,s]:.9e} {P[1,s]:.9e} {L[s]:.5f}\n' for s in range(P.shape[1])))
        if r==.015: print(n,'matches shared file:',max(abs(float(x)-float(y)) for a,b in zip(lines('dmc/'+n),lines('../../sim/channels/'+n)) for x,y in zip(a.split(),b.split())))
