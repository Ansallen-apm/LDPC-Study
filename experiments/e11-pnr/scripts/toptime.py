#!/usr/bin/env python3
"""toptime.py WORK CONFIG TAG [--open] [--k .36] [--skew 20]: setup slack at 1 GHz of every macro-to-macro connection of a routed floorplan, bit by bit:
arrival at the output pin (routed unit, SPEF) + 20 ps output buffer penalty for the global net + k * routed driver-sink distance + setup requirement of the input
bit + clock skew. k (ps/um) from repeater.py: .286 M8/M9, .434 M6/M7, .36 mixed. Latch units (bf_flane, ms_cnu.l) as in the unit STA. Prints the worst
slack per connection type and writes WORK/top/CONFIG/TAG/time*.json."""
import argparse, json, os, sys, collections
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--open', action='store_true'); a.add_argument('--k', type=float, default=.36); a.add_argument('--skew', type=float, default=20); a.add_argument('--drv', type=float, default=20); a.add_argument('--q', action='store_true'); a = a.parse_args()
W = os.path.abspath(a.work); d = f'{W}/top/{a.cfg}/{a.tag}'; I = json.load(open(f'{d}/info.json')); s = '_open' if a.open else ''; it = I['items']; B = {}
def bnd(i):
    u = it[i]['unit']
    if u not in B:
        p = f'{W}/impl/{u}' if '/' in u else f'{W}/impl/{a.cfg}/{u}'
        for q in (p, p.replace('/p4/ms_cnu0', '/p4f4/ms_cnu0'), p.replace('/p4f4r/', '/p4f4/'), p.replace('/p4r/ms_cnu0', '/p4f4/ms_cnu0').replace('/p4r/', '/p4/')):
            if os.path.exists(q+'/bnd.json'): B[u] = json.load(open(q+'/bnd.json')); break
        else: sys.exit('no bnd.json for '+u)
        for k in ('out', 'inp'):  # worst value per port, for bits that only exist in connection variants
            m = {}
            for n, v in B[u][k].items(): m[n.split('[')[0]] = max(m.get(n.split('[')[0], -1e9), v[0])
            B[u][k+'max'] = m
        B[u]['latemax'] = {b: max(v.values()) for b, v in B[u]['late'].items() if v}
    return B[u]
def val(i, k, port, bit): b = bnd(i); v = b[k].get(f'{port}[{bit}]') or b[k].get(port); return v[0] if v else b[k+'max'].get(port, -1e9)
L = [l.split() for l in open(f'{d}/pins.txt')]; D = [list(map(float, l.split())) for l in open(f'{d}/len{s}.txt')]; nets = []; flin = collections.defaultdict(lambda: -1e9)
for l, v in zip(L, D):
    if l[1].startswith('ext.'): continue
    P = [(int(l[k]), l[k+1], int(l[k+2])) for k in range(2, len(l), 5)]; nets.append((l[1], P, v[1:]))
W_ = collections.defaultdict(list); wire = lambda x: a.k*x+a.drv
for t, P, v in nets:  # first pass: arrival at flane.d (transparent latch behind it)
    if t == 'bf_slice.flip':
        o = val(P[0][0], 'out', *P[0][1:])
        for p, x in zip(P[1:], v):
            if it[p[0]]['type'] == 'bf_flane' and p[1] == 'd': flin[p[0]] = max(flin[p[0]], o+wire(x))
for t, P, v in nets:
    i, port, bit = P[0]; o = val(i, 'out', port, bit)
    if it[i]['type'] == 'bf_flane': o = max(o, flin[i]+bnd(i)['latemax']['d'])
    for p, x in zip(P[1:], v):
        ty = it[p[0]]['type']
        if ty == 'bf_flane': continue
        r = val(p[0], 'inp', p[1], p[2]); W_[f'{t}->{ty}.{p[1]}'].append((1000-a.skew-o-wire(x)-r, x, o, r))
out = {}
for k, v in sorted(W_.items(), key=lambda q: min(q[1])[0]): w = min(v); out[k] = dict(slack=round(w[0], 1), dist=w[1], arr=round(w[2], 1), setup=round(w[3], 1), neg=sum(x[0] < 0 for x in v), n=len(v), maxdist=max(x[1] for x in v))
wns = min(x['slack'] for x in out.values()); res = dict(cfg=a.cfg, tag=a.tag, open=a.open, k=a.k, skew=a.skew, wns=wns, fmax=round(1e6/(1000-wns)), paths=out); json.dump(res, open(f'{d}/time{s}_k{a.k:g}.json', 'w'))
print(a.cfg, a.tag, 'open' if a.open else 'strict', 'k', a.k, 'WNS', wns, 'fmax', res['fmax'])
if not a.q: [print('  ', k, v) for k, v in out.items()]
