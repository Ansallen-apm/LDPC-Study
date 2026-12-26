#!/usr/bin/env python3
"""topfp.py WORK CONFIG --gx um --gy um [--mv 30] [--seed 1] [--ar 1] [--pf F]: floorplan of the whole decoder from top.json (topsyn.py).
Hard macros = the routed units (sizes and M6 pin positions of WORK/impl); connection variants that were not hardened (other number of sources or
destinations) get a width scaled with the cell area of the extra selector inputs and the pin positions of the hardened sibling.
Writes WORK/top/CONFIG/TAG/: macros.lef (M1-M5 blocked, pins on M6), net.v, place.tcl, info.json (macro list, buses, HPWL)."""
import argparse, json, re, os, sys, subprocess, collections, math, numpy as np
from units import *
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('--gx', type=float, default=2.16); a.add_argument('--gy', type=float, default=4.32); a.add_argument('--mv', type=int, default=30); a.add_argument('--seed', type=int, default=1); a.add_argument('--ar', type=float, default=1); a.add_argument('--tag', default=''); a.add_argument('--fill', type=float, default=.985); a.add_argument('--syn', default=''); a.add_argument('--wt', default='', help='placement weight per bus type, e.g. bf_slice.flip:3'); a.add_argument('--star', default='', help='bus type driven by one buffer per die quadrant, e.g. bf_phase.act'); a.add_argument('--tim', default='', help='bp8d: weight and limits (um) of the timing terms: w,flip+flane.q,synd-lane,synd-phase,lane-slice'); a = a.parse_args()
W = os.path.abspath(a.work); cfg = a.cfg; C = CFG[cfg]; H = 36.72; tag = a.tag or f'g{a.gx:g}_{a.gy:g}'; T = f'{W}/top/{cfg}'; d = f'{T}/{tag}'; os.makedirs(d, exist_ok=True)
m = json.load(open(f'{T}{a.syn}/top.json'))['modules']['top']; J = json.load(open(f'{W}/gen/{tab(C)}.json')); I2 = lambda s: int(s, 2) if isinstance(s, str) else s
# ---- unit library: (module, key) -> hardened unit, its key, um2 of cells per extra source
S5 = {'bp8d': dict(rdlane=('bf_lane1', 5, 26), sellane=('bf_zlane0', 6, 26), bf_flane=('bf_flane1', 5, 41), bf_slice=('bf_slice0_0', 4, 0), bf_synd=(None, None, 26), bf_phase=('bf_phase', 0, 0)),
      'p4f4d': dict(orlane=('ms_lane4', 7, 33), ms_colsel=('ms_col37', 1, 249), ms_cnu=('ms_cnu0', 0, 0), ms_cmem=('ms_cmem0', 0, 0))}[cfg.split('+')[0]]
