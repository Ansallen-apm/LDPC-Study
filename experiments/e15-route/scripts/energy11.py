#!/usr/bin/env python3
"""energy11.py WORK CONFIG TAG [--open] [--mix M4M5,M6M7,M8M9]: nJ per iteration and per load of the full decoder from routed units (WORK/rt) and the routed
lengths of the floorplan TAG. Units without a routed version use the E9b placement estimate (listed). Global wires: per bus, recorded toggles x (length x
layer capacitance + one repeater per SP um). Clock: unit clock pins as in E9b plus the top-level tree (from topsta.py if present), always running."""
import argparse, json, os, sys, collections, math
import collect as K; from units import *
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--open', action='store_true'); a.add_argument('--mix', default=''); a.add_argument('--json', action='store_true'); a.add_argument('--wl', type=float, default=1.); a = a.parse_args()
W = os.path.abspath(a.work); cfg = a.cfg; d = f'{W}/top/{cfg}/{a.tag}'; C = CFG[cfg]; U, j = units(C, W); V2 = .49; REP = 7.7  # fF per repeater (input + internal energy equivalent), repeater.py: (0.234-0.1752)*130
mix = list(map(float, a.mix.split(','))) if a.mix else ([.25, .42, .33] if a.open else [0, .556, .444]); cl = mix[0]*.1714+mix[1]*.1752+mix[2]*.0984
def terms(base, only=None):
    """per phase: unit energies per group (pJ per recorded run) and toggles per output port, scaled to all copies"""
    R = {}; T = {}; O = {}; miss = []; full = collections.Counter(); got = collections.Counter(); src = {}
    for n, u in U.items():
        full[u['grp']] += u['count']; b = u.get('same', n); alt = cfg  # identical units, identical stimulus
        for bs in (f'{W}/rt/{cfg}', f'{W}/../e9b/impl/asap7/{cfg}', f'{W}/impl/asap7/{cfg}')+((f'{W}/rt/{alt}', f'{W}/../e9b/impl/asap7/{alt}') if alt != cfg and u['grp'] in ('cnu', 'cmem') else ()):
            if os.path.exists(f'{bs}/{b}/{n}.jobs.json') and (base == 'rt' or 'rt/' not in bs): src[n] = f'{bs}/{b}'; break
        if n in src: got[u['grp']] += u['count']
    # when some units of a group are routed and others not, only the routed ones are used as the sample
    rt = {U[n]['grp'] for n in src if f'{W}/rt/' in src[n]}
    use = {n: s for n, s in src.items() if U[n]['grp'] not in rt or f'{W}/rt/' in s}; got = collections.Counter()
    for n in use: got[U[n]['grp']] += U[n]['count']
    A = collections.defaultdict(float); import re
    for n, dd in use.items():
        u = U[n]; g = u['grp']; k = u['count']*full[g]/got[g]; J = json.load(open(f'{dd}/{n}.jobs.json'))['jobs']; P = K.tot(open(f'{dd}/{n}_pwr.log').read()); cap = {}; A[g] += k*float(re.findall(r'Design area (\S+)', open(f'{dd}/place.log').read())[-1])
        for x in re.split(r'(?m)^Net ', open(f'{dd}/{n}_ports.txt').read())[1:]: cap[x.split('\n')[0].strip()] = max(map(float, re.search(r'Total capacitance: (\S+)', x)[1].split('-')))
        for (r, ph, f, cyc), p in zip(J, P):
            if r != '0.004': continue
            act = {}
            for l in open(f'{dd}/'+os.path.basename(f)):
                if l[0] != '#': q = l.rsplit(' ', 4); act[q[0]] = int(q[1+2*(ph-1)])
            e = R.setdefault(ph, collections.defaultdict(float)); T[ph] = cyc; e[g+'.cell'] += k*(p[0]+p[1])*1e3*cyc; e[g+'.inp'] += k*sum(.5*cap.get(x, 0)*t*V2*1e-3 for x, t in act.items() if x in cap and x != 'clk'); e['clkroot'] += k*.5*cap.get('clk', 0)*act.get('clk', 0)*V2*1e-3
            if u['grp'] == 'col': o_ = O.setdefault(ph, collections.Counter()); o_[('ext', 'ld_d')] = max(o_[('ext', 'ld_d')], 4*(C['geo'][1] if 'ld_d' in str(u['inp']) and u['mod'] == 'ms_appcol' else 1)*sum(v for y, v in act.items() if y.startswith('ld_d')))  # one bus of 4 columns, seen by every column
            for x, w, _ in u['out']: O.setdefault(ph, collections.Counter())[(g, x)] += k*sum(v for y, v in act.items() if y == x or y.startswith(x+'['))
    return R, T, O, A, sorted(n for n in use if f'{W}/rt/' not in use[n])
