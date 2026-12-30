#!/usr/bin/env python3
"""gen_pool.py P20z.txt OUT : 64 random codewords (int rank, then one byte per bit) for the test benches, encoded with enc_pkg.svh's formula by solving again in software."""
import sys, random, importlib.util, io, contextlib, os
code, out = sys.argv[1:3]; v = list(map(int, open(code).read().split())); mb, nb, Z = v[:3]; H = [v[3+r*nb:3+(r+1)*nb] for r in range(mb)]; K = nb-mb; M = (1 << Z)-1
rot = lambda a, s: ((a << (s % Z)) | (a >> (Z-s % Z))) & M if s % Z else a
t = open(os.path.dirname(os.path.abspath(code))+'/enc_pkg.svh').read(); g = lambda n: sum(int(y.split("'h")[1], 16) << (mb*Z*i) for i, y in enumerate(reversed(t.split(n+' = ')[1].split(';')[0].strip('{}').split(','))))
Bv, Qv = g('ENC_B'), g('ENC_Q'); B = [[Bv >> ((c*mb+j)*Z) & M for j in range(mb)] for c in range(mb)]; Q = [Qv >> (c*Z) & M for c in range(mb)]
def mul(a, b):
    r = 0
    while b: l = b & -b; r ^= rot(a, l.bit_length()-1); b ^= l
    return r
R = random.Random(20261230)
with open(out, 'wb') as f:
    f.write((5119).to_bytes(4, 'little'))
    for n in range(64):
        u = [R.getrandbits(Z) for _ in range(K)]; s = [0]*mb
        for r in range(mb):
            for c in range(K):
                if H[r][c] >= 0: s[r] ^= rot(u[c], -H[r][c])
        x = 0
        for y in s: x ^= y
        q = c0 = 0
        for i in range(Z): c0 ^= x >> i & 1; q |= c0 << i
        p = []
        for c in range(mb):
            a = mul(Q[c], q)
            for j in range(mb): a ^= mul(B[c][j], s[j])
            p.append(a)
        for r in range(mb):
            a = s[r]
            for c in range(mb):
                if H[r][K+c] >= 0: a ^= rot(p[c], -H[r][K+c])
            assert a == 0
        f.write(bytes(int(w >> i & 1) for w in u+p for i in range(Z)))
