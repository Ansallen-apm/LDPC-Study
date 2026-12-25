"""Sampled units of each decoder: module, parameters, ports, how many copies the full Z=256 decoder has, and the RTL expression that
is written to the activity trace. Used by gen_dump.py (RTL side) and flow.py (gate side)."""
import json, math
def clog2(n): return max(1, math.ceil(math.log2(n)))
# check-node output tables: thresholds on |Q| and |R| per index; None is the E6 scaling NUM/16
TABLES = {'u8': ([1, 3, 4, 5, 6, 7, 11], [0, 1, 2, 3, 3, 4, 5, 8]),  # as given to ldpcsim
          'u8m': ([1, 3, 4, 6, 7, 11], [0, 1, 2, 3, 4, 5, 8])}       # same function; |Q| = 4 and 5 share an index
def tabpar(cfg):
    t = TABLES.get(cfg.get('TAB')); q = {k: cfg[k] for k in ('PTREE', 'TREE', 'PIPE_X') if k in cfg}
    if not t: return dict(NT=0, **q)
    th, rc = t; pk = lambda x, w: sum(v << (w*i) for i, v in enumerate(x)); rc = rc+[rc[-1]]*(8-len(rc))
    return dict(NT=len(th), RB=max(rc).bit_length(), THR=f"40'h{pk(th, 5):x}", REC=f"32'h{pk(rc, 4):x}", **q)
