#!/usr/bin/env python3
"""nets.py WORK CONFIG TAG: preparation of the nets with several sinks, after topfp.py and before routing (E14). No change of function.
 1 control nets (driver: top-level cell). If the macro sinks span more than --span um and the net starts at a flop (through inverters/buffers), the flop is copied, one copy
   per spatial cluster. Clusters with more than --maxs sinks get one BUFx12f per --maxs sinks (repair_design leaves such nets unbuffered). --bufonly types: buffers, no copies.
 2 macro nets of the types --star: the tool's Steiner tree serves far sinks through detours. If the path to a sink in the spanning tree is more than --det um longer than the
   direct distance, the net is split at the source into the branches of a path-length-aware tree, each with its own BUFx12f. pins.txt gets one line per branch (n12_s1).
 3 bp8d: every column-flip flag reaches each anygate cell group (placed at its bf_flane by topsta.py) through its own buffer."""
import argparse, json, re, os, collections, numpy as np
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--span', type=float, default=420); a.add_argument('--maxs', type=int, default=5); a.add_argument('--bufonly', default='ms_colsel'); a.add_argument('--star', default='bf_slice.flip,bf_phase.act_d'); a.add_argument('--det', type=float, default=50); a.add_argument('--minpath', type=float, default=300); a = a.parse_args()
d = f'{a.work}/top/{a.cfg}/{a.tag}'; V = open(f'{d}/net.v').read(); assert '_k1' not in V and '_s1' not in V; I = json.load(open(f'{d}/info.json'))['items']; pos = {}
for q in re.finditer(r'MACRO (\S+)\n(.*?)END \1\n', open(f'{d}/macros.lef').read(), re.S):
    for p in re.finditer(r' PIN (\S+)\n.*?RECT (\S+) (\S+) (\S+) (\S+)', q[2], re.S): pos[(q[1], p[1])] = ((float(p[2])+float(p[4]))/2, (float(p[3])+float(p[5]))/2)
def xy(i, p, j=None): x = I[i]; q = pos[(x['master'], p if j is None else f'{p}[{j}]')]; return x['x']+(x['w']-q[0] if x['o'] in ('MY', 'R180') else q[0]), x['y']+(x['h']-q[1] if x['o'] in ('MX', 'R180') else q[1])
cells = {}; sink = collections.defaultdict(list); drv = {}; lines = V.split('\n'); mline = {}; ml = {}; cline = {}; used = set(); cused = set()
for k, l in enumerate(lines):
    m = re.match(r'(\w+_ASAP7_75t_R) (c\d+) \((.*)\);$', l)
    if m:
        pins = dict(re.findall(r'\.(\w+)\((\w+)\)', m[3])); cells[m[2]] = (m[1], pins); cline[m[2]] = k
        for p, n in pins.items():
            if p in ('Y', 'QN', 'Q', 'H', 'L', 'CON', 'SN'): drv[n] = (m[2], p)
            else: sink[n].append((m[2], p))
        continue
    m = re.match(r'(\S+) m(\d+) \(', l)
    if m:
        i = int(m[2]); mline[i] = k; P = ml[i] = {}
        for p, b, s in re.findall(r'\.(\w+)\((?:\{([^}]*)\}|(\w+))\)', l): P[p] = list(reversed(b.split(', '))) if b else s
        for p, n in P.items():
            if p != 'clk':
                for j, x in enumerate(n if isinstance(n, list) else [n]): sink[x].append((i, p, j if isinstance(n, list) else None))
def assign(S, nm):
    for i, x, j in S:
        used.add(i)
        if j is None: ml[i][x] = nm
        else: ml[i][x][j] = nm
hp = lambda P: float((P.max(0)-P.min(0)).sum())
def kmeans(P, K):
    C = [P[0]]
    while len(C) < K: C.append(P[np.argmax(np.min([np.abs(P-c_).sum(1) for c_ in C], 0))])
    C = np.array(C)
    for _ in range(25): g = np.argmin(np.abs(P[:, None]-C[None]).sum(2), 1); C = np.array([np.median(P[g == k], 0) if (g == k).any() else C[k] for k in range(K)])
    return [np.where(g == k)[0] for k in range(K) if (g == k).any()]
def groups(P, ok, Kmax=40):
    for K in range(1, Kmax+1):
        G = kmeans(P, K)
        if all(ok(P[g]) for g in G): return G
    return G
