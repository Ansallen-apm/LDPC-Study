#!/usr/bin/env python3
"""analyze.py WORK OUT : E7 tables. CL2 energies are the E6 results read from WORK/impl/*/bf (links to the E6 work directory).
Writes results.csv (energy, area), rho.csv, energy_curve.csv, dse_rows.csv; prints everything."""
import sys, os, re, csv, json
from collect import collect, frames, CFG
W, OUT = sys.argv[1:3]; RB = ['0.002', '0.004', '0.006']; FF_CK = 1.8e-3
def en(lib, cfg, r, tag='', leak=True, drop=(), ph=1, parts=False, **k):
    R, T, A, area = collect(W, lib, cfg, tag=tag, **k); e = R[(r, ph)]; F = frames(W, cfg, r); it = (F['avg_slots']/16 if F['dec'] == 'ms' else F['avg_iter'])*F['frames'] if ph == 1 else F['frames']
    tc = 1. if lib == 'asap7' else 2.5; q = {x: v/it for x, v in e.items() if x != 'leak_mW' and not any(x.startswith(d) for d in drop)}
    if leak: q['leak'] = e['leak_mW']*T[(r, ph)]*tc/it
    return q if parts else sum(q.values())
def area(lib, cfg): return {k: v for k, v in collect(W, lib, cfg)[2].items()}
M5 = ('ms_cmem0', 'ms_cnu0', 'ms_lane2', 'ms_col37', 'ms_col36')
def cyc(lib, cfg, r): F = frames(W, cfg, r); return collect(W, lib, cfg, tag='_'+r[-1] if r[-1] in 'bc' else '')[1][(r, 1)]/F['frames']/F['avg_slots']*16
def flops(cfg):
    from units import units
    C = CFG[cfg]; U, j = units(C['kind'], f"{W}/gen/{C['tab']}.svh", C); g = {}; full = {}
    for n, u in U.items():
        f = f'{W}/impl/asap7/{cfg}/{n}/syn.v'; full[u['grp']] = full.get(u['grp'], 0)+u['count']
        if os.path.exists(f): x = len(re.findall(r'^\s+DFF', open(f).read(), re.M)); a = g.setdefault(u['grp'], [0, 0]); a[0] += x*u['count']; a[1] += u['count']
    return sum(v[0]*full[k]/v[1] for k, v in g.items())
SAY = lambda *a: print(*a, flush=True); E = []; dse = []
H = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',')
def row(cid, metric, v, ev, lib='asap7', r='', note='', D=4, **k):
    d = dict.fromkeys(H, ''); d.update(exp='e7', config_id=cid, code='C4', payload_bytes=4096, rate=.89, dv=4, Z=256, dec='nms', qm=4, qp=6, amp=7, num=12 if cid.startswith('ms_d4') else '', iters=20, par='1 layer', D=D, fclk_mhz=1000 if lib == 'asap7' else 400, lib=lib, channel='bsc' if r else '', rber=r, metric=metric, value=v, seed=2100 if r else '', evidence=ev, note=note); d.update(k); dse.append(d)
NAME = {'ms_d4': 'x12/16, E6 RTL', 'ms_u8b': 'u8, E6 structure', 'ms_d4h': 'x12/16, new trees', 'ms_u8h': 'u8, new trees', 'ms_u8b3': 'u8, E6 structure, D=3', 'ms_u8h3': 'u8, new trees, D=3', 'ms_u8t5': 'u8, balanced parity, tournament cut in two, D=5'}
SAY('--- energy per iteration (16 layers), pJ')
for lib in ('asap7', 'nangate45'):
    for c in NAME:
        try: A = area(lib, c)
        except (FileNotFoundError, KeyError): continue
        D = CFG[c]['tab'][-1]; SAY(lib, c, NAME[c], 'area', {k: round(v) for k, v in A.items()}, round(sum(A.values()))); row(c, 'area_um2', round(sum(A.values())), 'synth', lib, note='standard cells, no control; '+NAME[c], D=D); row(c, 'cnu_area_um2', round(A['cnu']), 'synth', lib, note='256 check nodes without C2V storage', D=D)
        for r in RB+['0.004b', '0.002c', '0.004c', '0.006c']:
            for tag in (('_'+r[-1],) if r[-1] in 'bc' else ('', '5', '_set', '_nosdf', '_w2')):
                try: q = en(lib, c, r, tag=tag.replace('5', ''), parts=True, only=M5 if tag == '5' else None)
                except (FileNotFoundError, KeyError, ZeroDivisionError): continue
                t = sum(q.values()); g = lambda s: sum(v for k, v in q.items() if k.startswith(s)); n = frames(W, c, r)['frames']
                E.append(dict(lib=lib, config=c, name=NAME[c], rber=r[:5], seed={'b': 2200, 'c': 2300}.get(r[-1], 2100), variant={'': 'nominal', '5': '5 units', '_b': '5 units', '_c': '5 units'}.get(tag, tag[1:]), frames=n, pj_per_iter=f'{t:.1f}', cnu=f"{g('cnu'):.1f}", lane=f"{g('lane'):.1f}", col=f"{g('col'):.1f}", c2v=f"{g('cmem'):.1f}", inter_unit_wire=f"{g('glob'):.1f}", tree_leak=f"{g('tree')+g('leak'):.1f}", cycles_per_iter=f'{cyc(lib, c, r):.2f}'))
                SAY(' ', r, tag or 'nominal', E[-1]['pj_per_iter'], {k: E[-1][k] for k in ('cnu', 'lane', 'col', 'c2v', 'inter_unit_wire', 'cycles_per_iter')})
                row(c, 'energy_pj_per_iter', f'{t:.1f}', 'synth', lib, r[:5], n=n, seed=E[-1]['seed'], D=D, note=NAME[c]+'; '+E[-1]['variant'])
                if not tag: row(c, 'cycles_per_iter', E[-1]['cycles_per_iter'], 'measured', lib, r, n=n, D=D)
