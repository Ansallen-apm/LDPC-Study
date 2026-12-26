#!/usr/bin/env python3
"""genconn.py WORK CONFIG [--check]: macro-level connectivity of a min-sum decoder (same top.json format as topsyn.py, without control cells), built from the
schedule tables with the index formulas of ms_top.sv. Used where yosys does not get through the top level in reasonable time (one cycle per layer).
--check: compare all macro-to-macro nets, bit by bit, with the elaborated RTL of topsyn.py for the same configuration."""
import sys, re, json, os, collections, math
from units import *
W_, cfg = os.path.abspath(sys.argv[1]), sys.argv[2]; C = CFG[cfg]; G = open(f'{W_}/gen/{tab(C)}.svh').read(); QP = C['QP']; QM = C['QM']; CS = C.get('CSEL', 0)
I = lambda n: int(re.search(rf'localparam int {n} = (\d+);', G)[1])
def tb(n, w): m = re.search(rf"localparam logic \[(\d+):0\] {n} = \d+'h([0-9a-f]+);", G); k = (int(m[1])+1)//w; v = int(m[2], 16); return [(v >> (i*w)) & ((1 << w)-1) for i in range(k)]
Z, NB, W, FO, NS, CN, PC, NP, CX = (I(x) for x in ('Z', 'NB', 'W', 'FO', 'NS', 'CN', 'PC', 'NP', 'CX')); assert NP == 1 and CX == 1; ZF = Z//FO; WT = W; RW = W+2*(QM-1)+clog2(W); WC = NS*FO
LN, LL, KN, KL = tb('MS_LANE_N', 8), tb('MS_LANE_L', 16), tb('MS_COLU_N', 8), tb('MS_COLU_L', 16); pos = lambda k, c: next(n for n in range(LN[k]) if LL[k*CN+n] == c); nx = [2]
def new(n): r = list(range(nx[0], nx[0]+n)); nx[0] += n; return r
clk = new(1); en = new(1); lane = new(WT*ZF*QP); wl = new(W*ZF*QP); cl = lambda k, z: [wl[(k*ZF+z)*QP+b] for b in range(QP)]; cells = {}
def cell(n, t, par, **p): cells[n] = dict(type=t, parameters={k: format(v, '032b') for k, v in par.items()}, port_directions={k: 'output' if k in ('q', 'l', 'wr', 'clean', 'rd') and not (t == 'ms_cnu' and k == 'rd') else 'input' for k in p}, connections=p)
cq = new(FO*NB*ZF*QP) if not CS else None; cs = {}; ldd = new(PC*Z*QP); ldc = [None]*NB; lg = {}; w4 = new(FO)
for k in range(WT): sh = new(clog2(ZF)); cells[f'_{k}'] = sh
sh = [cells.pop(f'_{k}') for k in range(WT)]
if CS:
    for c in range(NB):
        for n in range(KN[c]): cs[(KL[c*CN+n], c)] = new(ZF*QP)
for k in range(WT):
    if CS: cell(f'g_lane[{k}].g_or.u', 'orlane', dict(Z=ZF, B=QP, N=LN[k]), clk=clk, en=en, d=[b for n in range(LN[k]) for b in cs[(k, LL[k*CN+n])]], sh=sh[k], q=lane[k*ZF*QP:(k+1)*ZF*QP])
    else: cell(f'g_lane[{k}].g_sl.u', 'rdlane', dict(Z=ZF, B=QP, N=LN[k]*FO), clk=clk, en=en, d=[b for n in range(LN[k]) for f in range(FO) for b in cq[(LL[k*CN+n]*FO+f)*ZF*QP:(LL[k*CN+n]*FO+f+1)*ZF*QP]], sel=new(LN[k]*FO), sh=sh[k], q=lane[k*ZF*QP:(k+1)*ZF*QP])
