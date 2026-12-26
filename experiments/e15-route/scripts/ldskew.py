#!/usr/bin/env python3
"""ldskew.py INFO.json BASE OUT.tcl [CELLS] [TYPE.PORT]: E15, p4f4d. The registers of the load data launch directly into macros nearby, so about 2,000 paths need hold cells in the crowded
centre. Instead the clock of these registers is delayed: per leaf clock net the registers that (through inverters and buffers) drive only TYPE.PORT get an own chain CELLS behind the leaf buffer."""
import sys, os, re, json, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import segroute as G
I = json.load(open(sys.argv[1]))['items']; N = G.load(sys.argv[2]+'.nets'); CE = (sys.argv[4] if len(sys.argv) > 4 else 'HB4xp67,HB4xp67,BUFx8').split(','); tp = sys.argv[5] if len(sys.argv) > 5 else 'ms_colsel.ld_d'
fo = {}; leaf = {}; q = collections.defaultdict(list)
for n, ck, T in N:
    q[T[0][0]].append(n); fo[n] = T[1:]
    for t in T[1:]:
        if t[1] == 'CLK' and t[5].startswith('DFF'): leaf[t[0]] = (n, t)
def only(n, d=0):
    """1 when all sinks are TYPE.PORT, looking through inverters and buffers; the hold path back into the own input multiplexer is ignored"""
    hit = False
    for t in fo[n]:
        m = re.match(r'm(\d+)$', t[0])
        if m: hit |= f"{I[int(m[1])]['type']}.{t[1].split('[')[0]}" == tp
        elif t[5].startswith(('INV', 'BUF', 'HB')) and d < 40: hit |= any(only(x, d+1) for x in q[t[0]])
    return hit
g = collections.defaultdict(list)
for f, (c, t) in leaf.items():
    if any(only(x) for x in q[f]): g[c].append(t)
k = 9000; nf = 0
with open(sys.argv[3], 'w') as o:
    o.write('set b [[[ord::get_db] getChip] getBlock]\n')
    for c, S in sorted(g.items()):
        for a in range(0, len(S), 16):
            s = S[a:a+16]; x = sum(t[3] for t in s)/len(s); y = sum(t[4] for t in s)/len(s); p = f'[$b findNet {{{c}}}]'
            for i, m in enumerate(CE): o.write(f'set i [odb::dbInst_create $b [[ord::get_db] findMaster {m}_ASAP7_75t_R] skb{k}_{i}]; $i setLocation {round(x*1000)} {round(y*1000)}; $i setPlacementStatus PLACED; set n [odb::dbNet_create $b sk{k}_{i}]; $n setSigType CLOCK; [$i findITerm A] connect {p}; [$i findITerm Y] connect $n\n'); p = f'[$b findNet sk{k}_{i}]'
            for t in s: o.write(f'set z [[$b findInst {{{t[0]}}}] findITerm CLK]; $z disconnect; $z connect $n\n')
            k += 1; nf += len(s)
print('LDSKEW registers', nf, 'of', len(leaf), 'groups', k-9000, 'leaf nets', len(g))