def frames(): F = json.load(open(f'{W}/dump/{cfg}/0.004/frames.json')); return F['frames'], (F['avg_slots']/j['mb'] if F['dec'] == 'ms' else F['avg_iter'])
def run():
    R, T, O, A, est = terms('rt'); nf, it = frames(); I = json.load(open(f'{d}/info.json')); s = '_open' if a.open else ''; wl = collections.defaultdict(float); nn = collections.Counter(); nr = collections.Counter(); sj = json.load(open(f'{d}/sta.json')) if os.path.exists(f'{d}/sta.json') else {}; SP = sj.get('sp', 225 if cfg == 'bp8d' else 362)  # E13: routed length per inserted repeater; um of wire per repeater as inserted by repair_design (bp8 / p4f4r runs)
    typ = {'bf_synd': 'synd', 'bf_slice': 'slice', 'bf_flane': 'flane', 'rdlane': 'lane', 'orlane': 'lane', 'ms_appcol': 'col', 'ms_colsel': 'col', 'ms_cnu': 'cnu', 'ms_cmem': 'cmem', 'bf_phase': 'weight'}; m = {f'm{i}': x for i, x in enumerate(I['items'])}
    for l, v in zip(open(f'{d}/pins.txt'), open(f'{d}/len{s}.txt')):
        q = l.split(); g, x = q[1].split('.')
        if g == 'ext': (x == 'ld_d' and float(v.split()[0]) > 0) and (wl.__setitem__(('ext', x), wl[('ext', x)]+float(v.split()[0])), nn.update({('ext', x): 1}), nr.update({('ext', x): float(v.split()[0])/SP})); continue
        g = typ.get(g) or 'zlane'+m['m'+q[2]]['master'].split('_')[-1]; L = float(v.split()[0])*a.wl; wl[(g, x)] += L; nn[(g, x)] += 0 if '_s' in q[0] and not q[0].endswith('_s0') else 1; nr[(g, x)] += L/SP  # branches of a split net count once
    out = {}
    bj = json.load(open(f'{d}/bus.json')); B = bj['um']  # E15: routed segments and repeaters of the final database (busrep.py) replace length / SP
    for k in list(wl): v = '.'.join(k); assert v in B or wl[k] == 0, v; wl[k] = B.get(v, 0.); nr[k] = bj['rep'].get(v, 0.)
    ck = sum(json.load(open(f"{W}/impl/{m_['unit'] if '/' in m_['unit'] else cfg+'/'+m_['unit']}/bnd.json"))['cap'].get('clk', 1) for m_ in I['items']); tree = bj['tree_fF']+ck
    if tree: tree = 1.3*tree-sum(json.load(open(f"{W}/impl/{m_['unit'] if '/' in m_['unit'] else cfg+'/'+m_['unit']}/bnd.json"))['cap'].get('clk', 1) if os.path.exists(f"{W}/impl/{m_['unit'] if '/' in m_['unit'] else cfg+'/'+m_['unit']}/bnd.json") else 1 for m_ in I['items'])  # CTS result: wire+pins of all clock nets, +30 % buffer internal energy, without the macro clock pins (counted in clkroot)
    else: tree = .175*1.35*1.3*math.sqrt(I['area']*sum(1 for x in I['items']))*.75 # Steiner tree over all macro clock pins incl. buffers, modelled
    for ph, e in R.items():
        for (g, x), t in O[ph].items():
            if (g, x) in wl and nn[(g, x)]: e[f'wire.{g}.{x}'] = .5*V2*1e-3*t/nn[(g, x)]*(wl[(g, x)]*cl+nr[(g, x)]*REP)
        e['toptree'] = tree*V2*1e-3*T[ph]; nm = 'iter' if ph == 1 else 'load'; div = nf*(it if ph == 1 else 1)
        out[nm] = sum(e.values())/div/1e3; out[nm+'_parts'] = {k: round(v/div/1e3, 4) for k, v in e.items() if v}
        out[nm+'_wire'] = sum(v for k, v in e.items() if k.startswith('wire'))/div/1e3; out[nm+'_unit'] = sum(v for k, v in e.items() if not k.startswith('wire') and k != 'toptree')/div/1e3
    e9 = json.load(open(f'{W}/res9.json')).get({'p4f4d': 'p4f4', 'bp8d': 'bp8'}.get(cfg, cfg)); n9 = e9['var']['nominal']['0.004']; g9 = sum(v for k, v in n9['parts'].items() if k.startswith('glob')); t9 = n9['parts'].get('tree', 0)+n9['parts'].get('leak', 0); w9 = e9['var']['wire0']['0.004']
    out.update(cfg=cfg, tag=a.tag, open=a.open, floorplan_mm2=I['area']/1e6, cell_mm2=sum(A.values())/1e6, wire_m={f'{g}.{x}': round(v/1e6, 3) for (g, x), v in wl.items()}, est_units=est, e9b_iter=n9['iter'], e9b_load=n9['load'], e9b_wire=g9, e9b_tree_leak=t9, e9b_unit=n9['iter']-g9-t9, ratio_iter=out['iter']/n9['iter'], ratio_load=out['load']/n9['load'], ratio_unit=out['iter_unit']/(n9['iter']-g9-t9), ratio_wire=out['iter_wire']/g9)
    return out
if __name__ == '__main__':
    o = run(); json.dump(o, open(f"{d}/energy{'_open' if a.open else ''}.json", 'w')); print(json.dumps(o) if a.json else json.dumps({k: v if not isinstance(v, float) else round(v, 4) for k, v in o.items()}, indent=1))
