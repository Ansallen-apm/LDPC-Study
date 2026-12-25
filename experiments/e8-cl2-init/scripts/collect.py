#!/usr/bin/env python3
"""collect.py WORK LIB CONFIG [TAG]: scale the sampled units to the full Z=256 decoder. Returns/prints pJ per frame and per iteration.
Terms: cell = internal+switching inside the placed units (OpenSTA); inp = nets driven by unit inputs (pin+estimated wire, recorded toggles),
incl. the unit clock root; tree = clock distribution above the units (modelled); glob = wires between units (modelled); leak."""
import sys, json, re, os, math, collections
from units import *
KIND = {'ms': dict(cols='iter16'), 'bf': dict(cols='iter')}
def steiner(k): return {1: .667, 2: .667+.33, 3: 1.2, 4: 1.4}.get(k, .7124*math.sqrt(k+1))  # mean RSMT length / sqrt(area), k sinks, random placement
def tot(txt):
    m = re.findall(r'^Total\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+100', txt, re.M); s = re.findall(r'^Sequential\s+(\S+)\s+(\S+)', txt, re.M)
    return [tuple(map(float, x)) for x in m]
def collect(W, lib, cfg, tag='', util=.65, wl=.5, rep=1.3, tree=1.0, repl=None, cw=None, fanlen=True):
    C = CFG[cfg]; U, j = units(C['kind'], f"{W}/gen/{C['tab']}.svh", C); V = .7 if lib == 'asap7' else 1.1; cw = cw or (.1658 if lib == 'asap7' else .104)  # fF/um
    R = collections.defaultdict(lambda: collections.defaultdict(float)); A = collections.defaultdict(float); outt = {}; T = {}; seen = collections.defaultdict(float)
    avail = {n: u for n, u in U.items() if os.path.exists(f"{W}/impl/{lib}/{cfg}/{u.get('same', n)}/{n}{tag}.jobs.json")}
    full = collections.Counter(); got = collections.Counter()
    for n, u in U.items(): full[u['grp']] += u['count']
    for n, u in avail.items(): got[u['grp']] += u['count']
    gr = collections.Counter()  # per rber: only units that were simulated at that rber are scaled up
    for n, u in avail.items():
        for r in {x[0] for x in json.load(open(f"{W}/impl/{lib}/{cfg}/{u.get('same', n)}/{n}{tag}.jobs.json"))['jobs']}: gr[(r, u['grp'])] += u['count']
    if set(full) != set(got): raise FileNotFoundError(f'{lib} {cfg}{tag}: no result for {set(full)-set(got)}')
    for n, u in avail.items():
        d = f"{W}/impl/{lib}/{cfg}/{u.get('same', n)}"; J = json.load(open(f'{d}/{n}{tag}.jobs.json'))['jobs']; P = tot(open(f'{d}/{n}_pwr{tag}.log').read()); assert len(P) == len(J), n
        k = u['count']*full[u['grp']]/got[u['grp']]; A[u['grp']] += k*float(re.findall(r'Design area (\S+)', open(f'{d}/place.log').read())[-1])
        cap = {}
        for b in re.split(r'(?m)^Net ', open(f'{d}/{n}{tag}_ports.txt').read())[1:]:
            cap[b.split('\n')[0].strip()] = max(map(float, re.search(r'Total capacitance: (\S+)', b)[1].split('-')))
        for (r, ph, f, cyc), p in zip(J, P):
            k = u['count']*full[u['grp']]/gr[(r, u['grp'])]; act = {}
            for l in open(f):
                if l[0] != '#': q = l.rsplit(' ', 4); act[q[0]] = int(q[1+2*(ph-1)])
            e = R[(r, ph)]; g = u['grp']
            e[g+'.cell'] += k*(p[0]+p[1])*1e3*cyc  # W at 1 ns -> pJ/cycle
            ck = .5*cap.get('clk', 0)*act.get('clk', 0)*V*V*1e-3; e[g+'.inp'] += k*(sum(.5*cap.get(x, 0)*t*V*V*1e-3 for x, t in act.items() if x in cap and x != 'clk')); e[g+'.clkroot'] += k*ck
            e['leak_mW'] += k*p[2]*1e3; T[(r, ph)] = cyc
            for x, w, _ in u['out']:
                t = sum(v for y, v in act.items() if y == x or y.startswith(x+'[')); outt.setdefault((r, ph), collections.Counter())[(g, x)] += k*t
    area = sum(A.values())/util
    fan = {('col', 'q'): j['ms_col_lanes'], ('lane', 'q'): None, ('cnu', 'l'): j['ms_col_lanes'], ('synd', 'q'): j['bf_layer_lanes'], ('flane', 'q'): None, ('slice', 'flip'): 4}
    if C['kind'] == 'bf': # E8: flip nets also reach the layers of the constant-shift lanes; with DMX a lane has one short net per layer
        fx, li, dv = j['bf_fix'], j['bf_lane_inputs'], j['dv_slot']; e0 = [sum(dv[:p]) for p in range(4)]; rl = [li[e] for e in range(j['NE']) if not fx[e]]
        fo = [sum(li[e] if fx[e] else 1 for e in range(e0[p], e0[p]+dv[p])) for p in range(4)]
    avg = lambda f: sum(map(steiner, f))/len(f)
    lens = {('col', 'q'): avg(j['ms_col_lanes']), ('lane', 'q'): steiner(1), ('cnu', 'l'): avg([len([1])]*1) if 0 else steiner(4), ('synd', 'q'): avg(j['bf_layer_lanes']), ('flane', 'q'): steiner(round(sum(j['bf_layer_lanes'])/j['NE'])), ('slice', 'flip'): steiner(4)}
    if C['kind'] == 'bf':
        lens[('flane', 'q')] = steiner(1) if C.get('DMX') else steiner(round(sum(rl)/len(rl))); lens[('slice', 'flip')] = avg(fo) if any(fx) else steiner(4)
        for N in range(1, 9): lens[(f'zlane{N}', 'q')] = steiner(1)
        lens[('synd', 'q')] = avg(j['bf_layer_lanes'])
    if C['kind'] == 'ms': lens[('cnu', 'l')] = steiner(round(sum(j['ms_lane_inputs'])/j['W']))  # every lane result is broadcast to the columns it can reach
    for key, c in outt.items():
        for (g, x), t in c.items():
            if (g, x) in lens: R[key]['glob.'+g+'.'+x] = .5*t*cw*lens[(g, x)]*wl*rep*math.sqrt(area)*V*V*1e-3
        R[key]['tree'] = tree*sum(v for k_, v in R[key].items() if k_.endswith('.clkroot'))
    return R, T, A, area
