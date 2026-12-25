#!/usr/bin/env python3
"""fair_ab.py WORK OUT CL2CONFIG MSCONFIG... : rho and A/B energy per frame [modelled] with the definitions and iteration numbers of E6-E8 (E1 mean CL2
iterations, ideal per-layer stop of B, E7 fallback iterations), nominal, one assumption at a time, and E6's corner with everything against A."""
import sys, json, csv
W, OUT, bc = sys.argv[1:4]; J = json.load(open(f'{W}/res9.json')); RB = ['0.002', '0.004', '0.006']; IT = [3.1, 4.6, 10.0]; ESC = [1e-4, 2e-5, 98/8000]; FB = [0, 0, .06525]; LAY = [24.7, 37.7, 57.9]
b = J[bc]['var']; rows = []; r4 = '0.004'
def g(v, var, r, k): # a variant measured only at 0.4% is applied as a ratio to nominal
    if var in v and r in v[var] and k in v[var][r]: return v[var][r][k]
    if r not in v['nominal']: return v['nominal'][r4][k]*v.get(var, v['nominal'])[r4][k]/v['nominal'][r4][k]*(TR[r] if k == 'iter' else 1)
    return v['nominal'][r][k]*v[var][r4][k]/v['nominal'][r4][k]
for mc in sys.argv[4:]:
    m = J[mc]['var']; ref = J.get('m4', J[mc])['var']['nominal']; TR = {r: ref[r]['iter']/ref[r4]['iter'] for r in RB if r in ref}
    fc = lambda k: g(b, 'libdelay_wire2_tree5', r4, k)*g(b, 'cellwire2', r4, k)/g(b, 'nominal', r4, k)**2
    fm = lambda k: (m['settled_wire0.5'][r4][k]-(m['settled_wire0.5'][r4].get('cmem', 0) if k == 'iter' else 0))/m['nominal'][r4][k]
    SET = {'nominal': (1, 1, 1, 1)}
    for n, bv, mv in (('min-sum without glitches', 'nominal', 'settled'), ('both without glitches', 'settled', 'settled'), ('wires 0', 'wire0', 'wire0'), ('wires x0.5', 'wire0.5', 'wire0.5'), ('wires x2', 'wire2', 'wire2'), ('clock tree x5', 'tree5', 'tree5')):
        SET[n] = tuple(g(v, x, r4, k)/v['nominal'][r4][k] for v, x in ((b, bv), (m, mv)) for k in ('iter', 'load'))
    SET['corner: all against A'] = (fc('iter'), fc('load'), fm('iter'), fm('load'))
    for n, (ci, cl, mi, ml) in SET.items():
        for i, r in enumerate(RB):
            eb, ini, em, ld = g(b, 'nominal', r, 'iter')*ci, g(b, 'nominal', r, 'load')*cl, g(m, 'nominal', r, 'iter')*mi, g(m, 'nominal', r, 'load')*ml
            A = IT[i]*eb+ini+FB[i]*em+ESC[i]*ld; B = LAY[i]/16*em+ld; rows.append([bc, mc, n, r, f'{eb:.3f}', f'{ini:.3f}', f'{em:.2f}', f'{ld:.2f}', f'{A:.2f}', f'{B:.2f}', f'{A/B:.4f}', f'{eb/em:.4f}'])
        print(mc, f'{n:28s}', ' | '.join(f"{x[3]} A {x[8]} B {x[9]} A/B {x[10]} rho {x[11]}" for x in rows[-3:]))
with open(f'{OUT}/fair_ab.csv', 'w', newline='') as f: w = csv.writer(f); w.writerow('cl2,ms,assumption,rber,cl2_nj_iter,cl2_init_nj,ms_nj_iter,ms_load_nj,A_nj,B_nj,A_over_B,rho'.split(',')); w.writerows(rows)
