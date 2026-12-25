#!/usr/bin/env python3
"""rows.py : dse_rows.csv from results/. New metrics: fpga_lut, fpga_ff, fpga_bram36 (per test core, yosys), cycles_per_frame (RTL simulation), hours (plan, modelled at an assumed clock)."""
import json, csv, os
H = os.path.dirname(os.path.abspath(__file__))+'/..'; C = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',')
rate = {'P20': .8667, 'C4-orth': .8904}; rows = []; L = lambda f: [json.loads(l) for l in open(f'{H}/results/{f}')]
def add(**k): rows.append({**dict(exp='e10', payload_bytes=4096, dv=4, Z=256, dec='nms', qm=4, qp=6, amp=7, iters=20, rate=rate[k['code']]), **k})
def cp(k, n):
    from scipy.stats import beta; return (beta.ppf(.025, k, n-k+1) if k else 0), beta.ppf(.975, k+1, n-k)
for o in L('fer_compare.jsonl'):
    ch, r = ('bsc', o['p']) if o['p'] else ('tlc_MSB_t10_r3_symmetrised', round(sum(map(float, o['soft'].split(':')[1:])), 5))
    for m, k, n, s, note in (('model', o['fail_model'], o['frames_model'], o['seed_model'], 'E10 generator, ldpcsim stop rule'), ('hw', o['fail_hw_rule'], o['frames_model'], o['seed_model'], 'E10 generator, hardware stop rule'), ('ldpcsim', o['fail_ldpcsim'], o['frames_ldpcsim'], o['seed_ldpcsim'], 'frozen simulator')):
        lo, hi = cp(k, n); add(config_id=f'u8_{m}', code=o['code'], channel=ch, rber=r, metric='fer_mc', value='%.5g' % (k/n), ci_lo='%.4g' % lo, ci_hi='%.4g' % hi, n=n, errors=k, seed=s, evidence='measured', note=note)
for o in L('rtl_verify.jsonl'):
    if 'top' in o: continue
    add(config_id=f"core_F{o.get('F', 4)}", code=o['code'], par=f"1/{o.get('F', 4)}", channel='bsc' if not o['twe'] else 'soft', rber=o['p'] if not o['twe'] else '', metric='cycles_per_frame', value=o['cyc_per_frame'], n=o['frames'], errors=o['detected']+o['detected_res0'], seed=int(o['seed']), evidence='measured', note='RTL simulation incl. start and drain')
for k, s in json.load(open(H+'/results/synth.json')).items():
    c, F = k.split(' F='); [add(config_id=f'core_F{F}', code=c, par=f'1/{F}', lib='ultrascale+', metric=m, value=round(v), evidence='synth', note=n) for m, v, n in (('fpga_lut', s['lc']+s['lutram']+s['srl'], 'yosys, small LUTs paired, incl. LUT memories'), ('fpga_ff', s['ff'], 'yosys'), ('fpga_bram36', s['bram'], 'yosys'))]
for o in csv.DictReader(open(H+'/results/plan.csv')):
    if o['hours']: add(config_id=f"{o['cores']}xF{o['F']}_{o['device']}", code=o['code'], par=f"1/{o['F']}", lib=o['device'], fclk_mhz=o['clock_mhz'], channel='bsc', rber=float(o['rber'].rstrip('%'))/100, metric='hours', value=o['hours'], n=int(float(o['frames'])), evidence='modelled', note='clock assumed, no place and route')
w = csv.DictWriter(open(H+'/dse_rows.csv', 'w'), C, restval=''); w.writeheader(); w.writerows(rows); print(len(rows))
