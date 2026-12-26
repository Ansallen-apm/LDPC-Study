#!/usr/bin/env python3
"""busrep.py WORK CFG TAG BASE NETLIST: wire length and repeaters of the final database per bus (E15). BASE.nets/BASE.tree: the routed segments (topeval.py). Every segment is traced back
through buffers to its driver. Writes top/CFG/TAG/bus.json, read by energy11.py: um and repeaters (in units of one BUFx12f, by input capacitance) per unit group and port; tree_fF of the clock."""
import sys, os, re, json, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import segroute as G
W, cfg, tag, base, nl = sys.argv[1:6]; I = json.load(open(f'{W}/top/{cfg}/{tag}/info.json'))['items']; N = G.load(base+'.nets'); Tr = G.trees(base)
typ = {'bf_synd': 'synd', 'bf_slice': 'slice', 'bf_flane': 'flane', 'rdlane': 'lane', 'orlane': 'lane', 'ms_appcol': 'col', 'ms_colsel': 'col', 'ms_cnu': 'cnu', 'ms_cmem': 'cmem', 'bf_phase': 'weight'}
CIN = {'BUFx12f': 2.34, 'BUFx16f': 2.34, 'BUFx8': .85, 'BUFx6f': 1.6, 'BUFx4f': 1.0}; drv = {}; buf = {}
for n, ck, T in N:
    drv[n] = (T[0][0], T[0][1], T[0][5])
    for t in T[1:]:
        if t[5].startswith(('BUF', 'HB')): buf[t[0]] = n
def root(n):
    k = 0
    while drv[n][0] in buf and k < 200: n = buf[drv[n][0]]; k += 1
    return n
um = collections.Counter(); nr = collections.Counter(); ct = collections.Counter(); tree = 0.; cap = {}
for (n, ck, T), (nn, E) in zip(N, Tr):
    L = sum(e[2] for e in E) if E else abs(T[0][3]-T[-1][3])+abs(T[0][4]-T[-1][4])
    if G.isck(n, ck): tree += .175*L+sum(CIN.get(t[5].split('_')[0], .6) for t in T[1:] if not re.match(r'm\d+$', t[0])); continue
    r = root(n); i, p, m = drv[r]; q = re.match(r'm(\d+)$', i); p = p.split('[')[0]
    k = f"{typ.get(I[int(q[1])]['type']) or 'zlane'+I[int(q[1])]['master'].split('_')[-1]}.{p}" if q else 'ext.ld_d' if r.startswith('ld_d') else 'control'
    um[k] += L
    if T[0][5].startswith(('BUF', 'HB')) and T[0][0] in buf: nr[k] += CIN.get(T[0][5].split('_')[0], .6)/2.34; ct[k] += 1
json.dump(dict(um=um, rep=nr, cells=ct, tree_fF=tree), open(f'{W}/top/{cfg}/{tag}/bus.json', 'w'), indent=1); print({k: (round(v/1e3), round(nr[k]), ct[k]) for k, v in um.most_common()}, 'tree fF', round(tree))
