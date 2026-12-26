"""Named configurations and the sampled units of each decoder: module, parameters, ports, how many copies the full decoder has, and the RTL
expression written to the activity trace. Used by gen_dump.py (RTL side) and flow.py (gate side). Codes: add an entry to CODES (e.g. from E9a)."""
import json, math, os, itertools
def clog2(n): return max(1, math.ceil(math.log2(n)))
R_ = os.path.dirname(os.path.abspath(__file__))+'/../../..'
CODES = {'C4': f'{R_}/sim/codes/C4.txt', 'C4o': f'{R_}/sim/codes/C4-orth.txt', 'P20': f'{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/codes/P20.txt'}  # name -> base matrix
POOLS = {'C4': f'{R_}/experiments/e1-fast-bf/raw/pool_C4.txt.bin', 'C4o': f'{R_}/experiments/e1-fast-bf/raw/pool_C4-orth.txt.bin', 'P20': os.environ.get("POOL_P20", "/tmp/claude-0/s/274633766428/scratchpad/e9b/raw/pool_P20.txt.bin")}  # codewords
# check-node output tables: thresholds on |Q| and |R| per index
TABLES = {'u8': ([1, 3, 4, 5, 6, 7, 11], [0, 1, 2, 3, 3, 4, 5, 8]), 'u8m': ([1, 3, 4, 6, 7, 11], [0, 1, 2, 3, 4, 5, 8])}  # same function
def tabpar(cfg):
    th, rc = TABLES[cfg['TAB']]; pk = lambda x, w: sum(v << (w*i) for i, v in enumerate(x)); rc = rc+[rc[-1]]*(8-len(rc))
    return dict(NT=len(th), RB=max(rc).bit_length(), PTREE=1, TREE=1, THR=f"40'h{pk(th, 5):x}", REC=f"32'h{pk(rc, 4):x}")
