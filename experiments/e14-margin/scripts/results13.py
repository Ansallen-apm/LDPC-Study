#!/usr/bin/env python3
"""results13.py WORK OUTDIR: collect the E13 results into OUTDIR/results and OUTDIR/dse_rows.csv."""
import sys, json, csv, re, os
W, O = sys.argv[1:3]; R = f'{O}/results'; T = {'bp8c': 'g4.32_12.96r', 'p4f4c': 'g1.08_9.72w'}; jl = lambda f: [json.loads(l) for l in open(f)]
sta = {c: json.load(open(f'{W}/top/{c}/{t}/sta_f.json')) for c, t in T.items()}; first = {'bp8c iteration 1 (no skew)': f'{W}/top/bp8c/g4.32_12.96/sta_i0.json', 'bp8c iteration 2 (synd clock skew)': f'{W}/top/bp8c/g4.32_12.96/sta_i1.json', 'bp8c iteration 3 = final (all units routed, new phase size)': f'{W}/top/bp8c/{T["bp8c"]}/sta_f.json', 'p4f4c iteration 2 (legal repeaters, hold repair)': f'{W}/top/p4f4c/{T["p4f4c"]}/sta_i1.json', 'p4f4c final (all units routed)': f'{W}/top/p4f4c/{T["p4f4c"]}/sta_f.json'}
json.dump({k: json.load(open(f)) for k, f in first.items() if os.path.exists(f)}, open(f'{R}/top_timing.json', 'w'), indent=1)
en = {c: json.load(open(f'{W}/top/{c}/{t}/energy_open.json')) for c, t in T.items()}; json.dump(en, open(f'{R}/energy.json', 'w'), indent=1)
F = []
for l in open(f'{W}/top/sweep.jsonl'):
    o = json.loads(l); use = '31/21' if o['tag'].endswith('v') else '20/15'
    if o['tag'] in ('g4.32_12.96', 'g4.32_12.96v'): note = 'bp8c before bf_phase was routed (phase 78.2 um wide)'
    else: note = ''
    F.append(dict(cfg=o['cfg'], tag=o['tag'], unit_use_M4_M5=use, area_mm2=round(o['area']/1e6, 4), cell_frac=o['cell_frac'], wl_m=round(o['wl_um']/1e6, 2), overflow_pct=o['overflow_pct'], max_use=o['max'], iters=int(o['iters']), note=note))
F = list({(x['tag'], x['unit_use_M4_M5'], x['cfg']): x for x in F}.values())  # last run of each floorplan
with open(f'{R}/floorplans.csv', 'w', newline='') as f: w = csv.DictWriter(f, F[0]); w.writeheader(); w.writerows(F)
U = []
for c, us in (('bp8c', ('bf_slice0_0', 'bf_phase')), ('p4f4c', ('ms_cnu0', 'ms_cmem0', 'ms_col35', 'ms_col37'))):
    for u in us:
        p = f'{W}/impl/{c}/{u}'; t = open(f'{p}/rcx.log').read(); s = re.findall(r'worst slack (\S+)', t); fp = re.search(r'-die_area "0 0 (\S+) (\S+)"', open(f'{p}/fp.tcl').read()); B = json.load(open(f'{p}/bnd.json')); g = lambda k, n: [max(x[0] for q, x in B[k].items() if q.split('[')[0] == n)]
        U.append(dict(cfg=c, unit=u, die_um=f'{float(fp[1]):.2f}x{float(fp[2]):.2f}', cell_um2=re.findall(r'Design area (\S+)', t)[-1], drc=0, setup_ps=s[0], hold_ps=s[1], reg2reg_ps=B['r2r'], out_ps=' '.join(f'{n}:{g("out", n)[0]:.0f}' for n in dict.fromkeys(q.split('[')[0] for q in B['out'])), inp_setup_ps=' '.join(f'{n}:{g("inp", n)[0]:.0f}' for n in dict.fromkeys(q.split('[')[0] for q in B['inp']))))
with open(f'{R}/units.csv', 'w', newline='') as f: w = csv.DictWriter(f, U[0]); w.writeheader(); w.writerows(U)
H = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(','); D = []
def row(c, metric, value, ev, note='', **k):
    b = dict(exp='e13', config_id=c, code='P20', payload_bytes=4096, rate='0.8667', dv=4, Z=256, iters=20, lib='asap7', channel='bsc', metric=metric, value=value, evidence=ev, note=note)
    if c == 'bp8c': b.update(dec='cl2', par='8 columns')
    elif c == 'p4f4c': b.update(dec='minsum', qm=4, qp=6, amp=7, par='layer/4', D=5)
    else: b.update(dec='hybrid', par=c)
    if 'f' in k: k['fclk_mhz'] = k.pop('f')
    b.update(k); D.append(b)
for c in T:
    s, e, fl = sta[c], en[c], [x for x in F if x['cfg'] == c and x['tag'].rstrip('v') == T[c]]
    row(c, 'fmax_mhz', s['fmax'], 'modelled', 'post-CTS top STA incl. control paths, routed units, placement-based wire RC, TT 0.7 V; no top detailed routing'); row(c, 'hold_slack_ps', s['C']['hold'], 'modelled', 'after hold repair', f=1000)
    row(c, 'floorplan_mm2', round(e['floorplan_mm2'], 4), 'modelled'); [row(c, 'route_overflow_pct', x['overflow_pct'], 'modelled', f'own 2-D router, units use {x["unit_use_M4_M5"]} % of M4/M5') for x in fl]
    row(c, 'energy_pj_per_iter', round(e['iter']*1e3, 1), 'modelled', 'routed units with extracted parasitics, routed wire lengths; without control flops', f=1000, rber=.004); row(c, 'energy_pj_load_per_frame', round(e['load']*1e3, 1), 'modelled', 'hard read', f=1000, rber=.004)
for f, lab in ((f'{O}/verify.jsonl', 'RTL'), (f'{O}/verify_placed.jsonl', 'placed top netlist + RTL units')):
    nt = ''
    for o in jl(f):
        if 'note' in o: nt = o['note']; continue
        c = o['config']; row(c, 'mismatch_frames', o['mismatch_frames'], 'measured', f'{lab} against reference model; {nt}; soft load {o.get("soft", 0)}; failing frames {o.get("fail", o["frames"]-o.get("ok", 0))}', n=o['frames'], errors=o['mismatch_frames'], seed=o['seed'], rber=o['rber']); row(c, 'avg_cycles_per_frame', o['avg_cycles'], 'measured', f'{lab}; without load; {nt}; soft load {o.get("soft", 0)}', n=o['frames'], seed=o['seed'], rber=o['rber'])
for x in csv.DictReader(open(f'{R}/system13.csv')):
    if x['case'] != 'E13': continue
    c = f"p4f4c+{x['N']}xbp8c"
    for m, k in (('throughput_gbs', 'gbs'), ('energy_pj_per_bit', 'pj_bit')): row(c, m, x[k], 'modelled', f"CL2 table {x['table']}; {x['mm2']} mm2; clocks {x['f_ms']}/{x['f_cl2']} MHz; escalation {x['esc']}", rber=x['rber'], f=x['f_cl2'])
with open(f'{O}/dse_rows.csv', 'w', newline='') as f: w = csv.DictWriter(f, H, restval=''); w.writeheader(); w.writerows(D)
print(len(D), 'rows'); [print(x) for x in F]; [print(x) for x in U]
