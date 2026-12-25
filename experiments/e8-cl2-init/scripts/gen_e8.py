#!/usr/bin/env python3
"""gen_e8.py CODE BASE.svh OUTDIR: adds the constant-shift tables to an E6 table file.
 C4_b.svh : E6 tables unchanged, no constant lane.   C4_z.svh : one constant lane per column slot (plus one for the single degree-5 column).
For C4_z the bits of every block column are relabelled by a rotation (offs.txt) that makes the shift of the edge on the constant lane 0.
This is the same code with its positions renamed; C4z.txt is the relabelled base matrix (needed by the encoder and the min-sum tables)."""
import sys, re, json, numpy as np
from scipy.optimize import linear_sum_assignment as lsa
code, base, out = sys.argv[1:4]; v = list(map(int, open(code).read().split())); mb, nb, Z = v[:3]; B = np.array(v[3:3+mb*nb]).reshape(mb, nb); pc = 4
J = json.load(open(base.replace('.svh', '.json'))); G, NE, dv = J['G'], J['NE'], J['dv_slot']; T = open(base).read(); rng = np.random.default_rng(3)
def pk(x, w): return f"logic [{len(x)*w-1}:0] %s = {len(x)*w}'h{sum((int(y) & ((1 << w)-1)) << (i*w) for i, y in enumerate(x)):x};"
flat = lambda t: [y for r in t for y in r]
def emit(name, repl, fix, fsh, js):
    t = T
    for k, (x, w) in repl.items(): t, n = re.subn(rf'(?m)^localparam logic \[\d+:0\] {k} = .*$', 'localparam '+pk(x, w) % k, t); assert n == 1, k
    t += 'localparam '+pk(fix, 1) % 'BF_FIX' + '\nlocalparam '+pk(fsh, 16) % 'BF_FSH' + '\n'
    open(f'{out}/{name}.svh', 'w').write(t); json.dump(dict(J, **js, bf_fix=fix), open(f'{out}/{name}.json', 'w'), default=int)
def table(k, w): x = int(re.search(rf"localparam logic \[\d+:0\] {k} = \d+'h([0-9a-f]+);", T)[1], 16); return [x >> (i*w) & ((1 << w)-1) for i in range(NE*8 if k == 'BF_LANE_L' else NE)]
tl, tn = table('BF_LANE_L', 16), table('BF_LANE_N', 8); emit('C4_b', {}, [0]*NE, [0]*NE, dict(bf_el=[tl[e*8:e*8+tn[e]] for e in range(NE)]))
def assign(jobs, nl):
    best = None
    for _ in range(200):
        use = np.zeros((nl, mb), int); cur = [None]*len(jobs)
        for sweep in range(10):
            for j in rng.permutation(len(jobs)):
                if cur[j] is not None:
                    for l, i in enumerate(cur[j]): use[l, i] -= 1
                load = (use > 0).sum(1); C = np.array([[0 if use[l, i] else 1+.05*load[l] for i in jobs[j]] for l in range(nl)])+1e-4*rng.random((nl, len(jobs[j])))
                L, I = lsa(C); row = [jobs[j][i] for i in I]; cur[j] = row
                for l, i in enumerate(row): use[l, i] += 1
        n = (use > 0).sum()
        if best is None or n < best[0]: best = (n, [r[:] for r in cur])
    return best
bl = [[-1]*NE for _ in range(G)]; e0 = 0; off = [0]*nb; fix = []
for p in range(pc):
    cs = list(range(p, nb, pc)); R = [[r for r in range(mb) if B[r, c] >= 0] for c in cs]; extra = {}
    for g, r in enumerate(R):       # only four shared lanes; the fifth edge of a degree-5 column gets a lane of its own
        if len(r) > 4: extra[g] = None
    best = None
    for k in (range(5) if extra else [None]):
        jobs = [[x for i, x in enumerate(r) if not (len(r) > 4 and i == k)] for r in R]; n, cur = assign(jobs, 4)
        if best is None or n < best[0]: best = (n, cur, k)
    n, cur, k = best; cnt = [len({c[l] for c in cur}) for l in range(4)]; order = sorted(range(4), key=lambda l: -cnt[l])  # constant lane = the one with most layers
    for g, c in enumerate(cs):
        for i, l in enumerate(order): bl[g][e0+i] = cur[g][l]
        off[c] = int(B[cur[g][order[0]], c])
        if len(R[g]) > 4: bl[g][e0+4] = R[g][k]
    fix += [1, 0, 0, 0]+[1]*(dv[p]-4); e0 += dv[p]
N = np.where(B >= 0, (B-np.array(off)) % Z, -1); bs = [[int(N[r, g*pc+[p for p in range(pc) for _ in range(dv[p])][e]]) if (r := bl[g][e]) >= 0 else 0 for e in range(NE)] for g in range(G)]
fsh = [next(bs[g][e] for g in range(G) if bl[g][e] >= 0) if fix[e] else 0 for e in range(NE)]
assert all(bs[g][e] == fsh[e] for e in range(NE) if fix[e] for g in range(G) if bl[g][e] >= 0)
assert sorted((bl[g][e], g*pc+[p for p in range(pc) for _ in range(dv[p])][e], bs[g][e]) for g in range(G) for e in range(NE) if bl[g][e] >= 0) == sorted((r, c, N[r, c]) for r in range(mb) for c in range(nb) if N[r, c] >= 0)
el = [sorted({bl[g][e] for g in range(G)}-{-1}) for e in range(NE)]; le = [[e for e in range(NE) if r in el[e]] for r in range(mb)]
conn = lambda x: ([len(a) for a in x], [y for a in x for y in (a+[-1]*8)[:8]]); assert max(map(len, el+le)) <= 8
(ln, lt), (rn, rt) = conn(el), conn(le)
emit('C4_z', dict(BF_LAY=(flat(bl), 16), BF_SH=(flat(bs), 16), BF_LANE_N=(ln, 8), BF_LANE_L=(lt, 16), BF_LAYR_N=(rn, 8), BF_LAYR_L=(rt, 16)), fix, fsh, dict(bf_lane_inputs=ln, bf_layer_lanes=rn, bf_el=el))
open(f'{out}/offs.txt', 'w').write(' '.join(map(str, off))+'\n'); open(f'{out}/C4z.txt', 'w').write(f'{mb} {nb} {Z}\n'+'\n'.join(' '.join(map(str, r)) for r in N)+'\n')
print('lane inputs', ln, 'sum', sum(ln), 'was', sum(J['bf_lane_inputs']), '| layer lanes', rn, '| fixed', fix, fsh)
