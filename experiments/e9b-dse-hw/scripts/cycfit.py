#!/usr/bin/env python3
"""cycfit.py WORK : constants of the cycle formulas of system9.py from the bit-exact RTL runs (WORK/v/verify.jsonl) -> WORK/cycfit.json.
min-sum: cycles = (clean slots-1)*gap + K, K fitted per config at 0.4% and checked at the other points. CL2: cycles = groups + 2*(it-1) + WLAT*weight phases + K."""
import sys, json, math
W = sys.argv[1]; J = json.load(open(f'{W}/res9.json')); V = {}
for l in open(f'{W}/v/verify.jsonl'):
    if l.strip(): x = json.loads(l); V.setdefault(x['config'], []).append(x)
ms = {}; bf = []
for c, o in J.items():
    if c not in V: print('no RTL run', c); continue
    if o['kind'] == 'ms':
        g = o['geom']; gap = g['cyc_iter']/g['NS']; f = lambda x: x['avg_cycles']-(x['avg_clean_slots']/g['P']-1)*gap; r = [x for x in V[c] if x['rber'] == .004][0]; ms[c] = f(r)
        print(c, 'gap', gap, 'K', round(ms[c], 2), 'relative error at the other points', [f"{x['rber']}: {(ms[c]-f(x))/x['avg_cycles']:+.3%}" for x in V[c]])
    else:
        for x in V[c]:
            wl = 2 if c == 'b4o' else 3; n = x['frames']; wph = sum(math.ceil(int(i)/2)*k for i, k in x['iter_hist'].items())/n; k = x['avg_cycles']-x['avg_groups']-2*(x['avg_iter']-1)-wl*wph; bf.append((c, x['rber'], round(k, 2), f"{k/x['avg_cycles']:.2%}"))
print('CL2 K', bf); k4 = [k for c, r, k, _ in bf if c != 'b4o' and r <= .004]; t = {}
m = J['m3']['var']['nominal']; t['ms'] = {r: m[r]['iter']/m['0.004']['iter'] for r in m}; b = J['b4']['var']['nominal']; t['bf'] = {r: b[r]['iter']/b['0.004']['iter'] for r in b}
json.dump(dict(ms=ms, bf=sum(k4)/len(k4) if k4 else 3, trend=t, esc_low={'0.002': 1e-4, '0.004': 2e-5, '0.006': .01225}), open(f'{W}/cycfit.json', 'w'), indent=1); print(t)
