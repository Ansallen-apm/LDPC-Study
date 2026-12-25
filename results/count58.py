"""Independent count of (5,8) trapping sets (dv=4, girth 8): each is a K(2,3) in the variable-node graph. Usage: count58.py CODE..."""
import sys
from collections import defaultdict
from itertools import combinations
def count(f):
    t = list(map(int, open(f).read().split())); mb, nb, Z = t[:3]; H = [t[3+r*nb:3+(r+1)*nb] for r in range(mb)]
    col = [[(r, H[r][c] % Z) for r in range(mb) if H[r][c] >= 0] for c in range(nb)]; row = [[(c, H[r][c] % Z) for c in range(nb) if H[r][c] >= 0] for r in range(mb)]
    def nb_of(c, z):  # (check, neighbour) pairs of bit z in column c
        for r, s in col[c]:
            k = (z-s) % Z
            for c2, s2 in row[r]:
                if c2 != c: yield (r, k), (c2, (k+s2) % Z)
    tot = 0; bad = 0
    for c in range(nb):
        if len(col[c]) != 4: continue
        P = defaultdict(list); N = {}
        for k, w in nb_of(c, 0): bad += w in N; N[w] = k                       # repeated neighbour = 4-cycle
        for w, k in N.items():
            if len(col[w[0]]) != 4: continue
            for k2, v in nb_of(*w):
                if k2 != k and v != (c, 0) and len(col[v[0]]) == 4: P[v].append((k, k2)); bad += v in N   # 6-cycle
        for v, L in P.items():
            for x in combinations(L, 3):
                if len({a for a, _ in x}) == 3 and len({b for _, b in x}) == 3: tot += 1
    return tot/2, bad
for f in sys.argv[1:]: print(f.split('/')[-1], '(5,8) orbits (all weight-4)=%.1f  4/6-cycle hits=%d' % count(f))