ct = {x: new(n) for x, n in dict(v2=1, first2=1, used=W, v3=1, used4=W, v4=1, ds=W, rsel=WC, wsel=WC, wc=1, rsl=NB).items()}
for z in range(ZF):
    rd, wr = new(RW), new(RW); g = f'g_np[0].g_cnu[{z}].'
    cell(g+'u_m', 'ms_cmem', dict(MB=WC, RW=RW), clk=clk, we=ct['v4'], wsel=ct['wsel'], wd=wr, re=ct['v2'], rsel=ct['rsel'], rd=rd)
    cell(g+'u', 'ms_cnu', dict(W=W), clk=clk, v2=ct['v2'], first2=ct['first2'], rd=rd, used=ct['used'], p=[lane[(k*ZF+z)*QP+b] for k in range(W) for b in range(QP)], v3=ct['v3'], used4=ct['used4'], v4=ct['v4'], ds=ct['ds'], wr=wr, l=[b for k in range(W) for b in cl(k, z)], clean=new(1))
for c in range(NB):
    N = KN[c]; ks = [KL[c*CN+n] for n in range(N)]; wd = [b for k in ks for b in wl[k*ZF*QP:(k+1)*ZF*QP]]; D = ldd[(c%PC)*Z*QP:(c%PC+1)*Z*QP]; ld = lg.setdefault(c//PC, new(1))
    F = lambda f: [D[(i*FO+f)*QP+b] for i in range(ZF) for b in range(QP)]
    if CS: cell(f'g_col[{c}].g_cs.u', 'ms_colsel', dict(ZF=ZF, QP=QP, N=N, FO=FO), clk=clk, ld=ld, ld_d=[b for f in range(FO) for b in F(f)], we=new(N*FO), wd=wd, sel=new(N*FO), q=[b for k in ks for b in cs[(k, c)]])
    else:
        for f in range(FO): cell(f'g_col[{c}].g_f[{f}].u', 'ms_appcol', dict(Z=ZF, QP=QP, N=N, C=1), clk=clk, ld=ld, ld_d=F(f), we=new(N), wc=ct['wc'], wd=wd, rsel=[ct['rsl'][c]], q=cq[(c*FO+f)*ZF*QP:(c*FO+f+1)*ZF*QP])
def nets(cs_):
    n = collections.defaultdict(set)
    for name, c in cs_.items():
        if c['type'].endswith('_R'): continue
        for p, bs in c['connections'].items():
            if p in ('y', 'm', 'clk', 'obs', 'app'): continue
            for j, b in enumerate(bs):
                if isinstance(b, int): n[b].add((name, p, j))
    drv = {(n_, p) for n_, c in cs_.items() for p, d in c.get('port_directions', {}).items() if d == 'output'}
    return {frozenset(s) for s in n.values() if len({x[0] for x in s}) > 1 and any((x[0], x[1]) in drv for x in s)}, {frozenset(s) for s in n.values() if any(x[1] == 'ld_d' for x in s)}
if '--check' in sys.argv:
    R = json.load(open(f'{W_}/top/{cfg}/top.json'))['modules']['top']['cells']; norm = lambda n: re.sub(r'(g_lane.\d+.)\.u$', r'\1.g_sl.u', n)
    a, b = nets(cells), nets({norm(k): v for k, v in R.items()}); print(cfg, 'macro-to-macro nets', len(a[0]), len(b[0]), 'equal', a[0] == b[0], '| load nets', len(a[1]), len(b[1]), 'equal', a[1] == b[1], '| macros', len(cells), sum(not c['type'].endswith('_R') for c in R.values()))
    if a[0] != b[0]: print(list(a[0]-b[0])[:2], list(b[0]-a[0])[:2])
else:
    d = f'{W_}/top/{cfg}'; os.makedirs(d, exist_ok=True); drv = {b for c in cells.values() for p, q in c['port_directions'].items() if q == 'output' for b in c['connections'][p]}; used = sorted({b for c in cells.values() for q in c['connections'].values() for b in q}-drv-set(clk))
    json.dump(dict(modules=dict(top=dict(ports=dict(clk=dict(direction='input', bits=clk), ctl=dict(direction='input', bits=used)), cells=cells))), open(f'{d}/top.json', 'w')); print(cfg, len(cells), 'macros', len(used), 'control and load bits as ports')
