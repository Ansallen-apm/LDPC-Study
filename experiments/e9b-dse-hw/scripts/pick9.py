#!/usr/bin/env python3
"""pick9.py OUT [system.csv] : preregistered choices from system.csv for every wire factor, Pareto tables and the maximum sharing ratio. Writes system_pick.csv."""
import csv, sys, collections
O = sys.argv[1]; F = sys.argv[2] if len(sys.argv) > 2 else 'system.csv'; T = list(csv.DictReader(open(f'{O}/{F}'))); D = collections.defaultdict(dict)
for x in T: D[(x['wire'], x['arch'], x['ms'], x['cl2'], int(x['N']))][x['rber']] = x
f = lambda x, k: float(x[k]) if x[k] else 0.; R3 = ('0.002', '0.004', '0.006')
def ok(q): # sharing rule: utilisation <=70 % and 99.9 percentile of the wait <= one longest min-sum decode, at 0.2-0.6 %
    return all(q[r]['arch'] == 'B' or (f(q[r], 'util') <= .7 and f(q[r], 'wait999') <= f(q[r], 'msmax')) for r in R3)
nm = lambda k: f"{k[1]}: {k[2]}"+(f" + {k[4]}x{k[3]}" if k[1] == 'A' else '')
def line(k): q = D[k]; print(f"{nm(k):20s}", 'mm2', round(f(q['0.004'], 'area')/1e6, 3), '| GB/s', [round(f(q[r], 'gbs'), 1) for r in q], '| GB/s/mm2', [round(f(q[r], 'gbs_mm2'), 1) for r in q], '| pJ/bit', [round(f(q[r], 'pj'), 2) for r in q], '| avg ns', [round(f(q[r], 'lat')) for r in q], '| p99.9', [round(f(q[r], 'p999')) for r in q], '| worst', round(max(f(q[r], 'worst') for r in q)), '| util/wait 0.6%', q['0.006']['util'], q['0.006']['wait999'])
pick = set()
for w in ('x1', 'x0', 'x0.5', 'x2'):
    K = [k for k in D if k[0] == w]; G = [k for k in K if ok(D[k])]; pj = lambda k: sum(f(D[k][r], 'pj') for r in R3)/3; print(f'==== wire {w}')
    P = sorted((k for k in G if f(D[k]['0.004'], 'gbs') >= 8), key=lambda k: (round(pj(k), 3), f(D[k]['0.004'], 'area')))[:3]; H = sorted(G, key=lambda k: -f(D[k]['0.004'], 'gbs_mm2'))[:3]; 
    print('power (lowest mean pJ/bit, >=8 GB/s at 0.4%):'); [line(k) for k in P]; print('throughput (highest GB/s/mm2 at 0.4%):'); [line(k) for k in H]; pick |= {P[0], H[0]} if P and H else set()
    for a in 'AB':
        g = [k for k in G if k[1] == a and f(D[k]['0.004'], 'gbs') >= 8]
        if g: b = min(g, key=pj); t = max((k for k in G if k[1] == a), key=lambda k: f(D[k]['0.004'], 'gbs_mm2')); print(f'  best {a} for power:', nm(b), 'mean pJ/bit', round(pj(b), 3)); line(b); print(f'  best {a} for throughput:', nm(t)); line(t); pick |= {b, t}
    if w == 'x1':
        for r in ('0.004', '0.006'):
            print(f'Pareto at {r} (pJ/bit down, GB/s/mm2 up):'); best = 0
            for k in sorted(G, key=lambda k: (f(D[k][r], 'pj'), -f(D[k][r], 'gbs_mm2'))):
                if f(D[k][r], 'gbs_mm2') > best: best = f(D[k][r], 'gbs_mm2'); print('  ', nm(k), 'pJ/bit', D[k][r]['pj'], 'GB/s/mm2', D[k][r]['gbs_mm2'], 'GB/s', D[k][r]['gbs'], 'mm2', D[k][r]['area'])
        print('all B:'); [line(k) for k in sorted(K) if k[1] == 'B']; print('largest N that keeps the sharing rule:')
        for m, c in sorted({(k[2], k[3]) for k in K if k[1] == 'A'}):
            n = {r: max([k[4] for k in K if k[1:4] == ('A', m, c) and f(D[k][r], 'util') <= .7 and f(D[k][r], 'wait999') <= f(D[k][r], 'msmax')] or [0]) for r in R3+(('0.008',) if m[0] == 'p' else ())}; print('  ', m, c, n)
for k in D: # fixed reference points for the report
    if k[2:] in (('p4f4', 'bp8', 4), ('p4f4', 'bp4', 1), ('p4f4', 'bp4', 2), ('p4f2', 'bp8', 8), ('p4', 'bp8', 8), ('p4', 'bp8', 16), ('p4f2', '', 0), ('p4f4', '', 0), ('o4f4', '', 0), ('m0', '', 0), ('m3', '', 0), ('c4f4', 'b4', 1), ('c4f4', 'b8', 4)):
        pick.add(k)
        if k[0] == 'x1': print('reference'); line(k)
pick = [k for k in D if any(k[1:] == p[1:] for p in pick)]
with open(f'{O}/system_pick.csv', 'w', newline='') as g:
    W = csv.DictWriter(g, T[0].keys()); W.writeheader()
    for k in pick: [W.writerow(x) for x in D[k].values()]
