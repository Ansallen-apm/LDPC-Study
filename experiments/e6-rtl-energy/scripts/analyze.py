#!/usr/bin/env python3
"""analyze.py WORK OUT: rho table (nominal, single-factor sensitivities, corners), energy per frame for architectures A and B, results.csv and dse_rows.csv."""
import sys, os, re, csv, glob
from collect import collect, frames, CFG
W, OUT = sys.argv[1:3]; RB = ['0.002', '0.004', '0.006']
FF_CK = 1.8e-3  # pJ per flop and cycle for the clock pin, its internal power and the ICG branch (bf_lane1: sequential internal 1.25 fJ, ICG net 0.52 fJ)
def en(lib, cfg, r, tag='', leak=True, drop=(), ph=1, **k):
    """decode energy per iteration in pJ (MS: per 16 layers actually executed)"""
    R, T, A, area = collect(W, lib, cfg, tag=tag, **k); e = R[(r, ph)]; F = frames(W, cfg, r); it = (F['avg_slots']/16 if F['dec'] == 'ms' else F['avg_iter'])*F['frames']
    dyn = sum(v for x, v in e.items() if x != 'leak_mW' and not any(x.startswith(d) for d in drop)); tc = 1. if lib == 'asap7' else 2.5
    return (dyn+(e['leak_mW']*T[(r, ph)]*tc if leak else 0))/(it if ph == 1 else F['frames'])
def flops(lib, cfg):
    from units import units
    C = CFG[cfg]; U, j = units(C['kind'], f"{W}/gen/{C['tab']}.svh", C); g = {}
    for n, u in U.items():
        f = f'{W}/impl/{lib}/{cfg}/{n}/syn.v'
        if os.path.exists(f): g.setdefault(u['grp'], [0, 0]); x = len(re.findall(r'^\s+DFF', open(f).read(), re.M)); g[u['grp']][0] += x*u['count']; g[u['grp']][1] += u['count']
    full = {}
    for u in U.values(): full[u['grp']] = full.get(u['grp'], 0)+u['count']
    return sum(v[0]*full[k]/v[1] for k, v in g.items())
rows = []; dse = []
def add(name, r, b, m, ev, note=''): rows.append((name, r, b, m, b/m, ev, note)); print(f'{name:44s} {r} CL2 {b:8.0f}  MS {m:8.0f}  rho {b/m:.4f}  {ev} {note}')
def tryadd(name, r, fb, fm, ev, note=''):
    try: add(name, r, fb(), fm(), ev, note)
    except (KeyError, FileNotFoundError, AssertionError, ZeroDivisionError, StopIteration) as e: print(name, r, 'not available', type(e).__name__, e)
for r in RB: tryadd('nominal', r, lambda: en('asap7', 'bf', r), lambda: en('asap7', 'ms_d4', r), 'synth')
r = '0.004'; b0 = lambda **k: en('asap7', 'bf', '0.004', **k); m0 = lambda **k: en('asap7', 'ms_d4', '0.004', **k)
tryadd('no glitches (settled toggles), both', r, lambda: b0(tag='_set'), lambda: m0(tag='_set'), 'synth')
tryadd('no glitches in MS only', r, b0, lambda: m0(tag='_set'), 'synth')
tryadd('library default delays (more glitches), both', r, lambda: b0(tag='_nosdf'), lambda: m0(tag='_nosdf'), 'synth')
tryadd('wire cap inside units x2, both', r, lambda: b0(tag='_w2'), lambda: m0(tag='_w2'), 'synth')
for wl in (0., .25, 1.): tryadd(f'inter-unit wire factor {wl}', r, lambda: b0(wl=wl), lambda: m0(wl=wl), 'modelled')
tryadd('clock tree 5x', r, lambda: b0(tree=5.), lambda: m0(tree=5.), 'modelled')
tryadd("MS two's complement storage", r, b0, lambda: en('asap7', 'ms_d4tc', r), 'synth')
tryadd('MS one pipeline stage less (D=3)', r, b0, lambda: en('asap7', 'ms_d3', r), 'synth')
tryadd('MS 3-bit message, 5-bit posterior', r, b0, lambda: en('asap7', 'ms3_d4', r), 'synth')
tryadd('Nangate45', r, lambda: en('nangate45', 'bf', r), lambda: en('nangate45', 'ms_d4', r), 'synth')
tryadd('MS C2V storage free (bound for any SRAM)', r, b0, lambda: m0(drop=('cmem',)), 'modelled')
tryadd('MS C2V and posterior storage free (bound)', r, b0, lambda: m0(drop=('cmem', 'col.')), 'modelled')
try:
    nb, nm = flops('asap7', 'bf'), flops('asap7', 'ms_d4'); print('flops', round(nb), round(nm))
    FB, FM = frames(W, 'bf', r), frames(W, 'ms_d4', r); cb = collect(W, 'asap7', 'bf')[1][(r, 1)]/FB['frames']/FB['avg_iter']; cm = collect(W, 'asap7', 'ms_d4')[1][(r, 1)]/FM['frames']/FM['avg_slots']*16
    tryadd('no clock gating (upper bound: added on top)', r, lambda: b0()+nb*FF_CK*cb, lambda: m0()+nm*FF_CK*cm, 'modelled')
