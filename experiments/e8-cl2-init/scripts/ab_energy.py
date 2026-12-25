#!/usr/bin/env python3
"""ab_energy.py E8_ENERGY.csv [--ms e0.002,e0.004,e0.006] [--msload l] [--fb it] [--it-ms ...] [--lay ...]
Energy per frame of architecture A (CL2 first, min-sum fallback) and B (min-sum only). Min-sum energy per iteration is an input:
  E_A = it_CL2*e_CL2 + e_init + fb*e_MS + esc*e_load       E_B = (layers/16)*e_MS + e_load   (ideal per-layer stop, as in E6)
All in nJ. Defaults: E6 min-sum (old check node) and the E1 averages used by E6. For another check node pass its --ms (nJ per 16 layers), and,
if its convergence differs, --lay (mean executed layers in B) and --fb (min-sum iterations per input frame spent on escalated frames)."""
import argparse, csv
f3 = lambda s: [float(x) for x in s.split(',')]*(1 if ',' in s else 3)
a = argparse.ArgumentParser(); a.add_argument('csv'); a.add_argument('--ms', type=f3, default=[89.622, 93.727, 102.479]); a.add_argument('--msload', type=f3, default=[5.5974, 5.5782, 5.6169])
a.add_argument('--it', type=f3, default=[3.1, 4.6, 10.0]); a.add_argument('--esc', type=f3, default=[1e-4, 2e-5, 1.1e-2]); a.add_argument('--fb', type=f3, default=[0, 0, .08]); a.add_argument('--lay', type=f3, default=[23.6, 36.9, 58.4]); a.add_argument('--out'); a = a.parse_args()
rows = [['config', 'rber', 'cl2_decode_nj', 'init_nj', 'fallback_nj', 'A_nj', 'B_ideal_nj', 'A_over_B', 'init_share', 'rho']]; RB = ['0.002', '0.004', '0.006']
for x in csv.DictReader(open(a.csv)):
    i = RB.index(x['rber']); d = a.it[i]*float(x['decode_nj_per_iter']); ini = float(x['init_nj']); fb = a.fb[i]*a.ms[i]+a.esc[i]*a.msload[i]; A = d+ini+fb; B = a.lay[i]/16*a.ms[i]+a.msload[i]
    rows.append([x['config'], x['rber']]+[f'{v:.4f}' for v in (d, ini, fb, A, B, A/B, ini/A, float(x['decode_nj_per_iter'])/a.ms[i])])
for r in rows: print(' '.join(f'{v:>13s}' for v in r))
if a.out: csv.writer(open(a.out, 'w', newline='')).writerows(rows)
