#!/usr/bin/env python3
"""gen_ort.py P20z.txt : parameter MS_ORT for ms_top, entry [column*NS + s] = (Z - shift of the layer that wrote the column last) mod Z when decoding stopped after layer s
(at least NS layers done). A min-sum column is stored in the rotation of its last layer; the read-out rotates it back by this amount."""
import sys
v = list(map(int, open(sys.argv[1]).read().split())); mb, nb, Z = v[:3]; H = [v[3+r*nb:3+(r+1)*nb] for r in range(mb)]; o = []
for c in range(nb):
    for s in range(mb): o.append((-next(H[(s-k) % mb][c] for k in range(mb) if H[(s-k) % mb][c] >= 0)) % Z)
print(f"parameter logic [{len(o)*8-1}:0] MS_ORT = {len(o)*8}'h{sum(x << (8*i) for i, x in enumerate(o)):x},")
