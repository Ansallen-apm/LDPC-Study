#!/usr/bin/env python3
"""plan.py : resources per core (from results/synth.json) and hours per test point and board. Writes results/plan.csv and prints the tables of REPORT.md.
Everything here is an ESTIMATE except the cell counts (yosys) and the cycles per frame (measured in RTL simulation / software twin)."""
import json, os, math, csv
H = os.path.dirname(os.path.abspath(__file__))+'/..'; S = json.load(open(H+'/results/synth.json'))
# LUT, FF, RAMB36, SLRs: AMD DS891 / XMP103 (UltraScale+ overview and product selection guide)
DEV = {'KU5P': (216960, 433920, 480, 1, 'KCU116'), 'ZU7EV': (230400, 460800, 312, 1, 'ZCU104/106'), 'ZU9EG': (274080, 548160, 912, 1, 'ZCU102'), 'VU9P': (1182240, 2364480, 2160, 3, 'VCU118'), 'VU37P': (1303680, 2607360, 2016, 3, 'VCU128／U280 級'), 'VU13P': (1728000, 3456000, 2688, 4, 'U250 級')}
UT = 0.70  # highest LUT share a core set may take in one SLR; FF 0.7, BRAM 0.8
def lut(s): return s['lc']+s['lutram']+s['srl']   # paired estimate + memory LUTs
def lutmax(s): return s['luts']+s['lutram']+s['srl']
def fit(s, d, l): L, F, B, n, _ = DEV[d]; return n*min(int(UT*L/n//l(s)), int(.7*F/n//s['ff']), int(.8*B/n//s['bram']))
# cycles per frame at the test points: (slots + 4 load slots) * F; slots from the software twin (bit-exact), +2% scheduling loss seen in RTL simulation
PT = [('M1', 'P20', '0.75%', 9.2e10, 89.34), ('S1', 'P20', '0.85%', 1e10, 104.2), ('M2', 'C4-orth', '0.55%', 9.2e10, 67.78), ('S2', 'C4-orth', '0.60%', 9.2e10, 74.19)]
rows = []
if __name__ == '__main__':
    print('| core | LUT（配對估計／cell 上限） | 其中 LUTRAM | FF | RAMB36 | frames/s @150 MHz，M1／M2 |'); print('|---|---|---|---|---|---|')
    for k, s in S.items():
        F = s['F']; fps = {p[0]: 150e6/((p[4]+4)*F*1.02) for p in PT}; print(f"| {k} | {lut(s)/1e3:.0f}k／{lutmax(s)/1e3:.0f}k | {s['lutram']/1e3:.0f}k | {s['ff']/1e3:.0f}k | {s['bram']:.0f} | {fps['M1']/1e3:.0f}k／{fps['M2']/1e3:.0f}k |")
    print()
    for f in (150, 200):
        print(f'| 元件（{f} MHz） | F=4 cores（保守） | F=8 cores（保守） | 採用 | M1 | S1 | M2 | S2 | 四點合計 |'); print('|---|---|---|---|---|---|---|---|---|')
        for d in DEV:
            n = {F: fit(S[f'P20 F={F}'], d, lut) for F in (4, 8)}; m = {F: fit(S[f'P20 F={F}'], d, lutmax) for F in (4, 8)}; b = max((4, 8), key=lambda F: n[F]/F); t = []
            for p in PT: h = p[3]*(p[4]+4)*b*1.02/(f*1e6*max(n[b], 1e-9))/3600; t.append(h); rows.append(dict(device=d, clock_mhz=f, F=b, cores=n[b], point=p[0], code=p[1], rber=p[2], frames=p[3], hours=round(h, 1) if n[b] else ''))
            print(f"| {d}（{DEV[d][4]}） | {n[4]}（{m[4]}） | {n[8]}（{m[8]}） | {n[b]}×F={b} | "+' | '.join(f'{x:.0f} h' for x in t)+f' | {sum(t)/24:.1f} 天 |' if n[b] else f'| {d} | 放不下 |')
        print()
    w = csv.DictWriter(open(H+'/results/plan.csv', 'w'), rows[0].keys()); w.writeheader(); w.writerows(rows)