def ms_units13(j, cfg):
    """units of the E13 top (one frame, D = 5, column select at the column, registered C2V read, 1-bit load)"""
    Z, W, NS, QP, QM, F, CN, nb = j['Z'], j['W'], j['NS'], cfg['QP'], cfg['QM'], j['F'], j['CN'], j['nb']; ZF = Z//F; SW = clog2(ZF); B = ZF*QP; U = {}; WC = NS*F; ni, no = j['ms_lane_inputs'], j['ms_col_lanes']; k = 4; RW = W+2*(QM-1)+clog2(W)
    U[f'ms_lane{k}'] = dict(grp='lane', mod='orlane', count=W, par=dict(Z=ZF, B=QP, N=ni[k], ORD=cfg['ORD']), ucg='en', inp=[('en', 1, 'vv[0]'), ('d', ni[k]*B, f'cs[{k*CN*B} +: {ni[k]*B}]'), ('sh', SW, f'sh[{k*SW} +: {SW}]')], out=[('q', B, f'lane[{k*B} +: {B}]')])
    g = 'g_cnu[0]'
    U['ms_cmem0'] = dict(grp='cmem', mod='ms_cmem', count=ZF, par=dict(MB=WC, RW=RW, RR=1), ucg='we|re', inp=[('we', 1, 'vv[3]'), ('wsel', WC, 'wsel'), ('wd', RW, g+'.wr'), ('re', 1, 'vv[0]'), ('rsel', WC, 'rsel')], out=[('rd', RW, g+'.rd')])
    U['ms_cnu0'] = dict(grp='cnu', mod='ms_cnu', count=ZF, par=dict(W=W, QM=QM, QP=QP, NUM=0, SM=1, PIPE_Q=1, PIPE_M=1, PIPE_L=1, HOLE=0, LATCH=1, DMX=0, INV=1, TE=W, LN=f"{4*W}'h{'1'*W}", **tabpar(cfg)), ucg='v2|v3|v4',
        inp=[('v2', 1, 'vv[1]'), ('first2', 1, 'ff[1]'), ('rd', RW, g+'.rd'), ('used', W, f"{{{W}{{1'b1}}}}"), ('p', W*QP, g+'.cp'), ('v3', 1, 'vv[2]'), ('used4', W, f"{{{W}{{1'b1}}}}"), ('v4', 1, 'vv[3]'), ('ds', W, f"{{{W}{{1'b0}}}}")], out=[('wr', RW, g+'.wr'), ('l', W*QP, g+'.cl'), ('clean', 1, 'clean[0]')])
    ty = [N for N in sorted(set(no)) if no.count(N) > .1*nb]
    for N in ty:
        cs = [c for c in range(nb) if no[c] == N]; c = cs[len(cs)//4]; g = f'g_col[{c}]'
        U[f'ms_col{c}'] = dict(grp='col', mod='ms_colsel', count=len(cs)*nb/sum(no.count(n) for n in ty), par=dict(ZF=ZF, QP=QP, N=N, FO=F), ucg='ld_s|ld_m|(|we)', inp=[('ld_s', 1, f'lds[{c//4}]'), ('ld_m', 1, f'ldm[{c//4}]'), ('ld_w', 1, f'ldw[{c//4}]'), ('ld_d', Z, g+'.d1'), ('we', N*F, g+'.we'), ('wd', N*B, g+'.wd'), ('sel', N*F, g+'.sm')], out=[('q', N*B, g+'.qq')])
    return U
def ms_units(j, cfg):
    if cfg.get('E13'): return ms_units13(j, cfg)
    Z, W, NS, QP, QM, F, C, P, CN = j['Z'], j['W'], j['NS'], cfg['QP'], cfg['QM'], j['F'], j['C'], j['P'], j['CN']; ZF = Z//F; SW = clog2(ZF); B = ZF*QP; U = {}; WT = W*P; WC = C*NS*F
    pp, pq, pm = cfg['PIPE']; ni, no = j['ms_lane_inputs'], j['ms_col_lanes']; lat, dmx, inv, ord_, rdr = (cfg.get(x, 0) for x in ('LATCH', 'DMX', 'INV', 'ORD', 'RDR'))
    six = sorted(range(WT), key=lambda k: (abs(ni[k]-sum(ni)/WT), k)); k = cfg.get('lane', sorted(six[:2])[-1]); N = ni[k]*F
    U[f'ms_lane{k}'] = dict(grp='lane', mod='rdlane', count=WT, par=dict(Z=ZF, B=QP, N=N, REG=pp, ORD=ord_), ucg='en',
        inp=[('en', 1, 'v1'), ('d', N*B, f'g_lane[{k}].di'), ('sel', N, f'sel[{k*CN*F} +: {N}]'), ('sh', SW, f'sh[{k*SW} +: {SW}]')], out=[('q', B, f'lane[{k*B} +: {B}]')])
    if cfg.get('CSEL'): U[f'ms_lane{k}'] = dict(grp='lane', mod='orlane', count=WT, par=dict(Z=ZF, B=QP, N=ni[k], ORD=ord_), ucg='en',
        inp=[('en', 1, 'v1'), ('d', ni[k]*B, f'cs[{k*CN*B} +: {ni[k]*B}]'), ('sh', SW, f'sh[{k*SW} +: {SW}]')], out=[('q', B, f'lane[{k*B} +: {B}]')])
    RW = W+2*(QM-1)+clog2(W); ln = ni[:W] if dmx else [1]*W; TE = sum(ln)
    for z in cfg.get('zs', [0]):
        g = f'g_np[0].g_cnu[{z}]'
        U[f'ms_cmem{z}'] = dict(grp='cmem', mod='ms_cmem', count=ZF*P, par=dict(MB=WC, RW=RW, RR=rdr), ucg='we|re' if rdr else 'we',
            inp=[('we', 1, 'vv[S4]'), ('wsel', WC, 'wsel'), ('wd', RW, g+'.wr'), ('re', 1, 'vv[SR]'), ('rsel', WC, 'rsel')], out=[('rd', RW, g+'.rd')])
        U[f'ms_cnu{z}'] = dict(grp='cnu', mod='ms_cnu', count=ZF*P, par=dict(W=W, QM=QM, QP=QP, NUM=0, SM=1, PIPE_Q=pq, PIPE_M=pm, PIPE_L=cfg.get('PIPE_L', 0), HOLE=cfg.get('HOLE', 1), LATCH=lat, DMX=dmx, INV=inv, TE=TE, LN=f"{4*W}'h{sum(n << (4*i) for i, n in enumerate(ln)):x}", **tabpar(cfg)), ucg='v2|v3|v4' if cfg.get('PIPE_L') else 'v2|v3',
            inp=[('v2', 1, 'vv[S2]'), ('first2', 1, 't2[TW-1]'), ('rd', RW, g+'.rd'), ('used', W, f'used2[0 +: {W}]'), ('p', W*QP, g+'.cp'), ('v3', 1, 'vv[S3]'), ('used4', W, f'used4[0 +: {W}]'), ('v4', 1, 'vv[S4]'), ('ds', TE, 'g_np[0].ds')],
            out=[('wr', RW, g+'.wr'), ('l', TE*QP, g+'.cl'), ('clean', 1, f'clean[{z}]')])
    nb = j['nb']; ty = [N for N in sorted(set(no)) if no.count(N) > .1*nb]
    for N in ty:
        cs = [c for c in range(nb) if no[c] == N]; c = cs[len(cs)//4]
        U[f'ms_col{c}'] = dict(grp='col', mod='ms_appcol', count=len(cs)*F*nb/sum(no.count(n) for n in ty), par=dict(Z=ZF, QP=QP, N=N, C=C, GATED=dmx), ucg='(|ld)|((|we)&(|wc))',
            inp=[('ld', C, f'g_col[{c}].ldc'), ('ld_d', B, f'g_col[{c}].g_f[0].ldf'), ('we', N, f'g_col[{c}].g_f[0].wef'), ('wc', C, 'wc'), ('wd', N*B, f'g_col[{c}].wd'), ('rsel', C, f'crs[{c*C} +: {C}]')], out=[('q', B, f'cq[{c*F*B} +: {B}]')])
        if cfg.get('CSEL'): U[f'ms_col{c}'] = dict(grp='col', mod='ms_colsel', count=len(cs)*nb/sum(no.count(n) for n in ty), par=dict(ZF=ZF, QP=QP, N=N, FO=F), ucg='ld|(|we)',
            inp=[('ld', 1, f'g_col[{c}].ldc[0]'), ('ld_d', B*F, f'g_col[{c}].g_cs.ldm'), ('we', N*F, f'g_col[{c}].g_cs.wem'), ('wd', N*B, f'g_col[{c}].wd'), ('sel', N*F, f'g_col[{c}].g_cs.sem')], out=[('q', N*B, f'g_col[{c}].g_cs.qq')])
    return U
OPT = ('ISO', 'LATCH', 'WP', 'DMX', 'ORD', 'OM')
def spread(ids, val, n, key=lambda e: 0):
    """n of ids whose mean val is closest to the overall mean, from as many different classes (key) as possible"""
    m = sum(map(val, ids))/len(ids); best = min(itertools.combinations(ids, min(n, len(ids))), key=lambda c: (-len({key(e) for e in c}), round(abs(sum(map(val, c))/len(c)-m), 6), c)); return list(best)
def bf_units(j, cfg):
    Z, MB, G, NE, CN, pc = j['Z'], j['mb'], j['G'], j['NE'], j['CN'], j['pc']; SW = clog2(Z); CH = 32; U = {}; dv = j['dv_slot']; M = MB*Z; CW = clog2(M+1); SB = clog2(pc)
    slot = [p for p in range(pc) for _ in range(dv[p])]; fix = j['bf_fix']; iso, lat, wp, dmx, ord_, om = (cfg.get(k, 0) for k in OPT); li, rl = j['bf_lane_inputs'], j['bf_layer_lanes']; nrot = NE-sum(fix)
    es = cfg.get('es') or spread([e for e in range(NE) if not fix[e]], lambda e: li[e], 4, lambda e: slot[e]); assert lat and dmx and om and not any(fix[e] for e in es)
    for e in es:
        N = li[e]
        U[f'bf_lane{e}'] = dict(grp='lane', mod='rdlane', count=nrot/len(es), par=dict(Z=Z, B=1, N=N, REG=1, ORD=ord_), ucg='en',
            inp=[('en', 1, 'v1'), ('d', N*Z, f'g_e[{e}].di'), ('sel', N, f'sel[{e*CN} +: {N}]'), ('sh', SW, f'shr[{e*SW} +: {SW}]')], out=[('q', Z, f'sl[{e*Z} +: {Z}]')])
        U[f'bf_flane{e}'] = dict(grp='flane', mod='bf_flane', count=nrot/len(es), par=dict(Z=Z, N=N, DMX=dmx, ORD=ord_), ucg="1'b1",
            inp=[('en', 1, f'g_e[{e}].g_rot.fen'), ('d', Z, f'flip[{slot[e]*Z} +: {Z}]'), ('sh', SW, f'g_e[{e}].g_rot.s3g'), ('sel', N, f'g_e[{e}].g_rot.dsg')], out=[('q', N*Z, f'fd[{e*CN*Z} +: {N*Z}]')])
    fx = {}
    for e in range(NE):
        if fix[e]: fx.setdefault(li[e], []).append(e)
    for N, l in fx.items():
        e = l[0]; U[f'bf_zlane{e}'] = dict(grp=f'zlane{N}', mod='sellane', count=len(l), par=dict(Z=Z, N=N), ucg='en',
            inp=[('en', 1, 'v1'), ('d', N*Z, f'g_e[{e}].g_fix.dr'), ('sel', N, f'sel[{e*CN} +: {N}]')], out=[('q', Z, f'sl[{e*Z} +: {Z}]')])
    first = {}; hi = [p for p in range(pc) if dv[p] > min(dv)]; lo = [p for p in range(pc) if dv[p] == min(dv)]; ps = sorted(hi[:1]+lo[:(3 if hi else 4)])
    for p, c in cfg.get('sl') or [(p, (3*i) % (Z//CH)) for i, p in enumerate(ps)]:
        n = f'bf_slice{p}_{c}'; first.setdefault(dv[p], n); k = len([x for x in ps if dv[x] == dv[p]])
        U[n] = dict(grp='slice', mod='bf_slice', count=Z//CH*len(hi if p in hi else lo)/k, par=dict(DEPTH=G, W=CH, DV=dv[p], MIS=cfg['MIS']), ucg='en1|en2|ld|acte', same=first[dv[p]],
            inp=[('en1', 1, 'v1'), ('rsel', G, 'rsel'), ('en2', 1, 'v2'), ('wsel', G, 'wsel'), ('ld', 1, 'ld2'), ('ld_d', CH, f'ldd2[{p*Z+c*CH} +: {CH}]'), ('s', dv[p]*CH, f'g_p[{p}].g_c[{c}].si'), ('acte', 1, 'acte'), ('act_d', 40, 'act_d')],
            out=[('flip', CH, f'flip[{p*Z+c*CH} +: {CH}]'), ('y', G*CH, f'g_p[{p}].g_c[{c}].y'), ('m', G*CH, f'g_p[{p}].g_c[{c}].m'), ('af', 1, f'g_p[{p}].af[{c}]')])
    rs = cfg.get('rs') or spread(list(range(MB)), lambda r: rl[r], 4)
    for r in rs:
        l = rl[r]; le = [e for e in range(NE) if r in j['bf_el'][e]]; ns = sum((not fix[e]) << n for n, e in enumerate(le))
        U[f'bf_synd{r}'] = dict(grp='synd', mod='bf_synd', count=MB/len(rs), par=dict(Z=Z, N=l, ISO=iso, NOSEL=f"32'd{ns}", OM=1, NP=pc, GS=f"64'd{sum(slot[e] << SB*n for n, e in enumerate(le))}"), ucg='clr|en',
            inp=[('clr', 1, 'clr'), ('en', 1, f'g_s[{r}].sen'), ('iso', 1, 'iso'), ('sel', l, f'g_s[{r}].sg'), ('f', l*Z, f'g_s[{r}].f')], out=[('q', Z, f'syn[{r*Z} +: {Z}]'), ('nz', 1, f'nz[{r}]')])
    U['bf_phase'] = dict(grp='weight', mod='bf_phase', count=1, par=dict(M=M, NT=3, NLUT=5), abcd=.35, ucg='enp|en1|en2|en2b', inp=[('enp', 1, 'ph_p'), ('en1', 1, 'ph_1'), ('s', M, 'syn'), ('en2', 1, 'ph_2'), ('en2b', 1, 'ph_3'), ('kicked', 1, 'kicked'), ('thr', 3*CW, 'thr'), ('lut', 200, 'lut')], out=[('act_d', 40, 'act_d')])
    return U
def tab(cfg): return cfg['code']+('_D%d_F%d_C%d_P%d' % tuple(cfg['geo']) if cfg['kind'] == 'ms' else '_pc%d' % cfg['pc'])
def units(cfg, W): j = json.load(open(f'{W}/gen/{tab(cfg)}.json')); return (ms_units if cfg['kind'] == 'ms' else bf_units)(j, cfg), j
P4, P3 = (1, 1, 1), (1, 0, 1)
def ms(code='C4', D=4, F=1, C=1, P=1, **k): return dict(dict(kind='ms', code=code, geo=(D, F, C, P), QM=4, QP=6, TAB='u8m', PIPE=P4 if D >= 4 else P3, RDR=int(D == 3)), **k)
G = dict(LATCH=1, INV=1, ORD=2)  # adopted E8-style options (DMX was not adopted: same energy, more area)
CFG = {
 'm0': ms(),                                      # ms_u8h of E7 (control)
 'm1': ms(LATCH=1),                               # + latch after the output adders
 'm2': ms(LATCH=1, ORD=2),                        # + radix-4 one-hot shifters
 'm3': ms(LATCH=1, ORD=2, INV=1),                 # + complemented magnitudes on wires and selectors
 'm4': ms(DMX=1, **G),                                   # + destination gating at the check node
}
CFG.update({                                      # parallelism, all with the adopted options (see REPORT.md); names: code, D, F cycles per layer, C frames
 'c3':   ms(D=3, **G), 'c4f2': ms(D=4, F=2, **G), 'c4f4': ms(D=4, F=4, **G), 'c4c4': ms(D=4, C=4, **G), 'c3f2c2': ms(D=3, F=2, C=2, **G), 'c3c3': ms(D=3, C=3, **G),
 'p4':   ms('P20', D=4, **G),  # rate 0.867 code of E9a
 'p4f2': ms('P20', D=4, F=2, **G), 'p4f4': ms('P20', D=4, F=4, **G),
 'o4':   ms('C4o', D=4, **G), 'o3': ms('C4o', D=3, **G), 'o4f2': ms('C4o', D=4, F=2, **G), 'o4f4': ms('C4o', D=4, F=4, **G), 'o4c2': ms('C4o', D=4, C=2, **G), 'o3p2c3': ms('C4o', D=3, P=2, C=3, **G),
})
CFG.update(p4f4r=ms('P20', D=4, F=4, CSEL=1, **G), p4r=ms('P20', D=4, CSEL=1, **G), p4f4q=ms('P20', D=5, F=4, CSEL=1, PIPE_L=1, **G), p4q=ms('P20', D=5, CSEL=1, PIPE_L=1, **G))  # E11: column select at the column
bf = lambda code='C4', pc=4, wp=2: dict(kind='bf', code=code, pc=pc, MIS=1, ISO=1, LATCH=1, WP=wp, DMX=1, ORD=2, OM=1, **(dict(es=[2, 6, 11, 14], rs=[1, 5, 10, 11], sl=[(0, 0), (1, 3), (2, 6), (3, 1)]) if (code, pc) == ('C4', 4) else {}))
CFG.update(b4o=bf(wp=1), b4=bf(), b2=bf(pc=2), b8=bf(pc=8), bo4=bf('C4o'), bo8=bf('C4o', pc=8), bp4=bf('P20'), bp8=bf('P20', pc=8))  # b4o: bf_d of E8 (control); others with the four-stage weight pipeline
CFG.update(p4f4c=ms('P20', D=5, F=4, CSEL=1, PIPE_L=1, E13=1, **G), bp8c=bf('P20', pc=8))  # E13
CFG.update(p4f4d=ms('P20', D=5, F=4, CSEL=1, PIPE_L=1, E13=1, **G), bp8d=bf('P20', pc=8))  # E14
def params(c, W):
    if c['kind'] == 'bf': return ', '.join(f'{k} = {v}' for k, v in dict(NLUT=5, NT=3, WLAT=c['WP']+1, CH=32, MIS=c['MIS'], **{k: c.get(k, 0) for k in OPT}).items())
    if c.get('E13'): t = tabpar(c); return f"QM = {c['QM']}, QP = {c['QP']}, NT = {t['NT']}, RB = {t['RB']}, ORD = {c['ORD']}, parameter [39:0] THR = {t['THR']}, parameter [31:0] REC = {t['REC']}"
    t = tabpar(c); P = c['PIPE']; I = dict(QM=c['QM'], QP=c['QP'], NUM=0, SM=1, PIPE_P=P[0], PIPE_Q=P[1], PIPE_M=P[2], NT=t['NT'], RB=t['RB'], PTREE=1, TREE=1, PIPE_X=0, **{k: c.get(k, 0) for k in ('RDR', 'LATCH', 'DMX', 'INV', 'ORD', 'CSEL', 'PIPE_L')})
    return ', '.join(f'{k} = {v}' for k, v in I.items())+f", parameter [39:0] THR = {t['THR']}, parameter [31:0] REC = {t['REC']}"
if __name__ == '__main__': # units.py CONFIG WORK : shell assignments for run.sh; makes the table file if it is missing
    import sys, subprocess
    c = CFG[sys.argv[1]]; W = sys.argv[2]; t = tab(c); o = f'{W}/gen/{t}.svh'
    if not os.path.exists(o):
        x = [f'--{k}={v}' for k, v in zip('DFCP', c['geo'])] if c['kind'] == 'ms' else [f"--pc={c['pc']}"]
        subprocess.run([sys.executable, os.path.dirname(os.path.abspath(__file__))+'/gen9.py', c['kind'], CODES[c['code']], o]+x, check=True, stdout=sys.stderr)
    th, rc = TABLES[c.get('TAB', 'u8m')]; g = c.get('geo', (0, 1, 1, 1)); print(f'KIND={c["kind"]}; PARAMS="{params(c, W)}"; TABF={o}; CODE={CODES[c["code"]]}; POOL={POOLS[c["code"]]}; QM={c.get("QM", 0)}; QP={c.get("QP", 0)}; THR={",".join(map(str, th))}; REC={",".join(map(str, rc))}; CF="-DPIPED={g[0]+g[1]} -DCXN={g[2]} -DNPN={g[3]} -DFON={g[1]} -DINVN={c.get("INV", 0)} -DPCN={c.get("pc", 4)}"; OFFS={o.replace(".svh", ".offs")}')
