#!/usr/bin/env python3
"""results11.py WORK OUT : collects everything into OUT/results/*.csv|json: units, floorplan sweep, top-level timing, energy, system model cases, dse_rows.csv."""
import sys, json, csv, os, glob, subprocess
W, OUT = map(os.path.abspath, sys.argv[1:3]); H = os.path.dirname(os.path.abspath(__file__)); R = f'{OUT}/results'; os.makedirs(R, exist_ok=True); PY = sys.executable
run = lambda *x: subprocess.run([PY, *map(str, x)], capture_output=True, text=True, cwd=W)
open(f'{R}/units.csv', 'w').write(run(f'{H}/cmpunit.py', '.').stdout)
S = [json.loads(l) for l in open(f'{W}/top/sweep.jsonl')]; last = {(s['cfg'], s['tag'], s['open'], s.get('ldbits', 6) if s.get('ext') else 0): s for s in S}  # 0 = run without control and load nets
with open(f'{R}/floorplans.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow('config,floorplan,macro_blockage,load_bits_per_variable,area_um2,cell_fraction,wire_um,overflow,overflow_pct,mean_track_use,max_track_use,iterations'.split(','))
    for k, s in sorted(last.items(), key=lambda x: (x[0][0], x[0][2], x[1]['area'])): w.writerow([s['cfg'], s['tag'], 'open' if s['open'] else 'strict', k[3], round(s['area']), s['cell_frac'], round(s['wl_um']), round(s['overflow']), s['overflow_pct'], s['mean_use'], s['max'], int(s['iters'])])
json.dump({f'{k[0]}/{k[1]}/{"open" if k[2] else "strict"}/ld{k[3]}': dict(wire_mm=s['wl_mm'], dist_mean_um=s['dist_mean'], dist_max_um=s['dist_max']) for k, s in last.items()}, open(f'{R}/wire_by_bus.json', 'w'), indent=0)
T = {}
for p in glob.glob(f'{W}/top/*/*/sta.json'):
    t = json.load(open(p)); k = f"{t['cfg']}/{t['tag']}"
    if p.count('w2') or not k.endswith('8.64w'): T[k] = t
json.dump(T, open(f'{R}/top_timing.json', 'w'), indent=0)
E = {}
for c, t in json.load(open(f'{W}/pick.json')).items():
    for tag in t:
        r = run(f'{H}/energy11.py', '.', c, tag, '--open', '--json')
        if r.returncode: print(c, tag, r.stderr[-300:]); continue
        E[f'{c}/{tag}'] = json.loads(r.stdout)
json.dump(E, open(f'{R}/energy.json', 'w'), indent=0)
cs = json.load(open(f'{W}/cases.json'))  # case -> {ms, ms_e: energy key, ms_area_mm2, ms_fmax, bf_e, bf_area_mm2, bf_fmax, N}
out = {}
for n, c in cs.items():
    o = out[n] = dict(ms=c['ms'], N=c.get('N', [1, 6]), ms_extra_cycles=c.get('ms_extra_cycles', 0))
    for x in ('ms', 'bf'):
        if x+'_e' in c: e = E[c[x+'_e']]; o[x+'_in'] = dict(iter=e['iter'], load=e['load'], area_um2=c.get(x+'_area_um2', e['floorplan_mm2']*1e6), fmax=c[x+'_fmax'])
json.dump(out, open(f'{R}/cases.json', 'w'), indent=0); r = run(f'{H}/sys11.py', W, R, f'{R}/cases.json'); print(r.stdout, r.stderr[-500:])
rt = {}
for (c, t, o, l), s in last.items():
    if o and l: rt[f'{c}/{t}'] = 'routable' if s['overflow'] == 0 else 'marginally routable' if s['overflow_pct'] <= .1 else 'NOT routable'
rows = []; H_ = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',')
def add(c, metric, v, ev, note, rber='', fclk=''):
    ms = c.startswith('p4'); rows.append(dict(exp='e11', config_id=c, code='P20', payload_bytes=4096, rate=.8667, dv=4, Z=256, dec='nms' if ms else 'cl2', qm=4 if ms else '', qp=6 if ms else '', amp=7 if ms else '', iters=20, par={'p4f4': '1/4 layer', 'p4f4r': '1/4 layer', 'p4f4q': '1/4 layer', 'p4': '1 layer', 'p4r': '1 layer'}.get(c, '8 columns'), D=5 if c == 'p4f4q' else 4 if ms else '', fclk_mhz=fclk, lib='asap7', channel='bsc' if rber else '', rber=rber, metric=metric, value=f'{v:.6g}', evidence=ev, note=note))
for k, e in E.items():
    c, t = k.split('/'); n = f"floorplan {t} ({rt.get(k, 'NOT routable' if c == 'p4f4' else 'sensitivity run')}); routed units"+', global-route wire lengths'+('; units not routed: '+' '.join(e['est_units']) if e['est_units'] else '')
    add(c, 'energy_pj_per_iter', e['iter']*1e3, 'modelled', n, .004, 1000); add(c, 'energy_pj_load_per_frame', e['load']*1e3, 'modelled', n, .004, 1000); add(c, 'floorplan_um2', e['floorplan_mm2']*1e6, 'modelled', n); add(c, 'area_um2', e['cell_mm2']*1e6, 'synth', 'standard cells of the units, without repeaters and control')
for k, t in T.items():
    c, g = k.split('/'); ev = 'top-level STA, placement-based wires and inserted repeaters; '+('repeaters not legalised' if c != 'bp8' else 'legal placement'); add(c, 'fmax_mhz', t['fmax'], 'modelled', f'floorplan {g}; all paths incl. control; {ev}')
    d = min([v['slack'] for q, v in t['worst_endpoints'].items() if q != 'control.D' and v['start'] != 'control flop'] or [0]); add(c, 'fmax_data_mhz', 1e6/(1000-d), 'modelled', f'floorplan {g}; macro-to-macro data paths only; {ev}')
for r in csv.DictReader(open(f'{R}/system11.csv')):
    if r['case'].startswith('e9b'): continue
    for m, q in (('throughput_gbs', 'gbs'), ('energy_pj_per_bit', 'pj')): add(r['ms'], m, float(r[q]), 'modelled', f"case {r['case']}, arch {r['arch']}, {r['N']} x bp8", r['rber'])
with open(f'{OUT}/dse_rows.csv', 'w', newline='') as f: w = csv.DictWriter(f, H_, restval=''); w.writeheader(); w.writerows(rows)
print(len(rows), 'dse rows')