new = []; nf = nb = 0; stat = collections.Counter(); ports = set(re.findall(r'(?m)^assign \S+ = (\w+);', V))
PT = [l.split() for l in open(f'{d}/pins.txt')]; mnet = {q[0]: q for q in PT}; bo = a.bufonly.split(',')
for n, l in list(sink.items()):
    M = [q for q in l if len(q) == 3]
    if len(M) < 3 or n in mnet or n.startswith('tie'): continue
    P = np.array([xy(*q) for q in M]); ty = I[M[0][0]]['type']; c = None; inv = 0
    if n in drv:
        c, p = drv[n]
        if cells[c][0].startswith('TIE'): continue
        while c is not None and re.match('INVx|BUFx', cells[c][0]): inv ^= cells[c][0].startswith('INVx'); q = drv.get(cells[c][1]['A']); c, p = q if q else (None, None)
    ff = c is not None and cells[c][0].startswith('DFFHQN') and ty not in bo and hp(P) > a.span
    G = groups(P, lambda Q: hp(Q) < a.span, 12) if ff else [np.arange(len(M))]
    for k, g in enumerate(G):
        nm = n
        if k:
            nm = f'{n}_k{k}'; nf += 1; f_ = cells[c][1]
            if inv: new.append(f"wire {nm}_n, {nm}; DFFHQNx2_ASAP7_75t_R kf{nf} (.CLK({f_['CLK']}), .D({f_['D']}), .QN({nm}_n)); INVx5_ASAP7_75t_R ki{nf} (.A({nm}_n), .Y({nm}));")
            else: new.append(f"wire {nm}; DFFHQNx2_ASAP7_75t_R kf{nf} (.CLK({f_['CLK']}), .D({f_['D']}), .QN({nm}));")
            assign([M[j] for j in g], nm)
        ms, sp = (8, 700) if ty in bo else (a.maxs, a.span*.9)
        if len(g) > ms or (not ff and hp(P[g]) > a.span):
            for h, s in enumerate(groups(P[g], lambda Q: len(Q) <= ms and hp(Q) < sp)): nb += 1; x = f'{nm}_b{h}'; new.append(f'wire {x}; BUFx12f_ASAP7_75t_R nb{nb} (.A({nm}), .Y({x}));'); assign([M[g[j]] for j in s], x); stat['buffers '+ty+'.'+M[0][1]] += 1
    if len(G) > 1: stat['copies '+ty+'.'+M[0][1]] += len(G)-1
def tree(P, al):  # P[0] = driver; path-length-aware spanning tree
    n = len(P); par = np.zeros(n, int); pl = np.zeros(n); D = np.abs(P-P[0]).sum(1); inn = np.zeros(n, bool); inn[0] = True; cost = D.copy(); best = D.copy()
    for _ in range(n-1):
        j = int(np.where(inn, 1e30, cost).argmin()); inn[j] = True; pl[j] = pl[par[j]]+np.abs(P[j]-P[par[j]]).sum()
        for k in range(n):
            if not inn[k]:
                e = np.abs(P[k]-P[j]).sum(); c = al*pl[j]+e
                if c < cost[k]: cost[k] = c; par[k] = j
    return par, pl
out = []; star = a.star.split(','); bb = collections.Counter()
for q in PT:
    T = [q[i:i+5] for i in range(2, len(q), 5)]
    if q[1] not in star or len(T) < 3: out.append(q); continue
    P = np.array([[float(x[3]), float(x[4])] for x in T]); par, pl = tree(P, 0.); D = np.abs(P-P[0]).sum(1)
    if len(T) > 12: G = [g+1 for g in groups(P[1:], lambda Q: len(Q) <= 6 and hp(Q) < 260)]
    elif not ((pl-D > a.det) & (pl > a.minpath)).any(): out.append(q); continue
    else:
        par, pl = tree(P, .7); r = np.arange(len(T))
        for _ in range(len(T)): r = np.where(par[r] == 0, r, par[r])
        G = [np.where((r == k) & (np.arange(len(T)) > 0))[0] for k in sorted(set(r[1:]))]
        if len(G) < 2: out.append(q); continue
    bb[q[1]] += len(G); stat['split '+q[1]] += 1
    for k, g in enumerate(G):
        nb += 1; x = f'{q[0]}_s{k}'; new.append(f'wire {x}; BUFx12f_ASAP7_75t_R nb{nb} (.A({q[0]}), .Y({x}));'); S = [T[j] for j in g]
        assign([(int(t[0]), t[1], int(t[2]) if isinstance(ml[int(t[0])][t[1]], list) else None) for t in S], x); out.append([x, q[1]]+T[0]+[z for t in S for z in t])
open(f'{d}/pins.txt', 'w').write(''.join(' '.join(q)+'\n' for q in out))
if a.cfg[:2] == 'bp':
    gate = {}
    for i, x in enumerate(I):
        if x['type'] == 'bf_flane':
            y = cells[drv[ml[i]['en']][0]][1]['B']; na = cells[drv[y][0]][1]
            for k in 'ABCD': gate[drv[na[k]][0]] = i
    for i, x in enumerate(I):
        if x['type'] != 'bf_slice': continue
        n = ml[i]['af']; L = [q for q in sink[n] if len(q) == 2]; F = collections.defaultdict(list); [F[gate.get(q[0], -1)].append(q) for q in L]
        for k, (e, S) in enumerate(F.items()):
            nb += 1; x_ = f'{n}_s{k}'; new.append(f'wire {x_}; BUFx12f_ASAP7_75t_R nb{nb} (.A({n}), .Y({x_}));'); stat['buffers af'] += 1
            for c, p in S: cells[c][1][p] = x_; cused.add(c)
for i in used: h = lines[mline[i]].split(' (')[0]; lines[mline[i]] = h+' ('+', '.join(f'.{p}({{{", ".join(reversed(n))}}})' if isinstance(n, list) else f'.{p}({n})' for p, n in ml[i].items())+');'
for c in cused: lines[cline[c]] = f'{cells[c][0]} {c} ('+', '.join(f'.{p}({n})' for p, n in cells[c][1].items())+');'
V = '\n'.join(lines); j = V.index('TIELOx1'); open(f'{d}/net.v', 'w').write(V[:j]+'\n'.join(new)+'\n'+V[j:]); print(a.cfg, a.tag, nf, 'flop copies', nb, 'buffers', dict(stat), 'branches', dict(bb))
