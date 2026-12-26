#!/usr/bin/env python3
"""rins.py WORK CFG TAG BASE [--only FILE]: called inside the tool run (E15). Reads BASE.nets (all nets with pin positions), routes them, inserts BUFx12f on the routes
(gr.cpp, GRBUF) and writes BASE.eco.tcl for rtop.tcl's 'apply' procedure. --only: insert only on the nets listed in FILE (repair of nets that violate after routing)."""
import sys, os, re, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import segroute as G
W, cfg, tag, base = sys.argv[1:5]; only = set(open(sys.argv[6]).read().split()) if '--only' in sys.argv else None; PRE = os.environ.get('RPRE', 'rb'); I = json.load(open(f'{W}/top/{cfg}/{tag}/info.json')); N = G.load(base+'.nets'); cap = {}
ty = lambda i: I['items'][int(i[1:])]['type'] if re.match(r'm\d+$', i) else None
for i, x in enumerate(I['items']):
    u = I['masters'][x['master']]['unit']
    if u not in cap: B = json.load(open(f'{W}/impl/{cfg}/{u}/bnd.json'))['cap']; mx = {}; [mx.__setitem__(k.split('[')[0], max(v, mx.get(k.split('[')[0], 0))) for k, v in B.items()]; cap[u] = (B, mx)
LAM = float(os.environ.get('RLAM', 8)); LAMN = float(os.environ.get('RLAMN', 25)); LB = dict((k, float(v)) for k, v in (x.split(':') for x in os.environ.get('RLB', 'rdlane.q:35,sellane.q:60,ms_cnu.l:25,ms_cnu.wr:35,ms_cmem.rd:25,ms_colsel.q:25').split(',')))  # cost of a repeater in ps: buses that toggle a lot, or have slack, get fewer
NOPD = set(os.environ.get('RNOPD', 'rdlane.q,sellane.q').split(','))  # buses with slack: short trees
DIR = set(os.environ.get('RDIR', 'bf_slice.af,bf_phase.act_d').split(','))  # few nets, long: direct routes with priority
LIM = dict((k, int(v)) for k, v in (x.split(':') for x in os.environ.get('RLIM', 'bf_synd.q:950,bf_slice.flip:1100,ld:1500').split(',')))  # longest path in um before the net gets priority
def flag(n, ck, t, d, ld, T):  # criticality for gr.cpp: 1 priority, 2 shortest-path tree, 4 direct routes, + 8 x path limit
    k = 'ld' if ld and t is None else f"{t}.{d[1].split('[')[0]}"
    return G.isck(n, ck)+(4 if k in DIR or (t is None and any(s[1] in ('iso', 'en') and ty(s[0]) in ('bf_synd', 'bf_flane') for s in T[1:])) else 0)+(2 if k == 'ld' or (t is not None and k not in NOPD) else 0)+8*LIM.get(k, 0)
def pc(t):
    if ty(t[0]): B, mx = cap[I['masters'][I['items'][int(t[0][1:])]['master']]['unit']]; return min(12., B.get(t[1], mx.get(t[1].split('[')[0], 1.5)))
    return 2.34 if t[5].startswith('BUFx12f') else 1.0
A = []; sel = []
for n, ck, T in N:
    d = T[0]; t = ty(d[0]); skip = ck or n == 'clk' or n.startswith(('clknet', 'sk')) or (only is not None and n not in only) or any(x[0] == '@P' for x in T[1:]); x = re.search(r'x(\d+)', d[5]); x = float(x[1]) if x else 1.
    R, cm = (2., 38.) if t else (.35, 150.) if d[5].startswith('BUFx12f') else (.05, 60.) if d[0] == '@P' else (2.2/max(x, 1), min(150., 30.*x)); ld = all((s[1].split('[')[0].startswith('ld') and ty(s[0])) or s[1] == 'CLK' for s in T[1:]) or d[0] == '@P' or d[5].startswith('ICG')
    A.append((R, cm, 1e5 if skip else LAMN if ld else LB.get(f"{t}.{d[1].split('[')[0]}", LAM), flag(n, ck, t, d, ld, T))); sel.append(not skip)
with open(base+'.att', 'w') as f:
    for (n, ck, T), a in zip(N, A): f.write('%g %g %g %d ' % a+' '.join('%.2f' % pc(t) for t in T[1:])+'\n')
R = G.route(W, N, I, base, uses=(tuple(map(float, os.environ.get('RUSE', '.325,.22').split(','))),) if only is None else ((.2, .15),), env=dict(GRPDC=os.environ.get('RPDC', '1'), GRATT=base+'.att', GRBUF=base+'.buf'), cache=only is None); nb = nn = 0
with open(base+'.eco.tcl', 'w') as f:
    for (n, ck, T), s, l in zip(N, sel, open(base+'.buf')):
        v = l.split(); k = int(v[0])
        if not s or k == 0: continue
        par = [(int(v[1+3*i]), float(v[2+3*i]), float(v[3+3*i])) for i in range(k)]; dr = list(map(int, v[1+3*k:])); nn += 1
        f.write('ap {%s} %s {%s} {%s}\n' % (n, f'{PRE}{nb}', ' '.join('%d %d %d' % (p, round(x*1e3), round(y*1e3)) for p, x, y in par), ' '.join(f'{t[0]} {{{t[1]}}} {q}' for t, q in zip(T[1:], dr) if q >= 0))); nb += k
for x in ('.att', '.buf', '.tree'): os.path.exists(base+x) and os.remove(base+x)
print('RINS nets', nn, 'buffers', nb, 'overflow', {k: v['overflow_pct'] for k, v in R.items()}, 'wire mm', [round(v['wl_um']/1e3) for v in R.values()], re.findall(r'BUFFERS.*', open(base+'.gr0.log').read()))