def wr(f, L):
    with open(f'{OUT}/{f}', 'w', newline='') as h: w = csv.DictWriter(h, list(L[0])); w.writeheader(); w.writerows(L)
wr('results.csv', E)
# ---- rho = e(CL2)/e(MS)
b = lambda r='0.004', **k: en('asap7', 'bf', r, **k); G = []
def rho(c, name, r, f, ev, basis):
    try: x, m = f()
    except (FileNotFoundError, KeyError, ZeroDivisionError) as e: SAY('  missing', c, name, r, e); return
    G.append(dict(config=c, setting=name, rber=r, cl2_pj_per_iter=f'{x:.1f}', ms_pj_per_iter=f'{m:.1f}', rho=f'{x/m:.4f}', evidence=ev, basis=basis))
e6 = {n: float(m) for n, r, _, m, *_ in csv.reader(open(os.path.dirname(os.path.abspath(__file__))+'/../../e6-rtl-energy/results.csv')) if r == '0.004'}
for c in ('ms_d4', 'ms_u8b', 'ms_u8h'):
    m = lambda r='0.004', **k: en('asap7', c, r, **k); own = c != 'ms_d4'
    for r in RB: rho(c, 'nominal', r, lambda: (b(r), m(r)), 'synth', 'E7')
    r = '0.004'
    if c == 'ms_d4': continue
    nb, nm = flops('bf'), flops(c); cb = cyc_b = collect(W, 'asap7', 'bf')[1][(r, 1)]/frames(W, 'bf', r)['frames']/frames(W, 'bf', r)['avg_iter']; cm = cyc('asap7', c, r)
    rho(c, 'no glitches, both', r, lambda: (b(tag='_set'), m(tag='_set')), 'synth', 'E7'); rho(c, 'no glitches in MS only', r, lambda: (b(), m(tag='_set')), 'synth', 'E7')
    rho(c, 'library default delays, both', r, lambda: (b(tag='_nosdf'), m(tag='_nosdf')), 'synth', 'E7'); rho(c, 'wire cap inside units x2, both', r, lambda: (b(tag='_w2'), m(tag='_w2')), 'synth', 'E7')
    for w in (0., .25, 1.): rho(c, f'inter-unit wire factor {w}', r, lambda: (b(wl=w), m(wl=w)), 'modelled', 'E7')
    rho(c, 'clock tree 5x', r, lambda: (b(tree=5.), m(tree=5.)), 'modelled', 'E7'); rho(c, 'C2V storage free', r, lambda: (b(), m(drop=('cmem',))), 'modelled', 'E7'); rho(c, 'C2V and posterior storage free', r, lambda: (b(), m(drop=('cmem', 'col.'))), 'modelled', 'E7')
    rho(c, 'no clock gating, both', r, lambda: (b()+nb*FF_CK*cb, m()+nm*FF_CK*cm), 'modelled', 'E7')
    if c == 'ms_u8b': rho(c, 'D=3', r, lambda: (b(), en('asap7', 'ms_u8b3', r)), 'synth', 'E7')
    rho(c, "two's complement storage", r, lambda: (b(), m()*e6["MS two's complement storage"]/e6['nominal']), 'modelled', 'E6 ratio carried over')
    rho(c, 'Nangate45', r, lambda: (en('nangate45', 'bf', r), en('nangate45', c, r)), 'synth', 'E7')
    wb = lambda: b(tag='_nosdf', wl=1., tree=5.)*b(tag='_w2')/b(); rho(c, 'corner: all against A', r, lambda: (wb(), m(tag='_set', wl=.25, drop=('cmem',))), 'modelled', 'E7')
