#!/usr/bin/env python3
"""analyze8.py WORK OUT : init and decode energy, area and breakdown of every E8 configuration, checked against PREREG.md. Writes e8_energy.csv
and breakdown.csv. Same scaling as E6 (collect.py)."""
import sys, re, json, csv, os
from collect import collect, frames, CFG
W, OUT = sys.argv[1:3]; RB = ['0.002', '0.004', '0.006']; CF = [c for c in ('bf0', 'bf_g', 'bf_n', 'bf_r', 'bf_d') if os.path.isdir(f'{W}/impl/asap7/{c}')]
dyn = lambda e: sum(v for k, v in e.items() if k != 'leak_mW')
res = {}; rows = []
def get(c, tag='', **k):
    R, T, A, area = collect(W, 'asap7', c, tag=tag, **k); o = {}
    for (r, ph), e in R.items(): F = frames(W, c, r); n = F['frames']; o[(r, ph)] = dict(nj=(dyn(e)+e['leak_mW']*T[(r, ph)])/n/1e3, parts={k: v/n/1e3 for k, v in e.items() if k != 'leak_mW'}, it=F['avg_iter'], cyc=T[(r, ph)]/n)
    return o, A
E6 = {'0.002': 12.796, '0.004': 12.888, '0.006': 12.819}
for c in CF:
    try: res[c] = get(c)
    except Exception as e: print(c, 'incomplete:', type(e).__name__, e)
b, Ab = res['bf0']; a0 = sum(Ab.values())
for c, (o, A) in res.items():
    ar = sum(A.values()); print(f'\n{c}: area {ar:.0f} um2 ({ar/a0-1:+.1%})', {k: round(v) for k, v in A.items()})
    for r in RB:
        i, d = o[(r, 2)], o[(r, 1)]; print(f"  {r} init {i['nj']:.2f} nJ (x{i['nj']/b[(r, 2)]['nj']:.3f}, E6 {E6[r]:.2f}) {i['cyc']:.0f} cyc | decode {d['nj']:.2f} nJ (x{d['nj']/b[(r, 1)]['nj']:.3f}) {d['nj']/d['it']*1e3:.0f} pJ/iter {d['cyc']:.1f} cyc")
        rows.append((c, r, f"{i['nj']:.4f}", f"{d['nj']/d['it']:.4f}", f"{d['it']:.3f}", f"{i['cyc']:.1f}", f"{d['cyc']:.2f}", f'{ar:.0f}'))
with open(f'{OUT}/e8_energy.csv', 'w', newline='') as f: w = csv.writer(f); w.writerow('config,rber,init_nj,decode_nj_per_iter,avg_iter,init_cycles,decode_cycles,area_um2'.split(',')); w.writerows(rows)
# ---- breakdown by function; glitch = nominal minus settled-toggle run (tag _set), kept in its own line where that run exists
def cat(k):
    if k == 'tree': return 'clock root and tree'
    g, x = k.split('.', 1)
    if k.startswith('glob.'): return {'flane': 'wire: write lanes to syndrome', 'synd': 'wire: syndrome to read lanes', 'slice': 'wire: flip/load data to shifters', 'lane': 'wire: read lanes', }.get(k.split('.')[1].rstrip('0123456789').replace('zlane', 'lane'), 'wire: read lanes')
    if x == 'clkroot': return 'clock root and tree'
    return {'slice': 'state, y store, load data', 'flane': 'write shifters', 'synd': 'syndrome registers and XOR', 'lane': 'read shifters', 'zlane': 'read shifters', 'weight': 'weight inputs/logic'}[g.rstrip('0123456789')]
with open(f'{OUT}/breakdown.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow('config,rber,phase,part,nj_per_frame,of_which_glitch'.split(','))
    for c, (o, A) in res.items():
        try: s = get(c, '_set')[0]
        except Exception: s = {}
        for (r, ph), e in sorted(o.items()):
            P = {}; Q = {}
            for k, v in e['parts'].items(): P[cat(k)] = P.get(cat(k), 0)+v
            for k, v in s.get((r, ph), dict(parts={}))['parts'].items(): Q[cat(k)] = Q.get(cat(k), 0)+v
            for k, v in sorted(P.items(), key=lambda q: -q[1]): w.writerow([c, r, {1: 'decode', 2: 'init'}[ph], k, f'{v:.3f}', f'{max(0, v-Q[k]):.3f}' if Q else ''])
            if Q: print(c, r, 'phase', ph, 'total', round(sum(P.values()), 2), 'glitch', round(sum(P.values())-sum(Q.values()), 2), {k: (round(v, 2), round(v-Q[k], 2)) for k, v in sorted(P.items(), key=lambda q: -q[1])})
