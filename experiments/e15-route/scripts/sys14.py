#!/usr/bin/env python3
"""sys14.py SCRATCH OUT : 1+1 and 1+6 system numbers on E9b's system model (system9.py, imported unchanged) with E11 and E13 engine inputs and the per-frame
statistics of E12 for the old and the new CL2 table (SCRATCH/e12/stats). Same method as results/e11_check/sys_comb.py plus the measured extra cycles."""
import sys, json, copy, csv, os
B, OUT = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); R = f'{HERE}/../..'; sys.path.insert(0, f'{R}/e9b-dse-hw/scripts'); sys.argv = ['x', f'{B}/e9b', '/tmp']; import system9 as S
base = copy.deepcopy(S.J); rd = lambda f: [{k: int(v) for k, v in x.items()} for x in csv.DictReader(open(f))]; E11 = json.load(open(f'{R}/e11-pnr/results/cases.json'))['routed_all_paths']; I = json.load(open(f'{OUT}/engines.json')); ms, bf = I['ms'], I['bf']
def put(c, x):
    o = S.J[c] = copy.deepcopy(base[c]); v = o['var']['nominal']; r4 = dict(v['0.004'])
    for r in v:
        for k in ('iter', 'load'):
            if k in v[r]: v[r][k] *= x[k]/r4[k]
    o['area_um2'] = x['area_um2']; o['time']['x1']['fmax_mhz'] = x['fmax']
rows = []; slow = lambda x, f: dict(x, fmax=f)
for case, m_, b_, km, kb in (('E11', E11['ms_in'], E11['bf_in'], 0, 0), ('E13 (new timing model)', I['e13_ms'], I['e13_bf'], ms['extra_cycles'], bf['extra_cycles']), ('E14', ms, bf, ms['extra_cycles'], bf['extra_cycles']), ('E14 wires +10%', slow(ms, ms['fmax_w110']), slow(bf, bf['fmax_w110']), ms['extra_cycles'], bf['extra_cycles']), ('E14 routed lengths', slow(ms, ms['fmax_routed']), slow(bf, bf['fmax_routed']), ms['extra_cycles'], bf['extra_cycles'])):
    put('p4f4', m_); put('bp8', b_)
    for t in ('old', 'new'):
        for r in ('0.002', '0.004', '0.006', '0.008'):
            S.S.clear(); S.S[f'P20_pc8_{r}'] = rd(f'{B}/e12/stats/{t}_{r}.csv'); S.S[f'P20_pc4_{r}'] = rd(f'{B}/e12/stats/ms_{r}.csv'); m = S.ms_eng('p4f4', 'x1'); b = S.bf_eng('bp8', 'x1')
            m0, b0 = m['dec'], b['dec']; m['dec'] = lambda q: m0(q)+km; m['max'] += km; b['dec'] = lambda q: b0(q)+kb; b['max'] += kb
            for N in (1, 6): x = S.A(m, b, N, r); rows.append(dict(case=case, table=t, N=N, rber=r, f_ms=round(m['f']), f_cl2=round(b['f']), gbs=x['gbs'], mm2=x['area']/1e6, gbs_mm2=x['gbs']/x['area']*1e6, pj_bit=x['pj'], ms_util=x['util'], esc=x['esc'], lat_ns=x['lat']))
with open(f'{OUT}/system14.csv', 'w', newline='') as f: w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows({k: f'{v:.4g}' if isinstance(v, float) else v for k, v in x.items()} for x in rows)
for x in rows: print(x['case'], x['table'], f"1+{x['N']}", x['rber'], f"{x['gbs']:.1f} GB/s {x['mm2']:.2f} mm2 {x['pj_bit']:.3f} pJ/bit util {x['ms_util']:.2f} esc {x['esc']:.4f}")
