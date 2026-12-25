#!/usr/bin/env python3
"""Extra 3-read Student-t nu=10 points for benchmark v1: same model and functions as sim/channels.py. Skips files that already exist."""
import os, sys
sys.dont_write_bytecode = True
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sim'); sys.path.insert(0, S)
import channels as C
def one(cn, c, k, r, nu=10):
    sp = C.solve_page(c, k, r, nu); mu, sg = C.levels(c, sp); R = C.refs(mu, sg, nu); d = C.best_d(c, k, mu, sg, R, nu)
    P = C.page(c, k, mu, sg, R, nu, d); L = C.llr(P)
    return f'# {cn} page {c["pages"][k]} vth=t{nu} reads=3 sigma_p={sp:.5f} d={d:.2f}\n' + ''.join(f'{P[0,s]:.9e} {P[1,s]:.9e} {L[s]:.5f}\n' for s in range(P.shape[1]))
path = lambda cn, c, k, r: os.path.join(S, 'channels', f'{cn}_{c["pages"][k]}_t10_r3_{r:.4f}.dmc')
if __name__ == '__main__':
    todo = [('tlc', C.TLC, 0), ('tlc', C.TLC, 1), ('tlc', C.TLC, 2)] + [('qlc', C.QLC, k) for k, p in enumerate(C.QLC['pages']) if p in ('b0', 'b3')]
    assert one(*todo[0], .014) == open(path(*todo[0], .014)).read(), 'does not reproduce the shared file'
    for t in todo:
        for r in (.0135, .0145, .0155):
            if not os.path.exists(path(*t, r)): open(path(*t, r), 'w').write(one(*t, r))
    print('ok')