def ms_units(j, cfg):
    Z, W, MB, QP, QM = j['Z'], j['W'], j['mb'], cfg['QP'], cfg['QM']; SW = clog2(Z); B = Z*QP; U = {}
    pp, pq, pm = cfg['PIPE']; ni, no = j['ms_lane_inputs'], j['ms_col_lanes']
    six = sorted(range(W), key=lambda k: (abs(ni[k]-sum(ni)/W), k)); lanes = cfg.get('lanes', sorted(six[:2]))  # two lanes with the average number of sources
    for k in lanes:
        N = ni[k]
        U[f'ms_lane{k}'] = dict(grp='lane', mod='rdlane', count=W/len(lanes), par=dict(Z=Z, B=QP, N=N, REG=pp), ucg='en' if pp else None, scale_z=Z,
            inp=[('en', 1, 'v1'), ('d', N*B, f'g_lane[{k}].di'), ('sel', N, f'sel[{k*8} +: {N}]'), ('sh', SW, f'sh[{k*SW} +: {SW}]')], out=[('q', B, f'lane[{k*B} +: {B}]')])
    zs = cfg.get('zs', [0, 101, 200])
    for z in zs:
        RW = W+2*(QM-1)+clog2(W)
        U[f'ms_cmem{z}'] = dict(grp='cmem', mod='ms_cmem', count=Z/len(zs), par=dict(MB=MB, RW=RW), ucg='we', same=f'ms_cmem{zs[0]}',
            inp=[('we', 1, 'vv[S4]'), ('wsel', MB, 'wsel'), ('wd', RW, f'g_cnu[{z}].wr'), ('rsel', MB, 'rsel')], out=[('rd', RW, f'g_cnu[{z}].rd')])
        U[f'ms_cnu{z}'] = dict(grp='cnu', mod='ms_cnu', count=Z/len(zs), par=dict(W=W, QM=QM, QP=QP, NUM=cfg['NUM'], SM=cfg['SM'], PIPE_Q=pq, PIPE_M=pm, HOLE=cfg['HOLE'], **tabpar(cfg)), ucg="1'b1" if cfg.get('PIPE_X') else 'v2|v3' if pq or pm else None, same=f'ms_cnu{zs[0]}',
            inp=[('v2', 1, 'vv[S2]'), ('first2', 1, 'ff[S2]'), ('rd', RW, f'g_cnu[{z}].rd'), ('used', W, 'used2'), ('p', W*QP, f'cp[{z*W*QP} +: {W*QP}]'), ('v3', 1, 'vv[S3]'), ('used4', W, 'used4')],
            out=[('wr', RW, f'g_cnu[{z}].wr'), ('l', W*QP, f'cl[{z*W*QP} +: {W*QP}]'), ('clean', 1, f'clean[{z}]')])
    for N in sorted(set(no)):
        cs = [c for c in range(j['nb']) if no[c] == N]; ns = 2 if len(cs) > 20 else 1; pick = [cs[(2*i+1)*len(cs)//(2*ns)] for i in range(ns)]
        for c in pick:
            U[f'ms_col{c}'] = dict(grp='col', mod='ms_appcol', count=len(cs)/ns, par=dict(Z=Z, QP=QP, N=N), ucg='ld|(|we)', same=f'ms_col{pick[0]}',
                inp=[('ld', 1, f'g_col[{c}].cl_ld'), ('ld_d', B, f'g_col[{c}].cl_d'), ('we', N, f'g_col[{c}].we'), ('wd', N*B, f'g_col[{c}].wd')], out=[('q', B, f'app[{c*B} +: {B}]')])
    return U
def bf_units(j, cfg):
    Z, MB, G, NE = j['Z'], j['mb'], j['G'], j['NE']; SW = clog2(Z); CH = 32; U = {}; dv = j['dv_slot']; M = MB*Z; CW = clog2(M+1); e0 = [sum(dv[:p]) for p in range(len(dv))]
    slot = [p for p in range(len(dv)) for _ in range(dv[p])]
    es = cfg.get('es', [1, 6, 11, 15])
    for e in es:
        N = j['bf_lane_inputs'][e]
        U[f'bf_lane{e}'] = dict(grp='lane', mod='rdlane', count=NE/len(es), par=dict(Z=Z, B=1, N=N, REG=1), ucg='en',
            inp=[('en', 1, 'v1'), ('d', N*Z, f'g_e[{e}].di'), ('sel', N, f'sel[{e*8} +: {N}]'), ('sh', SW, f'shr[{e*SW} +: {SW}]')], out=[('q', Z, f'sl[{e*Z} +: {Z}]')])
        U[f'bf_flane{e}'] = dict(grp='flane', mod='rot', count=NE/len(es), par=dict(Z=Z, B=1), ucg=None, same=f'bf_flane{es[0]}',
            inp=[('d', Z, f'flip[{slot[e]*Z} +: {Z}]'), ('sh', SW, f'g_e[{e}].s3')], out=[('q', Z, f'fl[{e*Z} +: {Z}]')])
    first = {}
    for p, c in cfg.get('sl', [(0, 0), (1, 3), (2, 6), (3, 1)]):
        n = f'bf_slice{p}_{c}'; first.setdefault(dv[p], n)
        U[n] = dict(grp='slice', mod='bf_slice', count=Z//CH, par=dict(DEPTH=G, W=CH, DV=dv[p], MIS=cfg['MIS']), ucg='en1|en2|ld', same=first[dv[p]],
            inp=[('en1', 1, 'v1'), ('rsel', G, 'rsel'), ('en2', 1, '(v2&~done)'), ('wsel', G, 'wsel'), ('ld', 1, 'ld2'), ('ld_d', CH, f'ldd2[{p*Z+c*CH} +: {CH}]'), ('s', dv[p]*CH, f'g_p[{p}].g_c[{c}].si'), ('act', 40, 'act')],
            out=[('flip', CH, f'flip[{p*Z+c*CH} +: {CH}]'), ('y', G*CH, f'g_p[{p}].g_c[{c}].y'), ('m', G*CH, f'g_p[{p}].g_c[{c}].m')])
    rs = cfg.get('rs', [0, 5, 10, 14])
    for r in rs:
        N = j['bf_layer_lanes'][r]
        U[f'bf_synd{r}'] = dict(grp='synd', mod='bf_synd', count=MB/len(rs), par=dict(Z=Z, N=N), ucg='clr|en',
            inp=[('clr', 1, 'clr'), ('en', 1, f'g_s[{r}].sen'), ('sel', N, f'g_s[{r}].s'), ('f', N*Z, f'g_s[{r}].f')], out=[('q', Z, f'syn[{r*Z} +: {Z}]'), ('nz', 1, f'nz[{r}]')])
    U['bf_weight'] = dict(grp='weight', mod='bf_weight', count=1, par=dict(M=M, NT=3), ucg='en', inp=[('en', 1, 'ph_en'), ('s', M, 'syn'), ('thr', 3*CW, 'thr')], out=[('le', 3, 'le')])
    return U
def units(kind, tab, cfg):
    j = json.load(open(tab.replace('.svh', '.json'))); return (ms_units if kind == 'ms' else bf_units)(j, cfg), j
CFG = {  # named configurations: table, RTL parameters
 'ms_d4':   dict(RTL='../e6-rtl-energy', kind='ms', tab='C4_D4', QM=4, QP=6, NUM=12, SM=1, PIPE=(1, 1, 1), HOLE=1),
 'ms_d4tc': dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=12, SM=0, PIPE=(1, 1, 1), HOLE=1),
 'ms_d3':   dict(kind='ms', tab='C4_D3', QM=4, QP=6, NUM=12, SM=1, PIPE=(1, 0, 1), HOLE=1),
 'ms_d2':   dict(kind='ms', tab='C4_D2', QM=4, QP=6, NUM=12, SM=1, PIPE=(1, 0, 0), HOLE=1),
 'ms3_d4':  dict(kind='ms', tab='C4_D4', QM=3, QP=5, NUM=12, SM=1, PIPE=(1, 1, 1), HOLE=1),
 'ms_d4n':  dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=12, SM=1, PIPE=(1, 1, 1), HOLE=1),
 'ms_u8a':  dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 1, 1), HOLE=1, TAB='u8'),
 'ms_u8b':  dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 1, 1), HOLE=1, TAB='u8m'),
 'ms_d4t':  dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=12, SM=1, PIPE=(1, 1, 1), HOLE=1, PTREE=1),
 'ms_u8at': dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 1, 1), HOLE=1, TAB='u8', PTREE=1),
 'ms_u8bt': dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 1, 1), HOLE=1, TAB='u8m', PTREE=1),
 'ms_d4h':  dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=12, SM=1, PIPE=(1, 1, 1), HOLE=1, PTREE=1, TREE=1),
 'ms_u8h':  dict(kind='ms', tab='C4_D4', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 1, 1), HOLE=1, TAB='u8m', PTREE=1, TREE=1),
 'ms_u8b3': dict(kind='ms', tab='C4_D3', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 0, 1), HOLE=1, TAB='u8m'),
 'ms_u8t5': dict(kind='ms', tab='C4_D5', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 1, 1), HOLE=1, TAB='u8m', PTREE=1, PIPE_X=1),
 'ms_u8h3': dict(kind='ms', tab='C4_D3', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 0, 1), HOLE=1, TAB='u8m', PTREE=1, TREE=1),
 'ms_u8bo': dict(kind='ms', tab='orth_D4', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 1, 1), HOLE=1, TAB='u8m'),
 'ms_u8ho': dict(kind='ms', tab='orth_D4', QM=4, QP=6, NUM=0, SM=1, PIPE=(1, 1, 1), HOLE=1, TAB='u8m', PTREE=1, TREE=1),
 'ms_orth': dict(kind='ms', tab='orth_D4', QM=4, QP=6, NUM=12, SM=1, PIPE=(1, 1, 1), HOLE=1),
 'bf':      dict(kind='bf', tab='C4_D4', MIS=1),
 'bf_orth': dict(kind='bf', tab='orth_D4', MIS=1),
}