except Exception as e: print('gating', e)
worstb = lambda: b0(tag='_nosdf', wl=1., tree=5.)*b0(tag='_w2')/b0()
tryadd('corner: all against A, 4-bit MS', r, worstb, lambda: m0(tag='_set', wl=.25, drop=('cmem',)), 'modelled')
tryadd('corner: all against A, 3-bit MS', r, worstb, lambda: en('asap7', 'ms3_d4', r, tag='_set', wl=.25, drop=('cmem',)), 'modelled')
if '--rows' not in sys.argv: sys.exit()
# ---- energy per frame. E1: mean iterations (cap 20), escalation, MS iterations spent on escalated frames per input frame, ideal per-layer stop
E1 = {'0.002': (3.1, 2.0, 1.0e-4, 0., 23.6), '0.004': (4.6, 2.9, 2e-5, 0., 36.9), '0.006': (10.0, 4.2, 1.1e-2, .08, 58.4)}
print('\nenergy per frame, nJ (ASAP7): CL2 decode, CL2 initial syndrome, fallback | MS whole iterations, realistic stop, ideal layer stop | A/B')
curve = []
for r in RB:
    ib, im, esc, fb, lay = E1[r]; eb = en('asap7', 'bf', r)/1e3; em = en('asap7', 'ms_d4', r)/1e3; ini = en('asap7', 'bf', r, ph=2)/1e3; ld = en('asap7', 'ms_d4', r, ph=2)/1e3; F = frames(W, 'ms_d4', r)
    A = ib*eb+ini+fb*em+esc*ld; Bn = im*em+ld; Br = F['avg_slots']/16*em+ld; Bi = lay/16*em+ld
    curve.append((r, ib*eb, ini, fb*em, A, Bn, Br, Bi, A/Bn, A/Br, A/Bi, (Bi/2-ini-fb*em-esc*ld)/ib/em)); print(r, *(f'{x:.3f}' for x in curve[-1][1:]))
