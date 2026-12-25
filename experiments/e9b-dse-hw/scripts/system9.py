#!/usr/bin/env python3
"""system9.py WORK OUT [--ld 4] : system model (all outputs are MODELLED) from the synthesised unit results (WORK/res9.json), the RTL cycle counts and the
per-frame statistics of the reference models (WORK/stats). Writes OUT/system.csv (every engine combination, RBER and wire factor).
B = one min-sum engine. A = N CL2 engines sharing one min-sum engine; a frame that CL2 does not solve in 20 iterations waits (its CL2 engine is
blocked, the channel bits stay there) until the min-sum is free and has loaded it. At RBER 0.8% A sends every frame straight to the min-sum, except with the P20 code.
Clock: min(1 GHz, unit-crossing fmax with the wire delay of that wire factor). Load: --ld columns per cycle, unload overlaps the next load."""
import argparse, json, csv, heapq, math, random, os
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('out'); a.add_argument('--ld', type=int, default=4); a.add_argument('--payload', type=int, default=4096); a.add_argument('--nf', type=int, default=30000); a.add_argument('--csv', default='system.csv'); a = a.parse_args()
W = a.work; J = json.load(open(f'{W}/res9.json')); RB = ['0.002', '0.004', '0.006', '0.008']; BITS = a.payload*8; K = json.load(open(f'{W}/cycfit.json')) # constants of the cycle formulas, fitted to RTL runs
WV = {'x0': ('wire0', 'x0'), 'x0.5': ('wire0.5', 'x0.5'), 'x1': ('nominal', 'x1'), 'x2': ('wire2', 'x2')}
def rd(f): return [{k: int(v) for k, v in r.items()} for r in csv.DictReader(open(f'{W}/stats/{f}.csv'))]
S = {}
def stats(f):
    if f not in S: S[f] = rd(f) if os.path.exists(f'{W}/stats/{f}.csv') else None
    return S[f]
def e(o, wk, r, k): # energy of a configuration; RBERs without a trace are scaled with the measured trend of config m0-type runs (cycfit 'trend')
    v = o['var'].get(wk) or {}; g = o['geom']
    if r in v and k in v[r]: return v[r][k]
    if '0.004' not in v: return None
    return v['0.004'].get(k, 0)*(K['trend'][o['kind']].get(r, 1) if k == 'iter' else 1)
def ms_eng(c, wk):
    o = J[c]; g = o['geom']; en, tk = WV[wk]; f = min(1000, o['time'][tk]['fmax_mhz']); gap = g['cyc_iter']/g['NS']; L = math.ceil(g['nb']/a.ld)
    dec = lambda layers: (math.ceil(layers/g['P'])-1)*gap+K['ms'][c]; return dict(c=c, o=o, f=f, C=g['C'], L=L, dec=dec, area=o['area_um2'], code=o['code'], en=en, max=dec(20*g['mb']))
def bf_eng(c, wk):
    o = J[c]; g = o['geom']; en, tk = WV[wk]; f = min(1000, o['time'][tk]['fmax_mhz']); wl = 3 if c != 'b4o' else 2; L = g['G']+4
    dec = lambda q: q['cl2_groups']+2*max(0, q['cl2_iter']-1)+wl*q['cl2_wph']+K['bf'][c][0]+K['bf'][c][1]*q['cl2_iter']; return dict(c=c, o=o, f=f, L=L, dec=dec, area=o['area_um2'], code=o['code'], pc=g['pc'], en=en, max=(g['G']+2)*20+wl*11+sum(K['bf'][c][i]*20**i for i in (0, 1)))
def B(m, r):
    s = stats(f"{m['code']}_pc4_{r}"); d = [m['dec'](q['ms_slots']) for q in s]; t = [(m['L']+x)/m['f'] for x in d]; mean = sum(t)/len(t); rate = min(m['C']/mean, m['f']/m['L'])  # frames/us; one load port
    lay = sum(q['ms_layers_ideal'] for q in s)/len(s); lr = sum(q['ms_slots'] for q in s)/len(s); mb = m['o']['geom']['mb']; ei, el = e(m['o'], m['en'], r, 'iter'), e(m['o'], m['en'], r, 'load')
    return dict(gbs=rate*a.payload/1e3, area=m['area'], pj=(lay/mb*ei+el)*1e3/BITS, pj_rtlstop=(lr/mb*ei+el)*1e3/BITS, lat=mean*1e3, p999=sorted(t)[int(.999*len(t))]*1e3, worst=(m['L']+m['max'])/m['f']*1e3, util='', esc='')
