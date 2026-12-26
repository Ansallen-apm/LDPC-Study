#!/usr/bin/env python3
"""sys11.py WORK OUT CASES.json : the E9b system model (experiments/e9b-dse-hw/scripts/system9.py, unchanged, imported) with replaced engine inputs.
CASES: {case: {"ms": cfg, "ms_in": {iter, load, area_um2, fmax}, "bf_in": {...}}}. Every RBER keeps E9b's ratio to its 0.4 % energy (only 0.4 % was
re-simulated on routed units). Writes OUT/system11.csv and OUT/ab11.csv."""
import sys, json, csv, os, copy
W, OUT, CJ = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, f'{HERE}/../../e9b-dse-hw/scripts'); sys.argv = ['system9.py', W, OUT]
import system9 as S
base = copy.deepcopy(S.J); cases = json.load(open(CJ)); rows = []; ab = []
def put(c, x):
    o = S.J[c] = copy.deepcopy(base[c]); v = o['var']['nominal']; r4 = v['0.004']; ki, kl = x['iter']/r4['iter'], x['load']/r4['load']
    for r in list(v):
        if 'iter' in v[r]: v[r]['iter'] *= ki
        if 'load' in v[r]: v[r]['load'] *= kl
    o['area_um2'] = x['area_um2']; o['time']['x1']['fmax_mhz'] = x['fmax']
for name, c in cases.items():
    for k in ('p4f4', 'p4', 'bp8'): S.J[k] = copy.deepcopy(base[k])
    if c.get('ms_in'): put(c['ms'], c['ms_in'])
    if c.get('bf_in'): put('bp8', c['bf_in'])
    m = S.ms_eng(c['ms'], 'x1'); b = S.bf_eng('bp8', 'x1'); KL, KD = c.get('bf_extra_cycles_per_iter', 0), c.get('ms_extra_cycles', 0)
    if KD: m0 = m['dec']; m['dec'] = lambda q: m0(q)+KD; m['max'] += KD
    if KL: d0 = b['dec']; b['dec'] = lambda q: d0(q)+KL*q['cl2_iter']; b['max'] += 20*KL
    for r in S.RB:
        y = S.B(m, r); rows.append(dict(case=name, arch='B', ms=c['ms'], N=0, rber=r, **y))
        for N in c.get('N', (1, 6)): x = S.A(m, b, N, r); rows.append(dict(case=name, arch='A', ms=c['ms'], N=N, rber=r, **x)); ab.append(dict(case=name, ms=c['ms'], N=N, rber=r, A_pj=x['pj'], B_pj=y['pj'], ratio=x['pj']/y['pj'])) if N == c.get('N', (1, 6))[0] else None
H = ['case', 'arch', 'ms', 'N', 'rber', 'gbs', 'area', 'gbs_mm2', 'pj', 'lat', 'p999', 'worst', 'util', 'esc']
for x in rows: x['gbs_mm2'] = x['gbs']/(x['area']/1e6)
fm = lambda x: {k: f'{v:.5g}' if isinstance(v, float) else v for k, v in x.items() if k in H or k in ('A_pj', 'B_pj', 'ratio')}
with open(f'{OUT}/system11.csv', 'w', newline='') as f: w = csv.DictWriter(f, H, restval=''); w.writeheader(); w.writerows(map(fm, rows))
with open(f'{OUT}/ab11.csv', 'w', newline='') as f: w = csv.DictWriter(f, ['case', 'ms', 'N', 'rber', 'A_pj', 'B_pj', 'ratio']); w.writeheader(); w.writerows(map(fm, ab))
for n in cases:
    for x in rows:
        if x['case'] == n: print(n, x['arch'], x['ms'], x['N'], x['rber'], f"{x['gbs']:.1f} GB/s {x['area']/1e6:.3f} mm2 {x['pj']:.3f} pJ/bit")
