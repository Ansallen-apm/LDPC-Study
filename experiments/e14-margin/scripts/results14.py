#!/usr/bin/env python3
"""results14.py WORK OUTDIR [engines]: collect the E14 results into OUTDIR/results and OUTDIR/dse_rows.csv ('engines' writes only results/engines.json, input of sys14.py)."""
import sys, json, csv, re, os
W, O = sys.argv[1:3]; R = f'{O}/results'; os.makedirs(R, exist_ok=True); B = f'{W}/top/bp8d/g4.32_12.96t'; M = f'{W}/top/p4f4d/g1.08_9.72w'; J = lambda f: json.load(open(f)); X5 = 'extra, after the limit'
E13 = J(f'{O}/../e13-close/results/engines.json')
V = [('bp8c', 'E13 final', '', f'{W}/top/bp8d/base/eval2.json', f'{W}/top/bp8d/base/rtr_e13.json', None), ('p4f4c', 'E13 final', '', f'{W}/top/p4f4d/base/eval2.json', f'{W}/top/p4f4d/base/rtr_e13.json', None),
     ('bp8d', 'run 5', X5, f'{B}/eval_i5.json', None, None), ('bp8d', 'run 6 (final)', X5, f'{B}/eval_i6.json', f'{B}/rtr_i6.json', f'{B}/rtb_i6.json'),
     ('p4f4d', 'run 4 (pre-registered final)', '', f'{M}/eval_i4.json', None, f'{M}/rtb_i4.json'), ('p4f4d', 'run 5 (slew-only repair)', X5, f'{M}/eval_i5.json', f'{M}/rtr_i5.json', f'{M}/rtb_i5.json')]
T = []
for c, r, lab, ev, rr, rb in V:
    e = J(ev)
    for src, f in (('placement estimate', ev), ('routed, default gr', rr), ('routed, bounded detours', rb)):
        if not f: continue
        for k, v in J(f)['rc'].items():
            if 'tree' in k and src == 'routed, default gr' and rb: continue
            s = src if ' ' not in k else ('own spanning trees' if 'tree' in k else src); T.append(dict(config=c, run=r, label=lab, parasitics=s, rc=k.split()[0], setup_ps=v['setup'], hold_ps=v['hold'], fmax_mhz=v['fmax'], slew_viol=v['slew_viol'], worst_slew=v['worst_slew'], cap_viol=v['cap_viol'], legal=e['legal']))
def g(c, r, p, k, f='fmax_mhz'): return next(t[f] for t in T if t['config'] == c and t['run'].startswith(r) and t['parasitics'] == p and t['rc'] == k)
pe = 'placement estimate'; rb = 'routed, bounded detours'; en = {'bp8d': J(f'{B}/energy_open.json'), 'p4f4d': J(f'{M}/energy_open.json')}
eng = lambda n, c, r, x: dict(name=n, iter=en[c]['iter'], load=en[c]['load'], area_um2=en[c]['floorplan_mm2']*1e6, fmax=g(c, r, pe, '1.0'), fmax_w110=g(c, r, pe, '1.1'), fmax_routed=g(c, r, rb, '1.0'), extra_cycles=x)
I = dict(ms=eng('p4f4d run 5', 'p4f4d', 'run 5', 7), bf=eng('bp8d run 6', 'bp8d', 'run 6', 1), e13_ms=dict(E13['ms'], fmax=g('p4f4c', 'E13', pe, '1.0')), e13_bf=dict(E13['bf'], fmax=g('bp8c', 'E13', pe, '1.0'))); json.dump(I, open(f'{R}/engines.json', 'w'), indent=1); json.dump(en, open(f'{R}/energy.json', 'w'), indent=1)
with open(f'{R}/timing.csv', 'w', newline='') as f: w = csv.DictWriter(f, T[0]); w.writeheader(); w.writerows(T)
if len(sys.argv) > 3: print(json.dumps(I)); [print(*t.values()) for t in T]; sys.exit()
H = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(','); D = []
def row(c, metric, value, ev, note='', **k):
    b = dict(exp='e14', config_id=c, code='P20', payload_bytes=4096, rate='0.8667', dv=4, Z=256, iters=20, lib='asap7', channel='bsc', metric=metric, value=value, evidence=ev, note=note)
    if c.startswith('bp8'): b.update(dec='cl2', par='8 columns')
    elif '+' in c: b.update(dec='hybrid', par=c)
    else: b.update(dec='minsum', qm=4, qp=6, amp=7, par='layer/4', D=5)
    b.update(k); D.append(b)
