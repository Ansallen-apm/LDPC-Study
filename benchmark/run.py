#!/usr/bin/env python3
"""Benchmark v1 runner. Every decoder/code parameter is an option; see README.md.
Example: python3 run.py --code ../sim/codes/C4.txt --amp 5 --out amp5.csv --groups hard,soft,low,mismatch"""
import argparse, csv, json, math, os, subprocess, sys
from scipy.stats import beta
H = os.path.dirname(os.path.abspath(__file__)); SIM = os.path.join(H, '..', 'sim')
HARD = [.0050, .0060, .0065, .0070, .0075, .0080, .0085]; LOW = [.0020, .0040]
SOFT = [.0110, .0120, .0130, .0135, .0140, .0145, .0150, .0155]
PAGES = ['tlc_MSB', 'tlc_CSB', 'tlc_LSB', 'qlc_b0', 'qlc_b3']
FIELDS = 'exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',')

def cp(k, n): return (beta.ppf(.025, k, n-k+1) if k else 0., beta.ppf(.975, k+1, n-k) if k < n else 1.)

def cross(pts, target):
    """RBER (or MI) where FER crosses target: log-linear between the first bracketing pair with >=10 errors on each side."""
    p = [(x, k/n) for x, k, n in sorted(pts) if k >= 10 and k < n]
    for (x0, f0), (x1, f1) in zip(p, p[1:]):
        if min(f0, f1) <= target <= max(f0, f1) and f0 != f1:
            return x0 + (x1-x0)*(math.log(target)-math.log(f0))/(math.log(f1)-math.log(f0))
    return None

def main():
    a = argparse.ArgumentParser()
    a.add_argument('--sim', default=os.path.join(SIM, 'ldpcsim'), help='any binary with the ldpcsim "sim" interface')
    a.add_argument('--code', default=os.path.join(SIM, 'codes', 'C4.txt')); a.add_argument('--dec', default='nms')
    for k, v in dict(qm=4, qp=6, amp=7, num=12, iters=20, seed=1001, threads=1, errs=100, frames=20000).items(): a.add_argument('--'+k, type=int, default=v)
    a.add_argument('--payload', type=int, default=4096); a.add_argument('--pages', default=','.join(PAGES))
    a.add_argument('--groups', default='hard,soft,low,mismatch'); a.add_argument('--extra', default='', help='extra decoder options, passed through')
    a.add_argument('--id', default=''); a.add_argument('--out', required=True)
    o = a.parse_args()
    mb, nb, Z, *ent = map(int, open(o.code).read().split()); edges = sum(e >= 0 for e in ent)
    name = os.path.splitext(os.path.basename(o.code))[0]
    base = dict(exp='bench_v1', code=name, payload_bytes=o.payload, dv=round(edges/nb, 3), Z=Z, dec=o.dec, qm=o.qm, qp=o.qp, amp=o.amp, num=o.num, iters=o.iters, seed=o.seed, evidence='measured')
    base['config_id'] = o.id or f'{name}-{o.dec}-qm{o.qm}qp{o.qp}a{o.amp}n{o.num}i{o.iters}'
    rows = []
    def add(channel, d, metric, value, lo='', hi='', note='', **kw):
        rows.append({**base, 'rate': d.get('rate', ''), 'channel': channel, 'rber': d.get('rber', ''), 'mi': d.get('mi', ''), 'metric': metric, 'value': value,
                     'ci_lo': lo, 'ci_hi': hi, 'n': d.get('frames', ''), 'errors': d.get('ferr', ''), 'note': note, **kw})
    def sim(channel, chan, frames):
        cmd = [o.sim, 'sim', '--code', o.code, *chan, '--dec', o.dec] + sum([[f'--{k}', str(getattr(o, k))] for k in ('qm', 'qp', 'amp', 'num', 'iters', 'seed', 'threads', 'errs')], []) + ['--frames', str(frames)] + o.extra.split()
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode: sys.exit(f'{" ".join(cmd)}\n{r.stderr}')
        d = json.loads(r.stdout.strip().splitlines()[-1]); lo, hi = cp(d['ferr'], d['frames'])
        add(channel, d, 'fer_mc', d['fer'], f'{lo:.3g}', f'{hi:.3g}', 'indicative: <30 errors' if d['ferr'] < 30 else '')
        add(channel, d, 'avg_iters', d['avgit']); add(channel, d, 'iters_p999', d['it999'])
        if d['undetected']: add(channel, d, 'undetected', d['undetected'])
        print(f"{channel:28s} rber={d['rber']:.4f} mi={d['mi']:.4f} fer={d['fer']:.2e} ({d['ferr']}/{d['frames']}) it={d['avgit']}", flush=True)
        return d
    def sweep(channel, chans):
        pts, d = [], {}
        for ch in chans:
            d = sim(channel, ch, o.frames); pts.append((d['rber'], d['mi'], d['ferr'], d['frames']))
            if d['fer'] > .3: break
        for i, k in ((0, 'rber_at_fer1e-2'), (1, 'mi_at_fer1e-2')):
            v = cross([(p[i], p[2], p[3]) for p in pts], 1e-2)
            add(channel, {'rate': d['rate']}, k, 'not bracketed' if v is None else f'{v:.6f}', note='log-linear interpolation')
    f = lambda n: ['--chan', 'file', '--dmc', os.path.join(SIM, 'channels', n+'.dmc')]
    g = o.groups.split(','); pages = o.pages.split(',')
    if 'hard' in g: sweep('bsc', [['--p', str(p)] for p in HARD])
    if 'low' in g:
        for p in LOW: sim('bsc', ['--p', str(p)], o.frames)
    if 'soft' in g:
        for pg in pages: sweep(pg+'_t10_r3', [f(f'{pg}_t10_r3_{r:.4f}') for r in SOFT])
    if 'mismatch' in g:
        for pg in pages:
            for m in ('stale', 'llrfix', 'recal'): sim(f'{pg}_ret0.30_{m}', f(f'{pg}_ret0.30_{m}'), min(o.frames, 4000))
    with open(o.out, 'w', newline='') as fo: w = csv.DictWriter(fo, FIELDS); w.writeheader(); w.writerows(rows)
if __name__ == '__main__': main()
