#!/usr/bin/env python3
"""dse9.py WORK OUT : dse_rows.csv in the format of dse/README.md from res9.json, time9, perf8*.jsonl, verify.jsonl, system.csv and fair_ab.csv."""
import sys, json, csv, glob, os
from scipy.stats import beta
from units import *
W, OUT = sys.argv[1:3]; H = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(','); rows = []
J = json.load(open(f'{W}/res9.json')); RATE = {'C4': .8904, 'C4o': .8904, 'P20': .8667}; NAME = {'C4o': 'C4-orth'}
def par(c):
    C = CFG[c]; return (f"{C['geo'][3]} layer" if C['geo'][1] == 1 else f"1/{C['geo'][1]} layer") if C['kind'] == 'ms' else f"{C['pc']} columns"
def row(c, metric, value, **k):
    C = CFG[c]; ms = C['kind'] == 'ms'; r = dict(exp='e9b', config_id=c, code=NAME.get(C['code'], C['code']), payload_bytes=4096, rate=RATE[C['code']], dv=4, Z=256, dec='nms' if ms else 'cl2', qm=4 if ms else '', qp=6 if ms else '', amp=7 if ms else '', iters=20, par=par(c), D=C['geo'][0] if ms else '', fclk_mhz=1000, lib='asap7', metric=metric, value=f'{value:.6g}'); r.update(k); rows.append(r)
def cp(e, n): return dict(ci_lo=f'{beta.ppf(.025, e, n-e+1) if e else 0:.3g}', ci_hi=f'{beta.ppf(.975, e+1, n-e) if e < n else 1:.3g}', n=n, errors=e)
for c, o in J.items():
    ms = o['kind'] == 'ms'; row(c, 'area_um2', o['area_um2'], evidence='synth', note='placed standard cells of the sampled units scaled to the decoder; no control, no SRAM')
    for v in o['var']:
        for r, q in o['var'][v].items():
            if 'iter' in q: row(c, 'energy_pj_per_iter', q['iter']*1e3, rber=r, channel='bsc', evidence='synth', note=f'{v}; inter-unit wires and clock tree modelled')
            if 'load' in q: row(c, 'energy_pj_load_per_frame', q['load']*1e3, rber=r, channel='bsc', evidence='synth', note=v+('' if ms else '; includes the initial syndrome'))
    g = o['geom']
    if ms: row(c, 'cycles_per_iter', g['cyc_iter'], evidence='measured', note='one frame; exact schedule, confirmed in RTL')
    if ms and g.get('C', 1) > 1: row(c, 'cycles_per_iter_per_frame', g['cyc_iter']/g['C'], evidence='measured', note=f"{g['C']} interleaved frames")
    for k, t in (o.get('time') or {}).items():
        if k[0] == 'x': row(c, 'fmax_mhz', t['fmax_mhz'], evidence='synth' if k == 'x0' else 'modelled', note=f'worst register path inside and between units, inter-unit wire delay {k}')
for f in sorted(glob.glob(f'{W}/perf8*.jsonl')):
    for l in open(f):
        x = json.loads(l); r = x['r']; c = {2: 'b2', 4: 'b4', 8: 'b8'}[x['pc']]; k = dict(rber=r['rber'], channel='bsc', seed=x['seed'], evidence='measured'); nt = f"LUT {x['lut']}, reference model"
        row(c, 'fer_mc', r['fer'], note=nt+'; at most 20 iterations'+('; under 30 errors, indicative' if r['ferr'] < 30 else ''), **cp(r['ferr'], r['frames']), **k); row(c, 'avg_iters', r['avgit'], n=r['frames'], note=nt, **k)
S = f'{OUT}/system_pick.csv'
if os.path.exists(S):
    for x in csv.DictReader(open(S)):
        n = f"system {x['arch']}: 1 {x['ms']}"+(f" + {x['N']} {x['cl2']}" if x['arch'] == 'A' else '')+f", wire {x['wire']}"
        for m, k in (('throughput_gbs', 'gbs'), ('energy_pj_per_bit', 'pj'), ('area_um2_system', 'area'), ('latency_avg_ns', 'lat'), ('latency_worst_ns', 'worst')): row(x['ms'], m, float(x[k]), rber=x['rber'], channel='bsc', evidence='modelled', fclk_mhz=x['f_ms'], dec='nms' if x['arch'] == 'B' else 'cl2+nms', note=n)
if os.path.exists(f'{OUT}/fair_ab.csv'):
    for x in csv.DictReader(open(f'{OUT}/fair_ab.csv')): row(x['ms'], 'energy_ratio_a_over_b', float(x['A_over_B']), rber=x['rber'], channel='bsc', dec='cl2+nms', evidence='modelled', note=f"{x['cl2']} against {x['ms']}, {x['assumption']}")
with open(f'{OUT}/dse_rows.csv', 'w', newline='') as f: w = csv.DictWriter(f, H, restval=''); w.writeheader(); w.writerows(rows)
print(len(rows), 'rows')