for t in T:
    n = f"{t['run']}; {t['label']+'; ' if t['label'] else ''}{t['parasitics']}, wire RC x{t['rc']}; slew and hold tables (M1); TT 0.7 V, no top detailed routing"
    for m, k in (('fmax_mhz', 'fmax_mhz'), ('hold_slack_ps', 'hold_ps'), ('max_slew_violations', 'slew_viol'), ('max_cap_violations', 'cap_viol')): row(t['config'], m, t[k], 'modelled', n)
for c, l in (('bp8d', f'run 6; {X5}'), ('p4f4d', f'run 5; {X5}; hold not closed')):
    e = en[c]; row(c, 'floorplan_mm2', round(e['floorplan_mm2'], 4), 'modelled', l); row(c, 'energy_pj_per_iter', round(e['iter']*1e3, 1), 'modelled', f'{l}; actual repeaters and clock tree; without control flops and logic', fclk_mhz=1000, rber=.004); row(c, 'energy_pj_load_per_frame', round(e['load']*1e3, 1), 'modelled', f'{l}; hard read', fclk_mhz=1000, rber=.004)
row('bp8d', 'energy_pj_per_iter', 1787.5, 'modelled', 'run 4 RTL = result within the 4 pre-registered iterations; limit 1749', fclk_mhz=1000, rber=.004)
F = {}
for l in open(f'{W}/top/sweep.jsonl'):
    o = json.loads(l)
    if o['cfg'] in ('bp8d', 'p4f4d'): F[(o['cfg'], o['tag'], o.get('reroute', ''))] = o
for (c, t, r), o in F.items():
    if t in ('g4.32_12.96t', 'g4.32_12.96tv', 'g1.08_9.72w', 'g1.08_9.72wv'): row(c, 'route_overflow_pct', o['overflow_pct'], 'modelled', f"own 2-D router, units use {'31/21' if t.endswith('v') else '20/15'} % of M4/M5; {'window limit '+r[2:]+', 40 iterations' if r else 'default search'}")
for f, lab in ((f'{O}/verify.jsonl', 'RTL'), (f'{O}/verify_placed.jsonl', 'placed top netlist + RTL units')):
    nt = ''
    for l in open(f):
        o = json.loads(l)
        if 'note' in o: nt = o['note']; continue
        row(o['config'], 'mismatch_frames', o['mismatch_frames'], 'measured', f'{lab} against reference model; {nt}; failing frames {o.get("fail", o["frames"]-o.get("ok", 0))}', n=o['frames'], errors=o['mismatch_frames'], seed=o['seed'], rber=o['rber'])
for x in csv.DictReader(open(f'{R}/system14.csv')):
    if not x['case'].startswith('E14'): continue
    c = f"p4f4d+{x['N']}xbp8d"
    for m, k in (('throughput_gbs', 'gbs'), ('energy_pj_per_bit', 'pj_bit')): row(c, m, x[k], 'modelled', f"{x['case']}; {X5}; p4f4d hold not closed; CL2 table {x['table']}; {x['mm2']} mm2; clocks {x['f_ms']}/{x['f_cl2']} MHz; escalation {x['esc']}", rber=x['rber'], fclk_mhz=x['f_cl2'])
with open(f'{O}/dse_rows.csv', 'w', newline='') as f: w = csv.DictWriter(f, H, restval=''); w.writeheader(); w.writerows(D)
print(len(D), 'rows')
