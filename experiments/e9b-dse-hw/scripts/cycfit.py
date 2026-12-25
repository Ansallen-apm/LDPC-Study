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
            wl = 2 if c == 'b4o' else 3; n = x['frames']; wph = sum(math.ceil(int(i)/2)*k for i, k in x['iter_hist'].items())/n; k = x['avg_cycles']-x['avg_groups']-2*(x['avg_iter']-1)-wl*wph; bf.append((c, x['avg_iter'], k, x['avg_cycles']))
kb = {}; t = {}
for c in {x[0] for x in bf}: # K = k0 + k1*iterations, least squares (k1 covers a waiting cycle per iteration of the 2-column version)
    q = [x for x in bf if x[0] == c]; n = len(q); mx = sum(x[1] for x in q)/n; my = sum(x[2] for x in q)/n; k1 = sum((x[1]-mx)*(x[2]-my) for x in q)/sum((x[1]-mx)**2 for x in q); kb[c] = [my-k1*mx, k1]
    print(c, 'K = %.2f + %.3f*iterations' % tuple(kb[c]), 'relative error', [f'{x[1]:.1f} it: {(kb[c][0]+k1*x[1]-x[2])/x[3]:+.2%}' for x in q])
m = J['m3']['var']['nominal']; t['ms'] = {r: m[r]['iter']/m['0.004']['iter'] for r in m}; b = J['b4']['var']['nominal']; t['bf'] = {r: b[r]['iter']/b['0.004']['iter'] for r in b}
t['bf']['0.008'] = 2*t['bf']['0.006']-1 # not measured: linear extrapolation
json.dump(dict(ms=ms, bf=kb, trend=t, esc_low={'0.002': 1e-4, '0.004': 2e-5, '0.006': .01225}), open(f'{W}/cycfit.json', 'w'), indent=1); print(t)