def frames(W, cfg, r): return json.load(open(f'{W}/dump/{cfg}/{r}/frames.json'))
def summary(W, lib, cfg, tcyc=None, **k):
    R, T, A, area = collect(W, lib, cfg, **k); out = {}
    for (r, ph), e in R.items():
        F = frames(W, cfg, r); nf = F['frames']; it = F['avg_slots']/16*nf if F['dec'] == 'ms' else F['avg_iter']*nf; dyn = sum(v for x, v in e.items() if x != 'leak_mW')
        tc = tcyc or (1.0 if lib == 'asap7' else 2.5); out[(r, ph)] = dict(dyn_frame=dyn/nf, dyn_iter=dyn/it, leak_iter=e['leak_mW']*T[(r, ph)]*tc/it, cyc_iter=T[(r, ph)]/it, parts={x: v/it for x, v in e.items() if x != 'leak_mW'}, it=it/nf)
    return out, A, area
if __name__ == '__main__':
    W, lib, cfg = sys.argv[1:4]; tag = sys.argv[4] if len(sys.argv) > 4 else ''; O, A, area = summary(W, lib, cfg, tag=tag)
    print('cell area um2', {k: round(v) for k, v in A.items()}, 'total', round(sum(A.values())), 'placed', round(area))
    for k, v in O.items():
        print(k, {x: round(y, 2) for x, y in v.items() if x != 'parts'}); print('    ', {x: round(y, 1) for x, y in sorted(v['parts'].items(), key=lambda q: -q[1]) if y > .05})
