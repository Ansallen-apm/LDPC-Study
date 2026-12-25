#!/usr/bin/env python3
"""results9.py WORK OUT : energy, area, cycles and timing of every configuration that has results in WORK/impl/asap7. Writes OUT/results.csv
(one line per config, RBER and assumption) and WORK/res9.json (used by system9.py). Energies: nJ per 16-layer (mb-layer) iteration for min-sum,
per iteration for CL2; load = nJ per frame outside decoding (CL2: includes the initial syndrome)."""
import sys, os, json, csv
from units import *; from collect import collect, frames
W, OUT = sys.argv[1:3]; RB = ['0.002', '0.004', '0.006', '0.008']
VAR = {'nominal': {}, 'wire0': dict(wl=0.), 'wire0.5': dict(wl=.25), 'wire2': dict(wl=1.), 'tree5': dict(tree=5.), 'settled': dict(tag='_set'), 'libdelay': dict(tag='_nosdf'), 'cellwire2': dict(tag='_w2'), 'settled_wire0.5': dict(tag='_set', wl=.25), 'libdelay_wire2_tree5': dict(tag='_nosdf', wl=1., tree=5.)}
T = {}
if os.path.exists(f'{W}/time9.jsonl'):
    for l in open(f'{W}/time9.jsonl'): x = json.loads(l); T[x['config']] = x
rows = []; J = {}
for c in CFG:
    d = f'{W}/impl/asap7/{c}'
    if not os.path.isdir(d): continue
    C = CFG[c]; o = dict(kind=C['kind'], code=C['code'], var={}); U, j = units(C, W)
    for v, kw in VAR.items():
        try: R, cy, A, area = collect(W, 'asap7', c, **kw)
        except Exception as e:
            if v == 'nominal': print(c, 'incomplete:', type(e).__name__, e)
            continue
        o['area'] = {k: round(x) for k, x in A.items()}; o['area_um2'] = round(sum(A.values())); o['geom'] = {k: j[k] for k in ('Z', 'nb', 'mb', 'NS', 'P', 'F', 'C', 'D', 'cyc_iter', 'pc', 'G', 'E') if k in j}
        for (r, ph), e in R.items():
            if r not in RB: continue
            F = frames(W, c, r); it = (F['avg_slots']/j['mb'] if C['kind'] == 'ms' else F['avg_iter'])*F['frames'] if ph == 1 else F['frames']; p = {k: x/it/1e3 for k, x in e.items() if k != 'leak_mW'}; p['leak'] = e['leak_mW']*cy[(r, ph)]/it/1e3
            q = o['var'].setdefault(v, {}).setdefault(r, {}); q['load' if ph == 2 else 'iter'] = sum(p.values())
            if ph == 1: q['cmem'] = p.get('cmem.cell', 0)+p.get('cmem.inp', 0)+p.get('cmem.clkroot', 0); q['cyc'] = cy[(r, 1)]/it; q['parts'] = p
    if 'nominal' not in o['var']: continue
    o['time'] = T.get(c); J[c] = o
    for v in o['var']:
        for r, q in o['var'][v].items(): rows.append([c, C['kind'], C['code'], r, v, f"{q.get('iter', 0):.4f}", f"{q.get('load', 0):.4f}", f"{q.get('cyc', 0):.2f}", o['area_um2'], (T.get(c) or {}).get('x0', {}).get('fmax_mhz', ''), (T.get(c) or {}).get('x1', {}).get('fmax_mhz', '')])
    n = o['var']['nominal']; print(c, 'area', o['area_um2'], o['area'], '| nJ/iter', {r: round(n[r].get('iter', 0), 2) for r in n}, 'load', {r: round(n[r].get('load', 0), 2) for r in n}, '| cyc/iter', {r: round(n[r].get('cyc', 0), 1) for r in n}, '| settled', {r: round(q['iter'], 2) for r, q in o['var'].get('settled', {}).items()}, '| fmax x0,x1', [(o['time'] or {}).get(k, {}).get('fmax_mhz') for k in ('x0', 'x1')])
    g = {}
    for k, x in n.get('0.004', {}).get('parts', {}).items(): h = 'wire' if k.startswith('glob') else k.split('.')[0].rstrip('0123456789'); g[h] = g.get(h, 0)+x
    print('    0.4% parts', {k: round(x, 2) for k, x in sorted(g.items(), key=lambda q: -q[1])}, {k[5:]: round(x, 2) for k, x in n.get('0.004', {}).get('parts', {}).items() if k.startswith('glob')})
with open(f'{OUT}/results.csv', 'w', newline='') as f: w = csv.writer(f); w.writerow('config,kind,code,rber,assumption,nj_per_iter,nj_load_per_frame,cycles_per_iter,area_um2,fmax_mhz_nowire,fmax_mhz_wire'.split(',')); w.writerows(rows)
json.dump(J, open(f'{W}/res9.json', 'w'))