def A(m, b, N, r):
    s = stats(f"{b['code']}_pc{b['pc']}_{r}") if r != '0.008' or b['code'] == 'P20' else None # at 0.8% CL2 is only useful with the P20 code
    if s is None: x = B(m, r); x['area'] = m['area']+N*b['area']; x['worst'] = x['worst']; x['esc'] = 1; return x
    fail = [q for q in s if not q['cl2_ok']]; esc = len(fail)/len(s)
    if len(fail) < 5: esc = max(esc, K['esc_low'].get(r, 1e-4) if b['code'] != 'P20' else 7e-5) # too few failures in the sample: use the rate of the 96000-frame runs of E1
    good = [b['dec'](q)/b['f'] for q in s if q['cl2_ok']]; msl = [q['ms_slots'] for q in (fail if len(fail) >= 5 else stats(f"{b['code']}_pc4_{r}"))]; bmax = (b['max'])/b['f']; bl = b['L']/b['f']; ml = m['L']/m['f']
    rng = random.Random(1); ev = [(rng.random(), i) for i in range(N)]; heapq.heapify(ev); srv = [0.]*m['C']; busy = 0; lat = []; wait = []; port = 0.; last = 0; n = 0
    while n < a.nf:
        t0, i = heapq.heappop(ev); n += 1; t = t0+bl
        if rng.random() < esc:
            t += bmax; k = min(range(m['C']), key=lambda q: srv[q]); st = max(t, srv[k], port); port = st+ml; d = m['dec'](rng.choice(msl))/m['f']; srv[k] = st+ml+d; busy += ml+d; wait.append(st-t); lat.append(srv[k]-t0); nx = st+ml
        else: t += rng.choice(good); lat.append(t-t0); nx = t
        heapq.heappush(ev, (nx, i)); last = max(last, nx)
    rate = n/last; w = sorted(wait) or [0]; lat.sort(); it = sum(q['cl2_iter'] for q in s)/len(s); fb = sum(q['ms_layers_ideal'] for q in fail)/len(s)/m['o']['geom']['mb']
    ep = it*e(b['o'], b['en'], r, 'iter')+e(b['o'], b['en'], r, 'load')+fb*e(m['o'], m['en'], r, 'iter')+esc*e(m['o'], m['en'], r, 'load')
    worst = bl+bmax+N*(ml+m['max']/m['f'])/m['C'] if m['C'] == 1 else bl+bmax+math.ceil(N/m['C'])*(ml+m['max']/m['f'])
    return dict(gbs=rate*a.payload/1e3, area=m['area']+N*b['area'], pj=ep*1e3/BITS, pj_rtlstop=ep*1e3/BITS, lat=sum(lat)/len(lat)*1e3, p999=lat[int(.999*len(lat))]*1e3, worst=worst*1e3, util=busy/last/m['C'], esc=esc, wait999=w[min(len(w)-1, int(.999*len(w)))]*1e3, msmax=(ml+m['max']/m['f'])*1e3)
if __name__ == '__main__':
    M = [c for c, o in J.items() if o['kind'] == 'ms' and c in K['ms'] and o.get('time')]; BF = [c for c, o in J.items() if o['kind'] == 'bf' and o.get('time') and c != 'b4o' and c in K['bf']]; rows = []
    for wk in WV:
        for c in M:
            m = ms_eng(c, wk)
            for r in RB: rows.append(dict(arch='B', ms=c, cl2='', N=0, rber=r, wire=wk, f_ms=round(m['f']), f_cl2='', **B(m, r)))
            for bc in BF:
                b = bf_eng(bc, wk)
                if b['code'] != m['code']: continue
                for N in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32) if wk == 'x1' else (1, 2, 4, 8, 16, 32):
                    for r in RB: rows.append(dict(arch='A', ms=c, cl2=bc, N=N, rber=r, wire=wk, f_ms=round(m['f']), f_cl2=round(b['f']), **A(m, b, N, r)))
    H = ['arch', 'ms', 'cl2', 'N', 'rber', 'wire', 'f_ms', 'f_cl2', 'gbs', 'area', 'gbs_mm2', 'pj', 'pj_rtlstop', 'lat', 'p999', 'worst', 'util', 'esc', 'wait999', 'msmax']
    for x in rows:
        x['gbs_mm2'] = x['gbs']/(x['area']/1e6)
        for k, v in x.items(): x[k] = f'{v:.5g}' if isinstance(v, float) else v
    with open(f'{a.out}/{a.csv}', 'w', newline='') as f: w = csv.DictWriter(f, H, restval=''); w.writeheader(); w.writerows(rows)
    print(len(rows), 'rows')
