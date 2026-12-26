#!/usr/bin/env python3
"""results15.py WORK OUTDIR [engines]: collect the E15 results into OUTDIR/results and OUTDIR/dse_rows.csv ('engines' writes only results/engines.json, input of sys15.py)."""
import sys, json, csv, re, os
W, O = sys.argv[1:3]; R = f'{O}/results'; os.makedirs(R, exist_ok=True); B = f'{W}/top/bp8d/g4.32_12.96t'; M = f'{W}/top/p4f4d/g1.08_9.72w'; J = lambda f: json.load(open(f)); X5 = 'extra, after the limit'
E13 = J(f'{O}/../e13-close/results/engines.json')
PM = os.environ.get('MSRUN', 'i2')  # run of p4f4d that is reported as final
V = [(c, r, f'{d}/rt_{r}.json') for c, d in (('bp8d', B), ('p4f4d', M)) for r in ('i1', 'i3' if c == 'bp8d' else 'i2', 'i4' if c == 'bp8d' else 'i3', 'i4') if os.path.exists(f'{d}/rt_{r}.json')]; V = list(dict.fromkeys(V)); FIN = {'bp8d': 'i4', 'p4f4d': PM}
T = []
for c, r, f in V:
    e = J(f)
    for k, v in e['rc'].items(): T.append(dict(config=c, run=r, final=int(FIN[c] == r), rc=k.split()[0], T_min_ps=v['T_min'], fmax_mhz=v['fmax'], setup_ps_at_1000=v['setup'], hold_ps=v['hold'], slew_viol=v['slew_viol'], worst_slew=v['worst_slew'], cap_viol=v['cap_viol'], legal=e['legal'], overflow_20_15=e['overflow']['20/15'], overflow_31_21=e['overflow']['31/21'], wire_mm=round(e['router']['20/15']['wl_um']/1e3)))
g = lambda c, k, f='fmax_mhz': next(t[f] for t in T if t['config'] == c and t['final'] and t['rc'] == k); en = {'bp8d': J(f'{B}/energy_open.json'), 'p4f4d': J(f'{M}/energy_open.json')}; pw = {c: J(f'{W}/sim/g_{c}/power.json') for c in en}
CT = lambda c, p, w=('control logic', 'control flops', 'control clock gates', 'hold cells', 'control repeaters'): sum(pw[c][p].get(k, {'nJ': 0})['nJ'] for k in w)
eng = lambda c, x: dict(name=f'{c} {FIN[c]}', iter=en[c]['iter'], load=en[c]['load'], iter_control=CT(c, 'iter'), load_control=CT(c, 'load'), area_um2=en[c]['floorplan_mm2']*1e6, fmax=g(c, '1.0'), fmax_w110=g(c, '1.1'), extra_cycles=x)
I = dict(ms=eng('p4f4d', 7), bf=eng('bp8d', 1), e14_ms=J(f'{O}/../e14-margin/results/engines.json')['ms'], e14_bf=J(f'{O}/../e14-margin/results/engines.json')['bf']); json.dump(I, open(f'{R}/engines.json', 'w'), indent=1); json.dump(dict(bus=en, top_cells=pw, reps={c: J(f'{d}/bus.json') for c, d in (('bp8d', B), ('p4f4d', M))}), open(f'{R}/energy.json', 'w'), indent=1)
with open(f'{R}/timing.csv', 'w', newline='') as f: w = csv.DictWriter(f, T[0]); w.writeheader(); w.writerows(T)
if len(sys.argv) > 3: print(json.dumps(I)); [print(*t.values()) for t in T]; sys.exit()
H = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(','); D = []
def row(c, metric, value, ev, note='', **k):
    b = dict(exp='e15', config_id=c, code='P20', payload_bytes=4096, rate='0.8667', dv=4, Z=256, iters=20, lib='asap7', channel='bsc', metric=metric, value=value, evidence=ev, note=note)
    if c.startswith('bp8'): b.update(dec='cl2', par='8 columns')
    elif '+' in c: b.update(dec='hybrid', par=c)
    else: b.update(dec='minsum', qm=4, qp=6, amp=7, par='layer/4', D=5)
    b.update(k); D.append(b)
for t in T:
    n = f"iteration {t['run'][1:]}{' (final)' if t['final'] else ''}; every segment routed, wire RC x{t['rc']}; own 2-D router; TT 0.7 V; no false paths except static configuration"
    for m, k in (('fmax_mhz', 'fmax_mhz'), ('hold_slack_ps', 'hold_ps'), ('max_slew_violations', 'slew_viol'), ('max_cap_violations', 'cap_viol')): row(t['config'], m, t[k], 'modelled', n)
    if t['rc'] == '1.0':
        for k, u in (('overflow_20_15', '20/15'), ('overflow_31_21', '31/21')): row(t['config'], 'route_overflow_pct', t[k], 'modelled', f"iteration {t['run'][1:]}{' (final)' if t['final'] else ''}; all segments between repeaters, units use {u} % of M4/M5")
for c in en:
    e = en[c]; row(c, 'floorplan_mm2', round(e['floorplan_mm2'], 4), 'modelled', 'as E14')
    for m, p in (('energy_pj_per_iter', 'iter'), ('energy_pj_load_per_frame', 'load')):
        row(c, m, round(e[p]*1e3, 1), 'modelled', 'units, wires with the actual repeaters, clock tree; without control logic and control flops'+('; limit '+{'bp8d': '1749', 'p4f4d': '63900'}[c] if p == 'iter' else ''), fclk_mhz=1000, rber=.004)
        row(c, m.replace('energy', 'energy_control'), round(CT(c, p)*1e3, 1), 'modelled', 'control logic, control flops, their wires and repeaters (incl. load data), clock gates and hold cells at top level, zero-delay activity of the placed netlist', fclk_mhz=1000, rber=.004)
for f, lab in ((f'{O}/verify_placed.jsonl', 'placed top netlist + RTL units'),):
    nt = ''
    for l in open(f):
        o = json.loads(l)
        if 'note' in o: nt = o['note']; continue
        row(o['config'], 'mismatch_frames', o['mismatch_frames'], 'measured', f'{lab} against reference model; {nt}; failing frames {o.get("fail", o["frames"]-o.get("ok", 0))}', n=o['frames'], errors=o['mismatch_frames'], seed=o['seed'], rber=o['rber'])
for x in csv.DictReader(open(f'{R}/system15.csv')):
    if not x['case'].startswith('E15'): continue
    c = f"p4f4d+{x['N']}xbp8d"
    for m, k in (('throughput_gbs', 'gbs'), ('energy_pj_per_bit', 'pj_bit')): row(c, m, x[k], 'modelled', f"{x['case']}; CL2 table {x['table']}; {x['mm2']} mm2; clocks {x['f_ms']}/{x['f_cl2']} MHz; escalation {x['esc']}", rber=x['rber'], fclk_mhz=x['f_cl2'])
with open(f'{O}/dse_rows.csv', 'w', newline='') as f: w = csv.DictWriter(f, H, restval=''); w.writeheader(); w.writerows(D)
print(len(D), 'rows')
