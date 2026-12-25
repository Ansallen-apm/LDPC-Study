#!/usr/bin/env python3
"""time9.py WORK CONFIG... : slack at 1 GHz of register-to-register paths inside and across the sampled units (ASAP7, placement estimate).
Worst output arrival of a unit = input delay of the unit it drives, plus wire delay = 0.4 ps/um * mean source-sink distance of the E6 wire model
(latches: slack is taken at flops and outputs only, so time borrowing in the low-phase latches is allowed)
(sqrt(placed area)/3) * k for k = 0, .5, 1, 2. Control decoding is excluded, as in E7. One JSON line per config."""
import sys, os, re, json, subprocess, math
from units import *; from collect import collect
W = os.path.abspath(sys.argv[1]); PER = 1000; PS = .4; ORFS = os.environ.get('ORFS', W+'/../git/orfs')
env = dict(os.environ, LD_LIBRARY_PATH=f'{W}/mamba/envs/or/lib', PYTHONHOME=f'{W}/mamba/envs/or', TCL_LIBRARY=f'{W}/mamba/envs/or/lib/tcl8.6', QT_QPA_PLATFORM='offscreen'); PL = f'{ORFS}/flow/platforms/asap7'
memo = {}
def sta(d, delays, outs):
    key = (d, tuple(sorted((k, round(v, 1)) for k, v in delays.items())), tuple(outs))
    if key in memo: return memo[key]
    t = f'read_lef {PL}/lef/asap7_tech_1x_201209.lef\nread_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef\nread_liberty {W}/lib/asap7/sta.lib\nread_db {d}/unit.odb\ncreate_clock -name c -period {PER} [get_ports clk]\nset_input_delay 0 -clock c [all_inputs]\nset_output_delay 0 -clock c [all_outputs]\nsource {PL}/setRC.tcl\nestimate_parasitics -placement\n'
    for b, v in delays.items(): t += f'set_input_delay {v} -clock c [get_ports {{{b}[*]}}]\n'
    t += 'puts "W"\ncatch {report_checks -path_delay max -format end -group_count 1 -to [all_registers -data_pins -edge_triggered]}\nreport_checks -path_delay max -format end -group_count 1 -to [all_outputs]\n' + ''.join(f'puts "O {o}"\nreport_checks -path_delay max -format end -group_count 1 -to [get_ports {{{o}[*]}}]\n' for o in outs)+'puts END\nexit\n'
    f = f'{W}/sta_{os.getpid()}.tcl'; open(f, 'w').write(t); r = subprocess.run([f'{W}/dl/orpkg/bin/openroad', '-no_splash', '-exit', f], capture_output=True, text=True, env=env).stdout; os.remove(f)
    try: ws = min([float(x[-1]) for x in re.findall(r'^\S+ \([^)]*\)\s+(\S+)\s+(\S+)\s+(\S+)\s+\(\w+\)\s*$', r.split('\nW\n')[1].split('\nO ')[0], re.M)] or [PER]); q = {o: PER-float(re.search(r'\(output\)\s+(\S+)\s+(\S+)\s+(\S+)', r.split(f'O {o}\n')[1])[3]) for o in outs}
    except Exception: print(r[-1500:]); raise
    memo[key] = (ws, q); return memo[key]
for c in sys.argv[2:]:
    C = CFG[c]; U, j = units(C, W); un = {}
    for n, u in U.items(): un.setdefault('fix' if u['grp'].startswith('zlane') else u['grp'], {})[f"{W}/impl/asap7/{C.get('impl', c)}/{u.get('same', n)}"] = u
    area = collect(W, 'asap7', c)[3]; dist = math.sqrt(area)/3; r = dict(config=c, wire_um=round(dist)); inside = {}
    for g, l in un.items(): inside[g] = min(sta(d, {}, [])[0] for d in l)
    r['inside'] = inside
    mx = lambda g, o, dl={}: max(sta(d, dl, [o])[1][o] for d in un.get(g, {})) if g in un else 0
    sl = lambda g, dl: min(sta(d, dl, [])[0] for d in un[g])
    for k in (0, .5, 1, 2):
        w = PS*dist*k
        if C['kind'] == 'ms': p = {'col>lane': sl('lane', {'d': mx('col', 'q')+w}), 'lane,c2v>cnu': sl('cnu', {'rd': mx('cmem', 'rd'), 'p': mx('lane', 'q')+w}), 'cnu>col': sl('col', {'wd': mx('cnu', 'l')+w}), 'cnu>c2v': sl('cmem', {'wd': mx('cnu', 'wr')})}
        else:
            s = mx('synd', 'q'); fl = mx('slice', 'flip'); p = {'synd>lane': min(sl(g, {'d': s+w}) for g in ('lane', 'fix') if g in un), 'lane>slice': sl('slice', {'s': max(mx(g, 'q') for g in ('lane', 'fix') if g in un)+w}),
                'flip>flane>synd': sl('synd', {'f': mx('flane', 'q', {'d': fl+w/2})+w/2}), 'flip>flane': 0, 'synd>phase': sl('weight', {'s': s+w})}; del p['flip>flane']
        m = min(min(p.values()), min(inside.values())); r[f'x{k:g}'] = dict({a: round(b) for a, b in p.items()}, worst=round(m), fmax_mhz=round(1e6/(PER-m)))
    print(json.dumps(r), flush=True)
