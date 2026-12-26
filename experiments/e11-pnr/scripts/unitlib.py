#!/usr/bin/env python3
"""unitlib.py WORK CONFIG UNIT [--est]: boundary timing of a routed unit (SPEF, propagated clock, 1 GHz): per output bit the latest and earliest arrival
after the clock edge at the clock pin, per input bit the setup requirement (time before the next edge) and hold requirement, pin capacitances, and for the
bits with a combinational or latch path the delay input -> output. Output WORK/impl/CONFIG/UNIT/bnd.json. --est: placed only, estimated parasitics."""
import sys, os, re, json, subprocess
from units import *
W = os.path.abspath(sys.argv[1]); cfg, unit = sys.argv[2:4]; est = '--est' in sys.argv; d = f'{W}/impl/{cfg}/{unit}'; S = os.path.dirname(W); PL = f'{S}/git/orfs/flow/platforms/asap7'
par = f'source {PL}/setRC.tcl\nestimate_parasitics -placement' if est else f'read_spef {d}/route.spef'
u = units(CFG[cfg], W)[0][unit]; late = {'bf_flane': ['d'], 'ms_colsel': ['sel'], 'bf_synd': ['iso'], 'ms_cnu': []}.get(u['mod'], [])
scr = f"""read_lef {PL}/lef/asap7_tech_1x_201209.lef
read_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_liberty {W}/lib/asap7/sta.lib
read_db {d}/{'place' if est else 'route'}.odb
create_clock -name c -period 1000 [get_ports clk]
set_propagated_clock [all_clocks]
{par}
set din {{}}; foreach p [all_inputs] {{ if {{[get_property $p full_name] ne "clk"}} {{lappend din $p}} }}
proc dump {{t ps}} {{ foreach p $ps {{ puts "$t [get_property $p full_name] [get_property $p slack_max] [get_property $p slack_min]" }} }}
set_output_delay 0 -clock c [all_outputs]
puts "=== O"
dump O [all_outputs]
set_input_delay 0 -clock c $din
set_input_transition 20 $din
puts "=== I"
unset_output_delay -clock c [all_outputs]
dump I $din
"""
for b in late: scr += f'set_output_delay 0 -clock c [all_outputs]\nset_input_delay 0 -clock c $din\nset_input_delay 600 -clock c [get_ports {b}*]\ndump L_{b} [all_outputs]\nset_input_delay 0 -clock c $din\n'
ports = [f'{p[0]}[{i}]' if p[1] > 1 else p[0] for p in u['inp']+u['out'] for i in range(p[1])]
scr += f'foreach p {{clk {" ".join("{"+p+"}" for p in ports)}}} {{ catch {{report_net $p}} }}\nputs "=== K"\nreport_clock_skew\nreport_checks -path_delay max -from [all_registers -clock_pins] -to [all_registers -data_pins] -format end\nputs DONE\nexit\n'
open(f'{d}/bnd.tcl', 'w').write(scr); subprocess.run([f'{W}/or.sh', f'{d}/bnd.tcl', f'{d}/bnd.log']); t = open(f'{d}/bnd.log').read(); assert '\nDONE' in t, t[-800:]
f = lambda x: None if abs(float(x)) > 1e20 or 'INF' in x.upper() else float(x)
R = dict(out={}, inp={}, late={b: {} for b in late}, cap={})
for l in t.split('\n'):
    q = l.split()
    if len(q) == 4 and q[0] == 'O' and f(q[2]) is not None: R['out'][q[1]] = [1000-f(q[2]), f(q[3]) if f(q[3]) is not None else None]
    elif len(q) == 4 and q[0] == 'I' and f(q[2]) is not None: R['inp'][q[1]] = [1000-f(q[2]), -f(q[3]) if f(q[3]) is not None else None]
    elif len(q) == 4 and q[0].startswith('L_') and f(q[2]) is not None: R['late'][q[0][2:]][q[1]] = 1000-f(q[2])-600
for x in re.split(r'(?m)^Net ', t)[1:]:
    m = re.search(r'Total capacitance: (\S+)', x)
    if m: R['cap'][x.split('\n')[0].strip()] = max(map(float, m[1].split('-')))
R['est'] = est; r2r = re.findall(r'^\S+ \([^)]*\)\s+(\S+)\s+(\S+)\s+(\S+)\s*(?:\(\w+\))?\s*$', t.split('=== K')[1], re.M); R['r2r'] = float(r2r[-1][-1]) if r2r else None
json.dump(R, open(f'{d}/bnd.json', 'w')); import collections; g = collections.defaultdict(list)
for k, v in R['out'].items(): g['out '+k.split('[')[0]].append(v[0])
for k, v in R['inp'].items(): g['in '+k.split('[')[0]].append(v[0])
for b in late:
    for k, v in R['late'][b].items(): g[f'{b}->'+k.split('[')[0]].append(v)
print(cfg, unit, 'r2r slack', R['r2r'], {k: (round(min(v)), round(max(v))) for k, v in g.items()}, 'clk cap', R['cap'].get('clk'))
