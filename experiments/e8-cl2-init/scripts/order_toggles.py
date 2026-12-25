#!/usr/bin/env python3
"""order_toggles.py CODE POOL : settled toggles of the 4096 partial-syndrome bits during loading, for several column-group orders (random
codeword + BSC errors), against the all-zero codeword. Shows whether a load order can keep the partial syndromes quiet."""
import sys, struct, numpy as np
v = list(map(int, open(sys.argv[1]).read().split())); mb, nb, Z = v[:3]; B = np.array(v[3:3+mb*nb]).reshape(mb, nb); N = nb*Z; rng = np.random.default_rng(5)
f = open(sys.argv[2], 'rb'); f.read(4); pool = [np.frombuffer(f.read(N), np.uint8) for _ in range(8)]
def contrib(y): # per column: change of the syndrome (mb,Z)
    y = y.reshape(nb, Z); D = np.zeros((nb, mb, Z), np.uint8)
    for r in range(mb):
        for c in range(nb):
            if B[r, c] >= 0: D[c, r] = np.roll(y[c], -B[r, c])
    return D
def tog(D, groups): return sum(int(np.bitwise_xor.reduce(D[g], 0).sum()) for g in groups)
nat = [list(range(g, min(nb, g+4))) for g in range(0, nb, 4)]; slots = sum(len({r for c in g for r in range(mb) if B[r, c] >= 0}) for g in nat)*Z
res = {k: [] for k in ('E6 order', 'random regrouping, best of 200', 'one column per cycle', 'lower bound: one write per bit', 'E6 order, all-zero codeword')}
for p in pool:
    y = p ^ (rng.random(N) < .004); D = contrib(y); res['E6 order'].append(tog(D, nat)); best = 1 << 60
    for _ in range(200): q = rng.permutation(nb); best = min(best, tog(D, [q[i:i+4] for i in range(0, nb, 4)]))
    res['random regrouping, best of 200'].append(best); res['one column per cycle'].append(tog(D, [[c] for c in range(nb)])); res['lower bound: one write per bit'].append(int(np.bitwise_xor.reduce(D, 0).sum()))
    res['E6 order, all-zero codeword'].append(tog(contrib((y ^ p)), nat))
print('syndrome bit writes per frame (E6 order)', slots)
for k, x in res.items(): print(f'{k:36s} toggles/frame {np.mean(x):8.0f}  relative {np.mean(x)/np.mean(res["E6 order"]):.3f}')
