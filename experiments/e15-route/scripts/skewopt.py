#!/usr/bin/env python3
"""skewopt.py INFO.json PATHS CHAINS.json OUT.tcl: useful skew for the macros that have a delay chain in front of the clock pin (E14, called by topsta.py inside the tool run).
PATHS: "slack start end" per endpoint. Linear program: raise the smallest slack t over all macro pairs, slack + d(end) - d(start) >= t (t/2 for paths that use the falling edge
of bf_flane), then the smallest total delay. The delays are realised with three exchangeable cells per chain (HB1..HB4, BUFx4f)."""
import sys, json, re, itertools, os, numpy as np
from scipy.optimize import linprog
I = json.load(open(sys.argv[1]))['items']; ch = json.load(open(sys.argv[3])); D = {'BUFx4f': 14., 'HB1xp67': 22., 'HB2xp67': 33., 'HB3xp67': 46., 'HB4xp67': 57.}
opt = sorted({tuple(sorted(c)) for c in itertools.product(D, repeat=3)}, key=lambda c: sum(D[k] for k in c)); val = np.array([sum(D[k] for k in c) for c in opt]); M = sorted(map(int, ch)); ix = {m: k for k, m in enumerate(M)}; cur = np.array([sum(D[k] for k in ch[str(m)]) for m in M]); n = len(M); S = {}
def mac(p): m = re.match(r'm(\d+)/(\w+)', p); return (int(m[1]), m[2]) if m else (-1, '')
for l in open(sys.argv[2]):
    q = l.split()
    if len(q) != 3: continue
    (i, pi), (j, pj) = mac(q[1]), mac(q[2]); half = (i >= 0 and I[i]['type'] == 'bf_flane') or (j >= 0 and I[j]['type'] == 'bf_flane' and pj == 'en'); k = (i if i in ix else -1, j if j in ix else -1, half); S[k] = min(S.get(k, 1e9), float(q[0]))
A = []; b = []
for (i, j, h), s in S.items():
    if s > 400 or (i < 0 and j < 0): continue  # E15: paths without a movable end must not limit the others
    r = np.zeros(n+1); r[n] = .5 if h else 1.
    if j >= 0: r[ix[j]] -= 1
    if i >= 0: r[ix[i]] += 1
    c = s-(cur[ix[j]] if j >= 0 else 0)+(cur[ix[i]] if i >= 0 else 0); A.append(r); b.append(c)
A = np.array(A); b = np.array(b); lo, hi = val[0], val[-1]; bd = [(lo, hi)]*n; r = linprog(np.r_[np.zeros(n), -1.], A_ub=A, b_ub=b, bounds=bd+[(-500, 45)]); t = r.x[n]; before = min(s*(2 if h else 1) for (i, j, h), s in S.items())
r2 = linprog(np.r_[np.ones(n), 0.], A_ub=A, b_ub=b, bounds=bd+[(t-2, t-2)]); d = (r2.x if r2.status == 0 else r.x)[:n]; new = {str(m): list(opt[int(np.argmin(np.abs(val-d[ix[m]])))]) for m in M}; dd = np.array([sum(D[k] for k in new[str(m)]) for m in M]); after = min((b-A[:, :n]@dd)/A[:, n])
with open(sys.argv[4], 'w') as f:
    for m in M:
        for k, (x, y) in enumerate(zip(ch[str(m)], new[str(m)])):
            if x != y: f.write(f'replace_cell skb{m}_{k} {y}_ASAP7_75t_R\n')
json.dump(new, open(sys.argv[3], 'w')); ty = {}
for m in M: ty.setdefault(I[m]['type'], []).append(dd[ix[m]])
w = sorted(((x/A[k, n], [q for q in S if S[q] <= 400 and (q[0] >= 0 or q[1] >= 0)][k]) for k, x in enumerate(b-A[:, :n]@dd)), key=lambda x: x[0])[:4]
print(f'SKEWOPT worst {before:.1f} -> LP {t:.1f} -> cells {after:.1f}', {k: (min(v), max(v)) for k, v in ty.items()}, 'tightest', [(round(x), *(I[q[k]]['type']+str(q[k]) if q[k] >= 0 else 'fixed' for k in (0, 1)), q[2]) for x, q in w])
