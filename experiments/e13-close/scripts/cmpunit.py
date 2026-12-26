#!/usr/bin/env python3
"""cmpunit.py WORK [OUT.csv]: unit by unit, routed (E11) against the placement estimate of E9b. Energy in fJ per clock cycle of the recorded decoding phase."""
import sys, os, re, json, csv, collections
from units import *; from collect import tot
W = os.path.abspath(sys.argv[1]); V = .7
def one(base, cfg, b, n, u, ph=1):
    d = f'{base}/{cfg}/{b}'; J = json.load(open(f'{d}/{n}.jobs.json'))['jobs']; P = tot(open(f'{d}/{n}_pwr.log').read()); cap = {}
    for x in re.split(r'(?m)^Net ', open(f'{d}/{n}_ports.txt').read())[1:]: cap[x.split('\n')[0].strip()] = max(map(float, re.search(r'Total capacitance: (\S+)', x)[1].split('-')))
    for (r, p, f, cyc), q in zip(J, P):
        if p != ph: continue
        act = {}; f = f'{d}/'+os.path.basename(f)
        for l in open(f):
            if l[0] != '#': z = l.rsplit(' ', 4); act[z[0]] = int(z[1+2*(ph-1)])
        inp = sum(.5*cap.get(x, 0)*t*V*V for x, t in act.items() if x in cap and x != 'clk')/cyc; ck = .5*cap.get('clk', 0)*act.get('clk', 0)*V*V/cyc
        return dict(cell=(q[0]+q[1])*1e6, int=q[0]*1e6, sw=q[1]*1e6, inp=inp, clkroot=ck, tot=(q[0]+q[1])*1e6+inp+ck)
rows = []
for cfg in ('bp8', 'p4f4', 'p4', 'p4f4r', 'p4f4q', 'p4r'):
    if not os.path.isdir(f'{W}/rt/{cfg}'): continue
    U = units(CFG[cfg], W)[0]
    for n, u in U.items():
        b = u.get('same', n); ref = f'{W}/../e9b/impl/asap7' if os.path.exists(f'{W}/../e9b/impl/asap7/{cfg}/{b}/{n}.jobs.json') else f'{W}/impl/asap7'
        if not os.path.exists(f'{W}/rt/{cfg}/{b}/{n}.jobs.json'): continue
        r = one(f'{W}/rt', cfg, b, n, u); e = one(ref, cfg, b, n, u) if os.path.exists(f'{ref}/{cfg}/{b}/{n}.jobs.json') else None
        ds = lambda f: float(re.findall(r'Design area (\S+)', open(f).read())[-1]) if os.path.exists(f) else ''; rl = open(f'{W}/rt/{cfg}/{b}/place.log').read(); A1 = float(re.findall(r'Design area (\S+)', rl)[-1]); ws = re.findall(r'worst slack (\S+)', rl)
        rows.append(dict(cfg=cfg, unit=n, count=round(u['count'], 1), area_e9b=ds(f'{ref}/{cfg}/{b}/place.log'), area_routed=A1, e9b_fJ=round(e['tot'], 1) if e else '', routed_fJ=round(r['tot'], 1), ratio=round(r['tot']/e['tot'], 3) if e else '', int_ratio=round(r['int']/e['int'], 3) if e else '', sw_ratio=round(r['sw']/e['sw'], 3) if e else '', inp_ratio=round(r['inp']/e['inp'], 3) if e and e['inp'] else '', clk_ratio=round(r['clkroot']/e['clkroot'], 3) if e and e['clkroot'] else '', setup_ps=ws[0], hold_ps=ws[1]))
w = csv.DictWriter(open(sys.argv[2], 'w', newline='') if len(sys.argv) > 2 else sys.stdout, rows[0].keys()); w.writeheader(); w.writerows(rows)