HARD = {('sellane', 7): 'bf_zlane4', ('bf_synd', 8): 'bf_synd0', ('bf_synd', 9): 'bf_synd9', ('bf_synd', 10): 'bf_synd9', ('bf_synd', 7): 'bf_synd0', ('ms_appcol', 2): 'ms_col35', ('ms_appcol', 3): 'ms_col35', ('ms_colsel', 2): 'ms_col35', ('ms_colsel', 3): 'ms_col35'}
def unitdir(n): return f'{W}/impl/{n}' if '/' in n else f'{W}/impl/{cfg}/{n}'
Uall = units(C, W)[0]
memo = {}
def master(c):
    p = {k: I2(v) for k, v in c.get('parameters', {}).items()}; t = c['type']; F = J.get('F', 1); key = {'rdlane': lambda: p['N']//F, 'sellane': lambda: p['N'], 'bf_flane': lambda: p['N'], 'bf_synd': lambda: p['N'], 'ms_appcol': lambda: p['N'], 'ms_colsel': lambda: p['N'], 'orlane': lambda: p['N']}.get(t, lambda: 0)()
    k = (t, key)
    if k in memo: return memo[k]
    n, k0, sl = S5[t]; n = HARD.get(k, n); un = n.split('/')[-1]; dd = unitdir(n); src = {'bf_synd9': 9, 'bf_synd0': 8, 'bf_zlane4': 7, 'ms_col35': 2}.get(un, k0)
    if un == 'bf_synd9': src = len(Uall['bf_synd9']['inp'][3:4]) and Uall['bf_synd9']['inp'][3][1]
    fp = open(f'{dd}/fp.tcl').read(); w0, h0 = map(float, re.search(r'-die_area "0 0 (\S+) (\S+)"', fp).groups()); pos = {q[1]: (float(q[2]), float(q[3])) for q in re.finditer(r'-pin_name \{(\S+)\} -layer M6 -location \{(\S+) (\S+)\}', open(f'{dd}/pins.tcl').read())}
    lg = f'{dd}/place.log'; ar = float(re.findall(r'Design area (\S+)', open(lg).read())[-1]); w = w0*(1+(key-src)*sl/ar) if key != src else w0; w = round(w/.054)*.054; pins = {}
    for port, bits in c['connections'].items():
        if port in ('y', 'm'): continue
        for i in range(len(bits)):
            nm = f'{port}[{i}]' if len(bits) > 1 else port; q = pos.get(nm) or pos.get(f'{port}[{i}]') or pos.get(port)
            if q is None: # variant with more sources: position of the same bit of an existing source, moved by one pin pitch
                sz = len(bits)//max(1, key*(F if t == 'rdlane' else 1)); j = i % (sz*src*(F if t == 'rdlane' else 1)); q = pos[f'{port}[{j}]']; q = (q[0]+.2, q[1])
            pins[nm] = (min(q[0]*w/w0, w-.1), q[1])
    memo[k] = dict(name=f'{t}_{key}', w=w, h=h0, dbl=int(h0 > 50), pins=pins, dir=c['port_directions'] if 'port_directions' in c else {}, unit=un, scaled=key != src, cell=ar+(key-src)*sl, type=t); return memo[k]
mac = [(n, c) for n, c in m['cells'].items() if not c['type'].endswith('_R')]; std = [(n, c) for n, c in m['cells'].items() if c['type'].endswith('_R')]; idx = {n: i for i, (n, c) in enumerate(mac)}; M = [master(c) for n, c in mac]
# ---- signal bits
bit = collections.defaultdict(list); drv = {}
for i, (n, c) in enumerate(mac):
    for port, bits in c['connections'].items():
        if port in ('y', 'm') or port == 'clk': continue
        for j, b in enumerate(bits):
            if isinstance(b, int): bit[b].append((i, port, j, len(bits)))
            if isinstance(b, int) and c['port_directions'][port] == 'output': drv[b] = (i, port)
WT = {q.split(':')[0]: float(q.split(':')[1]) for q in a.wt.split(',') if q}; bus = collections.Counter(); pn = []; pnb = []
for b, l in bit.items():
    if b not in drv: continue
    di = drv[b]; s = tuple(sorted({x[0] for x in l}))
    if len(s) < 2: continue
    bus[s] += WT.get(M[di[0]]['type']+'.'+di[1], 1); pn.append(l); pnb.append((b, M[di[0]]['type']+'.'+di[1]))
wid = [x['w'] for x in M]; dbl = [x['dbl'] for x in M]; gx, gy = a.gx, a.gy; cell = sum(x['cell'] for x in M); mblk = sum(x['w']*x['h'] for x in M)
rowlen = sum(w+gx for w, q in zip(wid, dbl) if not q)+2*sum(max([w for w, q in zip(wid, dbl) if q] or [0])+gx for q in dbl if q); pitch = H+gy; best = None
for R in range(2 if any(dbl) else 1, 80):
    Wd = rowlen/a.fill/R; r = abs(math.log(R*pitch/Wd/a.ar))
    if best is None or r < best[0]: best = (r, R, Wd)
R, Wd = best[1:]
if a.fill < 1: Wd = max(Wd, rowlen/R+max(w for w, q in zip(wid, dbl) if not q)*.12)
sites = []; nd = sum(dbl); wd = max([w for w, q in zip(wid, dbl) if q] or [0])+gx
if nd:  # regular grid of sites for the double-height macros
    nr = min(R//2, max(1, round(math.sqrt(nd*Wd/(R*pitch))*(R*pitch)/Wd))) if nd > 1 else 1; nc = math.ceil(nd/nr); full = [nc]*nr
    while sum(full) > nd: full[len(full)//2 if len(full) % 2 else 0] -= 1; full.sort(key=lambda x: -x)
    rows = [min(R-2, round((k+.5)*R/nr-1)) for k in range(nr)]; assert all(b-a_ >= 2 for a_, b in zip(rows, rows[1:])), rows
    for r, q in zip(rows, full): sites += [((i+.5)*Wd/q-wd/2, r) for i in range(q)]
inp = [f'{Wd:.4f} {R} {H} {gx} {gy} {len(M)} {len(bus)} {len(pn)} {a.seed} {a.mv}'] + [f'{w:.4f} {q}' for w, q in zip(wid, dbl)] + [str(len(sites))] + [f'{x:.4f} {r}' for x, r in sites]
inp += [f'{w} {len(s)} '+' '.join(map(str, s)) for s, w in bus.items()]
P = lambda i, port, j, L: M[i]['pins'][f'{port}[{j}]' if L > 1 else port]
inp += [f'{len(l)} '+' '.join(f'{i} {P(i, p, j, L)[0]:.2f} {P(i, p, j, L)[1]:.2f}' for i, p, j, L in l) for l in pn]
tt = []
if a.tim:  # distances centre to centre; see fp.cpp
    tw, l1, l2, l3, l4 = map(float, a.tim.split(',')); ty = [x['type'] for x in M]; C1, C2, C3, C4 = ({} for _ in range(4)); put = lambda D_, k, v: D_.setdefault(k, set()).add(v)
    for (b, t), l in zip(pnb, pn):
        di = drv[b][0]
        for x in l:
            if x[0] == di: continue
            u = ty[x[0]]
            if t == 'bf_slice.flip' and u == 'bf_flane': put(C1, x[0], di)
            elif t == 'bf_flane.q': put(C2, di, x[0])
            elif t == 'bf_synd.q' and u in ('rdlane', 'bf_phase'): put(C3, x[0], di)
            elif t == 'rdlane.q': put(C4, di, x[0])
    for i in C1: tt.append((l1, tw, i, C1[i], C2[i]))
    for i in C3: tt.append((l2 if ty[i] == 'rdlane' else l3, tw, i, (), C3[i]))
    for i in C4: tt.append((l4, tw, i, (), C4[i]))
inp.append(str(len(tt))); inp += [f'{l} {w} {len(p)} {len(q)} {i} '+' '.join(map(str, list(p)+list(q))) for l, w, i, p, q in tt]
r = subprocess.run([f'{W}/fp'], input='\n'.join(inp)+'\n', capture_output=True, text=True); print(cfg, tag, f'{len(M)} macros, {R} rows, {Wd:.1f} x {R*pitch:.1f} um, cell/floorplan {cell/(Wd*R*pitch):.3f}, macro/floorplan {mblk/(Wd*R*pitch):.3f};', r.stderr.strip().replace('\n', '; '), 'exit', r.returncode, flush=True)
pl = [l.split() for l in r.stdout.strip().split('\n')]; MG = 2.16  # die margin around the rows
X = [round((float(p[0])+MG)/.054)*.054 for p in pl]; Y = [round((float(p[1])+MG+((2*H+gy-x['h'])/2 if x['dbl'] else 0))/.27)*.27 for p, x in zip(pl, M)]; O = [('R0', 'MY', 'MX', 'R180')[int(p[2])] for p in pl]; DW = round((Wd+2*MG)/.54)*.54; DH = round((R*pitch+2*MG)/.54)*.54
def pxy(i, port, j, L):
    q = P(i, port, j, L); x = M[i]; o = O[i]; return X[i]+(x['w']-q[0] if o in ('MY', 'R180') else q[0]), Y[i]+(x['h']-q[1] if o in ('MX', 'R180') else q[1])
with open(f'{d}/pins.txt', 'w') as f:  # one macro-to-macro net per line: net, bus type, then "macro port bit x y" with the driver first
    for (b, t), l in zip(pnb, pn):
        l = sorted(l, key=lambda q: (q[0], q[1]) != drv[b]); f.write(f'n{b} {t} '+' '.join('%d %s %d %.2f %.2f' % (i, p, j, *pxy(i, p, j, L)) for i, p, j, L in l)+'\n')
if True:
  with open(f'{d}/macros.lef', 'w') as f:
      f.write('VERSION 5.8 ;\nBUSBITCHARS "[]" ;\nDIVIDERCHAR "/" ;\n')
      for x in memo.values():
          f.write(f"MACRO {x['name']}\n CLASS BLOCK ;\n ORIGIN 0 0 ;\n SIZE {x['w']:.3f} BY {x['h']:.3f} ;\n SYMMETRY X Y ;\n")
          for p, (px, py) in x['pins'].items(): f.write(f" PIN {p}\n  DIRECTION {'OUTPUT' if x['dir'][p.split('[')[0]] == 'output' else 'INPUT'} ;\n  USE {'CLOCK' if p == 'clk' else 'SIGNAL'} ;\n  PORT\n   LAYER M6 ;\n    RECT {px-.064:.3f} {py-.016:.3f} {px+.064:.3f} {py+.016:.3f} ;\n  END\n END {p}\n")
          f.write(' OBS\n'+''.join(f"  LAYER M{l} ;\n   RECT 0 0 {x['w']:.3f} {x['h']:.3f} ;\n" for l in range(1, 6))+f" END\nEND {x['name']}\n")
      f.write('END LIBRARY\n')
# ---- netlist: nets are n<bit>; constants are tied to one cell
ports = m['ports']; pb = {}; al = []
for p, v in ports.items():
    for i, b in enumerate(v['bits']): pb.setdefault(b, []).append((p, i, v['direction']))
with open(f'{d}/net.v', 'w') as f:
    net = lambda b: f'n{b}' if isinstance(b, int) else 'tie'+(b if b in '01' else '0')
    f.write('module top('+', '.join(ports)+');\n'+''.join(f"{v['direction']} {'['+str(len(v['bits'])-1)+':0] ' if len(v['bits']) > 1 else ''}{p};\n" for p, v in ports.items())); nets = {b for n, c in m['cells'].items() for k, bs in c['connections'].items() if k not in 'ym' or len(bs) < 100 for b in bs if isinstance(b, int)} | {b for b in pb if isinstance(b, int)}
    f.write(''.join(f'wire n{b};\n' for b in nets)+'wire tie0, tie1;\nTIELOx1_ASAP7_75t_R tl(.L(tie0)); TIEHIx1_ASAP7_75t_R th(.H(tie1));\n')
    inst = {}
    star = {b for b, t in pnb if t == a.star}; quad = lambda i: int(X[i]+M[i]['w']/2 > DW/2)+2*int(Y[i]+M[i]['h']/2 > DH/2)  # one buffer per quadrant: no logic change
    for b in star: f.write(''.join(f'wire n{b}_q{k}; BUFx12f_ASAP7_75t_R sb{b}_{k} (.A(n{b}), .Y(n{b}_q{k}));\n' for k in range(4)))
    net0 = net
    for i, (n, c) in enumerate(mac):
        net = (lambda b, i=i: f'n{b}_q{quad(i)}' if b in star and drv[b][0] != i else net0(b))
        inst[n] = f"m{i}"; f.write(f"{M[i]['name']} m{i} ("+', '.join(f".{p}({{{', '.join(net(b) for b in reversed(bs))}}})" if len(bs) > 1 else f'.{p}({net(bs[0])})' for p, bs in c['connections'].items() if not (p in ('y', 'm') and len(bs) > 100))+');\n')
    net = net0
    for i, (n, c) in enumerate(std): f.write(f"{c['type']} c{i} ("+', '.join(f'.{p}({net(bs[0])})' for p, bs in c['connections'].items() if bs)+');\n')
    for b, l in pb.items():
        for p, i, dr in l:
            q = f'{p}[{i}]' if len(ports[p]['bits']) > 1 else p; f.write(f'assign {net(b)} = {q};\n' if dr == 'input' else f'assign {q} = {net(b)};\n')
    f.write('endmodule\n')
open(f'{d}/place.tcl', 'w').write('proc pm {b n x y o} { set i [$b findInst $n]; $i setOrient $o; $i setLocation [expr round($x*1000)] [expr round($y*1000)]; $i setPlacementStatus FIRM }\nset b [[[ord::get_db] getChip] getBlock]\n'+''.join(f'pm $b m{i} {x:.3f} {y:.3f} {o}\n' for i, (x, y, o) in enumerate(zip(X, Y, O))))
json.dump(dict(cfg=cfg, tag=tag, W=DW, H=DH, area=DW*DH, cell=cell, macro=mblk, rows=R, gx=gx, gy=gy, sa=r.stderr, over=r.returncode, items=[dict(name=f'm{i}', orig=mac[i][0], master=x['name'], unit=x['unit'], type=x['type'], x=X[i], y=Y[i], o=O[i], w=x['w'], h=x['h']) for i, x in enumerate(M)], bus={f'n{b}': t for b, t in pnb}, masters={x['name']: dict(unit=x['unit'], w=x['w'], h=x['h'], scaled=x['scaled'], cell=x['cell']) for x in memo.values()}, std=len(std)), open(f'{d}/info.json', 'w'))
