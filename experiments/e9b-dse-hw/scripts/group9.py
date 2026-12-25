#!/usr/bin/env python3
"""group9.py perf8.jsonl... : RBER at FER 1e-2 (log-linear interpolation; Clopper-Pearson interval carried through) and mean iterations for every
columns-per-cycle setting and LUT, against the 4-column setting with the same kind of LUT."""
import sys, json, math
from scipy.stats import beta
D = {}
for f in sys.argv[1:]:
    for l in open(f): x = json.loads(l); r = x['r']; D.setdefault((x['lut'], x['pc']), {})[r['rber']] = r
def at(q, side):
    P = []
    for p in sorted(q):
        e, n = q[p]['ferr'], q[p]['frames']; v = {'mid': e/n, 'lo': beta.ppf(.025, e, n-e+1) if e else 0, 'hi': beta.ppf(.975, e+1, n-e)}[side]
        if e >= 5: P.append((p, math.log(v)))
    for (a, x), (b, y) in zip(P, P[1:]):
        if x <= math.log(.01) <= y: return a+(b-a)*(math.log(.01)-x)/(y-x)
    return float('nan')
R = {}
for k, q in sorted(D.items()):
    R[k] = [at(q, s) for s in ('mid', 'hi', 'lo')]; b = D.get((k[0], 4))
    print(k, 'RBER@1e-2 %.4f%% [%.4f, %.4f]' % tuple(100*v for v in R[k]), {p: (f"{r['ferr']}/{r['frames']}", r['avgit'], f"grp {r['avggrp']}", f"{r['avgit']/b[p]['avgit']-1:+.1%}" if b and p in b else '') for p, r in sorted(q.items())})
for k in R:
    if (k[0], 4) in R: print(k, 'relative RBER change against 4 columns %.2f%%' % (100*(R[k][0]/R[(k[0], 4)][0]-1)))
