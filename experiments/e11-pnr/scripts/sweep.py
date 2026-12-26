#!/usr/bin/env python3
"""sweep.py WORK CONFIG "gx,gy gx,gy ..." [--mv 20] [--open] [--it 40]: floorplan area sweep with topfp.py and the small router gr.cpp. For each spacing
one line in WORK/top/sweep.jsonl: area, overflow, wire length and driver-sink distances per bus. Macro-to-macro nets plus the multi-macro control and load nets (addext.py)."""
import argparse, json, os, sys, subprocess, collections, re, numpy as np
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('g'); a.add_argument('--mv', default='20'); a.add_argument('--open', action='store_true'); a.add_argument('--it', type=int, default=40); a.add_argument('--gc', type=float, default=8.64); a.add_argument('--seed', default='1'); a.add_argument('--reuse', action='store_true'); a.add_argument('--fpargs', default=''); a.add_argument('--suf', default=''); a.add_argument('--use45', default='.2,.15'); a = a.parse_args()
W = os.path.abspath(a.work); H = os.path.dirname(os.path.abspath(__file__)); TR = {2: 1/.039, 3: 1/.036, 4: 1/.048, 5: 1/.048, 6: 1/.064, 7: 1/.064, 8: 1/.08, 9: 1/.08}; M = .25; u4, u5 = map(float, a.use45.split(','))
top = [(TR[6]+TR[8])*(1-M), (TR[7]+TR[9])*(1-M)]; ch = [top[0]+TR[2]*.5+TR[4]*(1-M), top[1]+TR[3]*.5+TR[5]*(1-M)]; mc = [top[0]+(TR[4]*(1-M-u4) if a.open else 0), top[1]+(TR[5]*(1-M-u5) if a.open else 0)]
for g in a.g.split():
    gx, gy = g.split(','); tag = f'g{float(gx):g}_{float(gy):g}'+(f's{a.seed}' if a.seed != '1' else '')+a.suf; d = f'{W}/top/{a.cfg}/{tag}'
    if not (a.reuse and os.path.exists(f'{d}/pins.txt')): r = subprocess.run([sys.executable, f'{H}/topfp.py', W, a.cfg, '--gx', gx, '--gy', gy, '--mv', a.mv, '--seed', a.seed, '--tag', tag]+a.fpargs.split(), capture_output=True, text=True); print(r.stdout.strip(), r.stderr[-600:], flush=True)
    subprocess.run([sys.executable, f'{H}/addext.py', W, a.cfg, tag]); I = json.load(open(f'{d}/info.json')); L = [l.split() for l in open(f'{d}/pins.txt')]
    inp = [f"{I['W']} {I['H']} {a.gc} {a.it} {len(I['items'])} {len(L)} {ch[0]:.3f} {ch[1]:.3f} {mc[0]:.3f} {mc[1]:.3f}"]+[f"{m['x']:.2f} {m['y']:.2f} {m['w']:.2f} {m['h']:.2f}" for m in I['items']]+[f'{(len(l)-2)//5} '+' '.join(' '.join(l[k+3:k+5]) for k in range(2, len(l), 5)) for l in L]
    r = subprocess.run([f'{W}/gr'], input='\n'.join(inp)+'\n', capture_output=True, text=True); res = re.search(r'RESULT (.*)', r.stderr)[1].split(); q = dict(zip(res[::2], map(float, res[1::2]))); s = '_open' if a.open else ''; open(f'{d}/len{s}.txt', 'w').write(r.stdout); open(f'{d}/gr2{s}.log', 'w').write(r.stderr)
    wl = collections.defaultdict(float); n = collections.Counter(); ds = collections.defaultdict(list)
    for l, o in zip(L, r.stdout.split('\n')): v = list(map(float, o.split())); wl[l[1]] += v[0]; n[l[1]] += 1; ds[l[1]] += v[1:]
    o = dict(cfg=a.cfg, tag=tag, ext=True, open=a.open, mv=a.mv, area=I['area'], cell_frac=round(I['cell']/I['area'], 4), sa_over=I['over'], **q, wl_mm={k: round(v/1e3, 1) for k, v in wl.items()}, nets=n, dist_mean={k: round(float(np.mean(v)), 1) for k, v in ds.items()}, dist_p99={k: round(float(np.percentile(v, 99)), 1) for k, v in ds.items()}, dist_max={k: max(v) for k, v in ds.items()})
    open(f'{W}/top/sweep.jsonl', 'a').write(json.dumps(o)+'\n'); print(json.dumps(o), flush=True)
