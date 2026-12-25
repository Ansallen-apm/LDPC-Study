"""Sampled units of each decoder: module, parameters, ports, how many copies the full Z=256 decoder has, and the RTL expression that
is written to the activity trace. Used by gen_dump.py (RTL side) and flow.py (gate side)."""
import json, math
def clog2(n): return max(1, math.ceil(math.log2(n)))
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
        U[f'ms_cnu{z}'] = dict(grp='cnu', mod='ms_cnu', count=Z/len(zs), par=dict(W=W, QM=QM, QP=QP, NUM=cfg['NUM'], SM=cfg['SM'], PIPE_Q=pq, PIPE_M=pm, HOLE=cfg['HOLE']), ucg='v2|v3' if pq or pm else None, same=f'ms_cnu{zs[0]}',
            inp=[('v2', 1, 'vv[S2]'), ('first2', 1, 'ff[S2]'), ('rd', RW, f'g_cnu[{z}].rd'), ('used', W, 'used2'), ('p', W*QP, f'cp[{z*W*QP} +: {W*QP}]'), ('v3', 1, 'vv[S3]'), ('used4', W, 'used4')],
            out=[('wr', RW, f'g_cnu[{z}].wr'), ('l', W*QP, f'cl[{z*W*QP} +: {W*QP}]'), ('clean', 1, f'clean[{z}]')])
    for N in sorted(set(no)):
        cs = [c for c in range(j['nb']) if no[c] == N]; ns = 2 if len(cs) > 20 else 1; pick = [cs[(2*i+1)*len(cs)//(2*ns)] for i in range(ns)]
        for c in pick:
            U[f'ms_col{c}'] = dict(grp='col', mod='ms_appcol', count=len(cs)/ns, par=dict(Z=Z, QP=QP, N=N), ucg='ld|(|we)', same=f'ms_col{pick[0]}',
                inp=[('ld', 1, f'g_col[{c}].cl_ld'), ('ld_d', B, f'g_col[{c}].cl_d'), ('we', N, f'g_col[{c}].we'), ('wd', N*B, f'g_col[{c}].wd')], out=[('q', B, f'app[{c*B} +: {B}]')])
    return U
OPT = ('ISO', 'LATCH', 'WP', 'DMX', 'ORD', 'OM')
def bf_units(j, cfg):
    Z, MB, G, NE = j['Z'], j['mb'], j['G'], j['NE']; SW = clog2(Z); CH = 32; U = {}; dv = j['dv_slot']; M = MB*Z; CW = clog2(M+1); e0 = [sum(dv[:p]) for p in range(len(dv))]
    slot = [p for p in range(len(dv)) for _ in range(dv[p])]; fix = j['bf_fix']; iso, lat, wp, dmx, ord_, om = (cfg.get(k, 0) for k in OPT)
    es = cfg['es']; nrot = NE-sum(fix); assert not any(fix[e] for e in es)
    for e in es:
        N = j['bf_lane_inputs'][e]
        U[f'bf_lane{e}'] = dict(grp='lane', mod='rdlane', count=nrot/len(es), par=dict(Z=Z, B=1, N=N, REG=1, ORD=ord_), ucg='en',
            inp=[('en', 1, 'v1'), ('d', N*Z, f'g_e[{e}].di'), ('sel', N, f'sel[{e*8} +: {N}]'), ('sh', SW, f'shr[{e*SW} +: {SW}]')], out=[('q', Z, f'sl[{e*Z} +: {Z}]')])
        if lat:
            n = N if dmx else 1
            U[f'bf_flane{e}'] = dict(grp='flane', mod='bf_flane', count=nrot/len(es), par=dict(Z=Z, N=n, DMX=dmx, ORD=ord_), ucg="1'b1", **({} if dmx else dict(same=f'bf_flane{es[0]}')),
                inp=[('en', 1, f'(v3 & anyf[{slot[e]}])'), ('d', Z, f'flip[{slot[e]*Z} +: {Z}]'), ('sh', SW, f'g_e[{e}].s3'), ('sel', n, f'(g_e[{e}].ds[0 +: {n}] & {{{n}{{v3 & anyf[{slot[e]}]}}}})')], out=[('q', n*Z, f'fd[{e*8*Z} +: {n*Z}]')])
        else:
            U[f'bf_flane{e}'] = dict(grp='flane', mod='rot', count=nrot/len(es), par=dict(Z=Z, B=1, ORD=ord_), ucg=None, same=f'bf_flane{es[0]}',
                inp=[('d', Z, f'flip[{slot[e]*Z} +: {Z}]'), ('sh', SW, f'g_e[{e}].s3')], out=[('q', Z, f'fl[{e*Z} +: {Z}]')])
    fx = {}
    for e in range(NE):
        if fix[e]: fx.setdefault(j['bf_lane_inputs'][e], []).append(e)
    for N, l in fx.items(): # constant-shift read lanes: one sample per size
        e = l[0]; U[f'bf_zlane{e}'] = dict(grp=f'zlane{N}', mod='sellane', count=len(l), par=dict(Z=Z, N=N), ucg='en',
            inp=[('en', 1, 'v1'), ('d', N*Z, f'g_e[{e}].g_fix.dr'), ('sel', N, f'sel[{e*8} +: {N}]')], out=[('q', Z, f'sl[{e*Z} +: {Z}]')])
    first = {}
    for p, c in cfg.get('sl', [(0, 0), (1, 3), (2, 6), (3, 1)]):
        n = f'bf_slice{p}_{c}'; first.setdefault(dv[p], n)
        U[n] = dict(grp='slice', mod='bf_slice', count=Z//CH, par=dict(DEPTH=G, W=CH, DV=dv[p], MIS=cfg['MIS']), ucg='en1|en2|ld', same=first[dv[p]],
            inp=[('en1', 1, 'v1'), ('rsel', G, 'rsel'), ('en2', 1, '(v2&~done)'), ('wsel', G, 'wsel'), ('ld', 1, 'ld2'), ('ld_d', CH, f'ldd2[{p*Z+c*CH} +: {CH}]'), ('s', dv[p]*CH, f'g_p[{p}].g_c[{c}].si'), ('act', 40, 'act')],
            out=[('flip', CH, f'flip[{p*Z+c*CH} +: {CH}]'), ('y', G*CH, f'g_p[{p}].g_c[{c}].y'), ('m', G*CH, f'g_p[{p}].g_c[{c}].m'), ('anyn', 1, f'g_p[{p}].an[{c}]')])
    rs = cfg['rs']
    for r in rs:
        l = j['bf_layer_lanes'][r]; le = [e for e in range(NE) if r in j['bf_el'][e]]; ns = sum((dmx and not fix[e]) << n for n, e in enumerate(le))
        U[f'bf_synd{r}'] = dict(grp='synd', mod='bf_synd', count=MB/len(rs), par=dict(Z=Z, N=l, ISO=iso, NOSEL=f"8'd{ns}", **(dict(OM=1, GS=f"16'd{sum(slot[e] << 2*n for n, e in enumerate(le))}") if om else {})), ucg='clr|en',
            inp=[('clr', 1, 'clr'), ('en', 1, f'g_s[{r}].sen'), ('iso', 1, 'run'), ('sel', l, f'g_s[{r}].s' if not lat else f'(g_s[{r}].s & g_s[{r}].act_l & {{{l}{{(OM == 0) | v3}}}})'), ('f', l*Z, f'g_s[{r}].f')], out=[('q', Z, f'syn[{r*Z} +: {Z}]'), ('nz', 1, f'nz[{r}]')])
    if 'comp' in cfg: # glitch check only: one layer with all its write lanes in one unit
        r = cfg['comp']; l = j['bf_layer_lanes'][r]; le = [e for e in range(NE) if r in j['bf_el'][e]]; cat = lambda x: '{'+', '.join(x(e) for e in reversed(le))+'}'; fm = sum(fix[e] << n for n, e in enumerate(le))
        sl = f'(g_s[{r}].s & g_s[{r}].act_l & {{{l}{{v3}}}})' if lat else f'g_s[{r}].s'
        return {'path_sy': dict(grp='synd', mod='path_sy', count=1, par=dict(Z=Z, N=l, FIX=fm, LATCH=lat, DMX=dmx, ISO=iso, ORD=ord_, OM=om, GS=sum(slot[e] << 2*n for n, e in enumerate(le))), ucg="1'b1",
            inp=[('clr', 1, 'clr'), ('en', 1, f'g_s[{r}].sen'), ('iso', 1, 'run'), ('sel', l, sl), ('len', l, cat(lambda e: f'(v3 & anyf[{slot[e]}])')), ('d', l*Z, cat(lambda e: f'fl[{e*Z} +: {Z}]' if fix[e] else f'flip[{slot[e]*Z} +: {Z}]')), ('sh', l*SW, cat(lambda e: f'g_e[{e}].s3'))],
            out=[('q', Z, f'syn[{r*Z} +: {Z}]'), ('nz', 1, f'nz[{r}]')])}
    if wp: U['bf_phase'] = dict(grp='weight', mod='bf_phase', count=1, par=dict(M=M, NT=3, NLUT=5), ucg='enp|en1|en2|en3', inp=[('enp', 1, 'ph_p'), ('en1', 1, 'ph_1'), ('s', M, 'syn'), ('en2', 1, 'ph_2'), ('en3', 1, 'act_en'), ('kicked', 1, 'kicked'), ('thr', 3*CW, 'thr'), ('lut', 200, 'lut')], out=[('act', 40, 'act')])
    else: U['bf_weight'] = dict(grp='weight', mod='bf_weight', count=1, par=dict(M=M, NT=3), ucg='en', inp=[('en', 1, 'ph_en'), ('s', M, 'syn'), ('thr', 3*CW, 'thr')], out=[('le', 3, 'le')])
    return U
def units(kind, tab, cfg):
    j = json.load(open(tab.replace('.svh', '.json'))); return (ms_units if kind == 'ms' else bf_units)(j, cfg), j
B0 = dict(kind='bf', tab='C4_b', MIS=1, es=[1, 6, 11, 15], rs=[0, 5, 10, 14])   # same samples as E6
Z0 = dict(kind='bf', tab='C4_z', MIS=1, es=[2, 6, 11, 14], rs=[1, 5, 10, 11])   # mean number of inputs 6.25 (all: 6.17) and 6.5 (all: 6.5)
CFG = {
 'bf0':  B0,                                   # E6 design
 'bf_g': dict(B0, ISO=1, LATCH=1),             # gating only
 'bf_n': dict(Z0, ISO=1, LATCH=1, WP=1),       # gating, constant-shift lanes, pipelined weight
 'bf_r': dict(Z0, ISO=1, LATCH=1, WP=1, ORD=2),        # ... and radix-4 shifters
 'bf_d': dict(Z0, ISO=1, LATCH=1, WP=1, ORD=2, DMX=1, OM=1), # ... and layer selection at the write lanes, OR/XOR merge in the syndrome layers
 'cmp0': dict(B0, comp=1), 'cmpg': dict(B0, ISO=1, LATCH=1, comp=1), 'cmpd': dict(Z0, ISO=1, LATCH=1, WP=1, ORD=2, DMX=1, OM=1, comp=1),  # glitch check (layer 1: 7 lanes)
}
def params(c): return ', '.join(f'{k} = {v}' for k, v in dict(NLUT=5, NT=3, WLAT=2 if c.get('WP') else 1, CH=32, MIS=c['MIS'], **{k: c.get(k, 0) for k in OPT}).items())
