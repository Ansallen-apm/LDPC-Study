#!/usr/bin/env python3
"""addext.py WORK CONFIG TAG: append to pins.txt the nets that start in the top-level control or load register and reach at least two macros (load data
bus, enables, row/column selects), which E9b's wire model and the macro-to-macro list do not contain. Type "ext.<port>"; the first pin is the one nearest
to the centre of the net (stands for a register placed there). Clock and constant nets are left out. Does nothing if already done."""
import json, re, sys, os, collections, numpy as np
W, cfg, tag = sys.argv[1:4]; d = f'{W}/top/{cfg}/{tag}'
if ' ext.' in open(f'{d}/pins.txt').read(): sys.exit()
I = json.load(open(f'{d}/info.json'))['items']; m = json.load(open(f'{W}/top/{cfg}/top.json'))['modules']['top']['cells']; ix = {x['orig']: (i, x) for i, x in enumerate(I)}; pos = {}
for q in re.finditer(r'MACRO (\S+)\n(.*?)END \1\n', open(f'{d}/macros.lef').read(), re.S):
    for p in re.finditer(r' PIN (\S+)\n.*?RECT (\S+) (\S+) (\S+) (\S+)', q[2], re.S): pos[(q[1], p[1])] = ((float(p[2])+float(p[4]))/2, (float(p[3])+float(p[5]))/2)
net = collections.defaultdict(list); drv = set()
for n, c in m.items():
    if n not in ix: continue
    i, x = ix[n]
    for p, bs in c['connections'].items():
        if p == 'clk' or (p in 'ym' and len(bs) > 100): continue
        for j, b in enumerate(bs):
            if not isinstance(b, int): continue
            if c['port_directions'][p] == 'output': drv.add(b); continue
            a, e = pos[(x['master'], f'{p}[{j}]' if len(bs) > 1 else p)]; o = x['o']; net[b].append((i, p, j, x['x']+(x['w']-a if o in ('MY', 'R180') else a), x['y']+(x['h']-e if o in ('MX', 'R180') else e)))
k = 0
with open(f'{d}/pins.txt', 'a') as f:
    for b, l in net.items():
        if b in drv or len({q[0] for q in l}) < 2: continue
        P = np.array([q[3:] for q in l]); c = (P.max(0)+P.min(0))/2; r = int(np.argmin(np.abs(P-c).sum(1))); l = [l[r]]+l[:r]+l[r+1:]; f.write(f'n{b} ext.{l[0][1]} '+' '.join('%d %s %d %.2f %.2f' % q for q in l)+'\n'); k += 1
print(cfg, tag, k, 'control/load nets added')
