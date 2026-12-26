#!/usr/bin/env python3
"""clone.py WORK CONFIG TAG [--span 420] [--min 4] [--max 12]: register duplication for control nets with many macro sinks (E14). A net that starts at a control flop
(directly or through inverters and buffers) and whose macro sinks span more than --span um (half perimeter) is split into k spatial clusters; every cluster
gets its own copy of the flop and its inverter, with the same data input. No change of function. Rewrites WORK/top/CONFIG/TAG/net.v (original: net0.v)."""
import argparse, json, re, os, collections, numpy as np
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--span', type=float, default=420); a.add_argument('--min', type=int, default=4); a.add_argument('--max', type=int, default=12); a.add_argument('--skip', default='ms_colsel', help='macro types whose nets are left alone (load data and enables have slack)'); a = a.parse_args()
d = f'{a.work}/top/{a.cfg}/{a.tag}'; src = f'{d}/net0.v'
if not os.path.exists(src): os.rename(f'{d}/net.v', src)
V = open(src).read(); I = json.load(open(f'{d}/info.json'))['items']; pos = {}
for q in re.finditer(r'MACRO (\S+)\n(.*?)END \1\n', open(f'{d}/macros.lef').read(), re.S):
    for p in re.finditer(r' PIN (\S+)\n.*?RECT (\S+) (\S+) (\S+) (\S+)', q[2], re.S): pos[(q[1], p[1])] = ((float(p[2])+float(p[4]))/2, (float(p[3])+float(p[5]))/2)
def xy(i, p): x = I[i]; q = pos[(x['master'], p)]; return x['x']+(x['w']-q[0] if x['o'] in ('MY', 'R180') else q[0]), x['y']+(x['h']-q[1] if x['o'] in ('MX', 'R180') else q[1])
cells = {}; sink = collections.defaultdict(list); drv = {}
for m in re.finditer(r'(?m)^(\w+_ASAP7_75t_R) (c\d+) \((.*)\);$', V):
    pins = dict(re.findall(r'\.(\w+)\((\w+)\)', m[3])); cells[m[2]] = (m[1], pins)
    for p, n in pins.items():
        if p in ('Y', 'QN', 'Q', 'H', 'L', 'CON', 'SN'): drv[n] = (m[2], p)
        else: sink[n].append((m[2], p))
ml = {}; lines = V.split('\n'); mline = {}
for k, l in enumerate(lines):
    m = re.match(r'(\S+) m(\d+) \(', l)
    if not m: continue
    i = int(m[2]); mline[i] = k; P = ml[i] = {}
    for p, b, s in re.findall(r'\.(\w+)\((?:\{([^}]*)\}|(\w+))\)', l): P[p] = list(reversed(b.split(', '))) if b else s
    for p, n in P.items():
        if p == 'clk': continue
        for j, x in enumerate(n if isinstance(n, list) else [n]): sink[x].append((i, p, j if isinstance(n, list) else None))
new = []; nn = 0; stat = collections.Counter(); names = {}; ports = set(re.findall(r'(?m)^assign \S+ = (\w+);', V))
for n, l in list(sink.items()):
    M = [q for q in l if len(q) == 3]
    if len(M) < a.min or n not in drv or n in ports or I[M[0][0]]['type'] in a.skip.split(','): continue
    c, p = drv[n]; inv = 0
    while c is not None and re.match('INVx|BUFx', cells[c][0]): inv ^= cells[c][0].startswith('INVx'); q = drv.get(cells[c][1]['A']); c, p = q if q else (None, None)
    if c is None or not cells[c][0].startswith('DFFHQN'): continue
    P = np.array([xy(i, x if j is None else f'{x}[{j}]') for i, x, j in M]); hp = lambda P: float((P.max(0)-P.min(0)).sum())
    if hp(P) < a.span: continue
    K = 1
    for K in range(2, a.max+1):  # k-means with farthest-point start
        C = [P[0]]
        while len(C) < K: C.append(P[np.argmax(np.min([np.abs(P-c_).sum(1) for c_ in C], 0))])
        C = np.array(C)
        for _ in range(25):
            g = np.argmin(np.abs(P[:, None]-C[None]).sum(2), 1); C = np.array([np.median(P[g == k], 0) if (g == k).any() else C[k] for k in range(K)])
        if max(hp(P[g == k]) for k in range(K) if (g == k).any()) < a.span: break
    ff = cells[c][1]
    for k in range(1, K):
        S = [M[j] for j in np.where(g == k)[0]]
        if not S: continue
        nm = f'{n}_k{k}'; nn += 1
        if inv: new.append(f"wire {nm}_n, {nm}; DFFHQNx2_ASAP7_75t_R kf{nn} (.CLK({ff['CLK']}), .D({ff['D']}), .QN({nm}_n)); INVx5_ASAP7_75t_R ki{nn} (.A({nm}_n), .Y({nm}));")
        else: new.append(f"wire {nm}; DFFHQNx2_ASAP7_75t_R kf{nn} (.CLK({ff['CLK']}), .D({ff['D']}), .QN({nm}));")
        for i, x, j in S:
            if j is None: ml[i][x] = nm
            else: ml[i][x][j] = nm
            names.setdefault(i, 1)
    stat[(I[M[0][0]]['type']+'.'+M[0][1], K)] += 1
for i in names:
    h = lines[mline[i]].split(' (')[0]; lines[mline[i]] = h+' ('+', '.join(f'.{p}({{{", ".join(reversed(n))}}})' if isinstance(n, list) else f'.{p}({n})' for p, n in ml[i].items())+');'
V = '\n'.join(lines); j = V.index('TIELOx1'); open(f'{d}/net.v', 'w').write(V[:j]+'\n'.join(new)+'\n'+V[j:]); print(a.cfg, a.tag, nn, 'register copies', dict(stat))