# compounded corner, factors taken at 0.4% and applied to every RBER
ini0 = lambda **k: en('asap7', 'bf', '0.004', ph=2, **k); fb_ = worstb()/b0(); fi = ini0(tag='_nosdf', wl=1., tree=5.)*ini0(tag='_w2')/ini0()**2
def corner(c, fm): r, dec, ini, fb = c[:4]; return (dec*fb_+ini*fi+fb*fm)/(c[7]*fm)
f4 = m0(tag='_set', wl=.25, drop=('cmem',))/m0(); f3 = en('asap7', 'ms3_d4', '0.004', tag='_set', wl=.25, drop=('cmem',))/m0(); print('corner factors', fb_, fi, f4, f3)
for i, c in enumerate(curve): curve[i] = c+(corner(c, f4), corner(c, f3)); print('corner A/B ideal stop', c[0], 'MS 4-bit %.3f, 3-bit %.3f (3-bit with 4-bit iteration counts)' % curve[i][-2:])
with open(f'{OUT}/results.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow('setting,rber,cl2_pj_per_iter,ms_pj_per_iter,rho,evidence,note'.split(',')); w.writerows((n, r, f'{b:.1f}', f'{m:.1f}', f'{x:.4f}', e, t) for n, r, b, m, x, e, t in rows)
with open(f'{OUT}/energy_curve.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow('rber,cl2_decode_nj,cl2_init_nj,fallback_nj,A_nj,B_whole_iter_nj,B_realistic_stop_nj,B_ideal_layer_stop_nj,A_over_B_whole,A_over_B_realistic,A_over_B_ideal,rho_needed_for_half_ideal,corner_A_over_B_ms4,corner_A_over_B_ms3'.split(',')); w.writerows([[c[0]]+[f'{x:.4f}' for x in c[1:]] for c in curve])
H = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',')
def row(cid, dec, lib, r, metric, v, ev, note='', n='', **k):
    d = dict.fromkeys(H, ''); ms = dec == 'nms'; d.update(exp='e6', config_id=cid, code='C4', payload_bytes=4096, rate=.89, dv=4, Z=256, dec=dec, qm=4 if ms else '', qp=6 if ms else '', amp=7 if ms else '', num=12 if ms else '', iters=20, par='1 layer' if ms else '4 columns', D=4 if ms else 2, fclk_mhz=1000 if lib == 'asap7' else 400, lib=lib, channel='bsc', rber=r, metric=metric, value=v, n=n, seed=2100, evidence=ev, note=note); d.update(k); dse.append(d)
for lib in ('asap7', 'nangate45'):
    for cfg, dec, kw in (('bf', 'cl2', {}), ('ms_d4', 'nms', {}), ('ms_d4tc', 'nms', dict()), ('ms_d3', 'nms', dict(D=3)), ('ms3_d4', 'nms', dict(qm=3, qp=5, amp=3))):
        for r in RB:
            try: e = en(lib, cfg, r); _, T, A, area = collect(W, lib, cfg)
            except Exception: continue
            F = frames(W, cfg, r); it = F['avg_slots']/16 if dec == 'nms' else F['avg_iter']; row(cfg, dec, lib, r, 'energy_pj_per_iter', f'{e:.1f}', 'synth', 'sampled units, post-placement estimate, recorded toggles', F['frames'], **kw); row(cfg, dec, lib, r, 'cycles_per_iter', f"{T[(r, 1)]/F['frames']/it:.2f}", 'measured', '', F['frames'], **kw)
            row(cfg, dec, lib, r, 'energy_pj_per_frame_init', f'{en(lib, cfg, r, ph=2):.1f}', 'synth', 'load (MS) or load and initial syndrome (CL2)', F['frames'], **kw)
        try: row(cfg, dec, lib, '', 'area_um2', round(sum(collect(W, lib, cfg)[2].values())), 'synth', 'standard cells, sampled units scaled by count, no control', **kw)
        except Exception: pass
nm = {x[1]: x[4] for x in rows if x[0] == 'nominal'}; lo = min(x[4] for x in rows if not x[0].startswith('corner')); hi = max(x[4] for x in rows if not x[0].startswith('corner'))
for n, r, b, m, x, e, t in rows: row('rho:'+n, 'cl2+nms', 'nangate45' if 'Nangate' in n else 'asap7', r, 'rho', f'{x:.4f}', e, 'e(CL2)/e(MS) per iteration', **(dict(ci_lo=f'{lo:.4f}', ci_hi=f'{hi:.4f}') if n == 'nominal' and r == '0.004' else {}))
for c in curve: row('archA_vs_B', 'cl2+nms', 'asap7', c[0], 'energy_ratio_A_over_B', f'{c[10]:.4f}', 'modelled', 'against min-sum with ideal per-layer stop; E1 mean iterations')
with open(f'{OUT}/dse_rows.csv', 'w', newline='') as f: w = csv.DictWriter(f, H); w.writeheader(); w.writerows(dse)