for g in G: SAY(g['config'], f"{g['setting']:34s}", g['rber'], g['cl2_pj_per_iter'], g['ms_pj_per_iter'], g['rho'], g['evidence'], g['basis']); row('rho:'+g['config']+':'+g['setting'], 'rho', g['rho'], g['evidence'], 'nangate45' if 'Nan' in g['setting'] else 'asap7', g['rber'], dec='cl2+nms', note='e(CL2)/e(MS) per iteration; '+g['basis'])
wr('rho.csv', G)
# ---- energy per frame; mean iterations and ideal layer stop from iters.sh, escalation from cascade
IT = {}
for l in open(f'{W}/iters.jsonl'):
    x = json.loads(l)
    if x['code'] == 'C4': IT[(x['dec'], x['sim'], f"{x['r']['rber']:g}")] = x['r']
CA = {f"{x['rber']:g}": x for x in map(json.loads, open(f'{W}/cascade.jsonl'))}; E1CL2 = {'0.002': 3.1, '0.004': 4.6, '0.006': 10.0}; K = []
for c, d in (('ms_d4', 'a7'), ('ms_u8b', 'u8'), ('ms_u8h', 'u8')):
    m = lambda **k: en('asap7', c, '0.004', **k); wb = b(tag='_nosdf', wl=1., tree=5.)*b(tag='_w2')/b()/b(); fi = b(ph=2, tag='_nosdf', wl=1., tree=5.)*b(ph=2, tag='_w2')/b(ph=2)**2
    fm = m(tag='_set', wl=.25, drop=('cmem',))/m() if c != 'ms_d4' else .5459
    R4 = [float(g['rho']) for g in G if g['config'] == c and not g['setting'].startswith('corner')]
    if c == 'ms_d4': R4 = [.0679]  # range of E6, not rerun here
    for r, sx in [(r, '') for r in RB]+[(r, 'c') for r in RB]:  # registered sample, then the 12-frame sample (seed 2300)
        kw = dict(tag='_c') if sx else {}
        try: eb, em, ini, ld = b(r)/1e3, en('asap7', c, r+sx, **kw)/1e3, b(r, ph=2)/1e3, en('asap7', c, r+sx, ph=2, **kw)/1e3
        except (FileNotFoundError, KeyError): continue
        ca = CA[r]; ib = E1CL2[r]; im = IT[(d, 'ldpcsim', r)]['avgit']; lay = IT[(d, 'fastbf', r)]['avglay']; esc = ca['escalated']/ca['frames']; fb = ca[d+'_iter_per_frame']
        A = ib*eb+ini+fb*em+esc*ld; Bn = im*em+ld; Bi = lay/16*em+ld; req = (Bi/2-ini-fb*em-esc*ld)/ib/em; Ac = ib*eb*wb+ini*fi+fb*em*fm+esc*ld*fm
        K.append(dict(ms_config=c, ms_sample='seed 2300, 12 frames' if sx else 'seed 2100, 3 frames (registered)', rber=r, avg_iter=im, ideal_layers=lay, cl2_decode_nj=f'{ib*eb:.3f}', cl2_init_nj=f'{ini:.3f}', fallback_nj=f'{fb*em+esc*ld:.3f}', A_nj=f'{A:.2f}', B_whole_iter_nj=f'{Bn:.2f}', B_ideal_stop_nj=f'{Bi:.2f}', A_over_B_whole=f'{A/Bn:.4f}', A_over_B_ideal=f'{A/Bi:.4f}', corner_A_over_B_ideal=f'{Ac/(Bi*fm):.4f}', rho=f'{eb/em:.4f}', rho_half=f'{req:.4f}', rho_range_hi=f'{max(R4):.4f}', P6='pass' if max(R4) <= req else 'fail')); SAY(K[-1])
        if c != 'ms_d4' and not sx: row('archA_vs_B:'+c, 'energy_ratio_A_over_B', f'{A/Bi:.4f}', 'modelled', r=r, dec='cl2+nms', note='against min-sum with ideal per-layer stop; u8 mean iterations'); row(c, 'avg_iters', im, 'measured', lib='', r=r, n=IT[(d, 'ldpcsim', r)]['frames'], errors=IT[(d, 'ldpcsim', r)]['ferr'], seed=3107)
wr('energy_curve.csv', K)
if os.path.exists(f'{W}/timing.jsonl'):
    for t in map(json.loads, open(f'{W}/timing.jsonl')): D = CFG[t['config']]['tab'][-1]; row(t['config'], 'fmax_mhz', t['cross_fmax_mhz'], 'synth', lib=t['lib'], D=D, fclk_mhz='', note='placed units including paths that cross unit boundaries, no inter-unit wire delay'); row(t['config'], 'fmax_unit_mhz', t['unit_fmax_mhz'], 'synth', lib=t['lib'], D=D, fclk_mhz='', note='inside units only, as in E6')
wr('dse_rows.csv', dse)
