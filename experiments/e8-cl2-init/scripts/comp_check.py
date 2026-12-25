#!/usr/bin/env python3
"""comp_check.py WORK : one syndrome layer synthesised together with its 7 write lanes, against the sum of the separately simulated units
(0.4%, mW = pJ/cycle; unit cells only, no inter-unit wires). A ratio near 1 means no glitch energy is lost at the unit boundaries."""
import sys, re, json
W = sys.argv[1]; P = lambda f: [float(x) * 1e3 for x in re.findall(r'^Total\s+\S+\s+\S+\s+\S+\s+(\S+)\s+100', open(f).read(), re.M)]
def job(c, n, ph): d = f'{W}/impl/asap7/{c}'; import glob; p = glob.glob(f'{d}/*/{n}.jobs.json')[0]; J = json.load(open(p))['jobs']; return P(p.replace('.jobs.json', '_pwr.log'))[[i for i, x in enumerate(J) if x[0] == '0.004' and x[1] == ph][0]]
for c, b, es, r in (('cmp0', 'bf0', (1, 6, 11, 15), (5, 10)), ('cmpg', 'bf_g', (1, 6, 11, 15), (5, 10)), ('cmpd', 'bf_d', (2, 6, 11, 14), (1, 11))):
    for ph in (2, 1):
        a = job(c, 'path_sy', ph); s = 7*sum(job(b, f'bf_flane{e}', ph) for e in es)/len(es); y = sum(job(b, f'bf_synd{x}', ph) for x in r)/len(r); print(b, {1: 'decode', 2: 'init'}[ph], f'together {a:.2f}  lanes {s:.2f} + layer {y:.2f} = {s+y:.2f}  ratio {a/(s+y):.3f}')
