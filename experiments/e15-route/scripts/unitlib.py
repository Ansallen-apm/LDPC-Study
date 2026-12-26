#!/usr/bin/env python3
"""unitlib.py WORK CONFIG UNIT: boundary timing of a routed unit (SPEF, propagated clock, 1 GHz) as tables (E14; E13 used one 20 ps point).
  inp[pin]  = [setup, hold], each [clock slew][data slew], ps relative to the rising edge at the clock pin (setup: before the next edge, hold: after the edge)
  out[pin]  = [latest arrival, earliest arrival], each [clock slew][load], ps after the edge at the clock pin; tr[pin] = output slew [load]
  thru[in][out] = largest delay [data slew] through combinational logic or a transparent latch at the smallest load
  cap[port] = pin + wire capacitance (fF). Output WORK/impl/CONFIG/UNIT/bnd.json."""
import sys, os, re, json, subprocess, collections
from units import *
W = os.path.abspath(sys.argv[1]); cfg, unit = sys.argv[2:4]; d = f'{W}/impl/{cfg}/{unit}'; S = os.path.dirname(W); PL = f'{S}/git/orfs/flow/platforms/asap7'
# through paths are measured per input bus, for bf_flane per shift bit
DS, CS, LD = [20, 100, 200, 320], [20, 80], [1, 6, 14, 28, 46]; u = units(CFG[cfg], W)[0][unit]
groups = [(p[0] if not (u['mod'] == 'bf_flane' and p[0] == 'sh') else [f'sh[{i}]' for i in range(p[1])]) for p in u['inp']]; groups = [x for g in groups for x in (g if isinstance(g, list) else [g])]; ports = [f'{p[0]}[{i}]' if p[1] > 1 else p[0] for p in u['inp']+u['out'] for i in range(p[1])]
scr = f"""read_lef {PL}/lef/asap7_tech_1x_201209.lef
read_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_liberty {W}/lib/asap7/sta.lib
read_db {d}/route.odb
create_clock -name c -period 1000 [get_ports clk]
set_propagated_clock [all_clocks]
read_spef {d}/route.spef
set din {{}}; foreach p [all_inputs] {{ if {{[get_property $p full_name] ne "clk"}} {{lappend din $p}} }}
proc dump {{t ps}} {{ foreach p $ps {{ puts "$t [get_property $p full_name] [get_property $p slack_max] [get_property $p slack_min]" }} }}
foreach p {{clk {" ".join("{"+p+"}" for p in ports)}}} {{ catch {{report_net $p}} }}
puts "=== K"
report_clock_skew
report_checks -path_delay max -from [all_registers -clock_pins] -to [all_registers -data_pins] -format end
puts "=== O"
set_output_delay 0 -clock c [all_outputs]
foreach c {{{' '.join(map(str, CS))}}} {{ set_input_transition $c [get_ports clk]
  foreach l {{{' '.join(map(str, LD))}}} {{ set_load $l [all_outputs]; dump "O $c $l" [all_outputs]
    if {{$c == {CS[0]}}} {{ foreach p [all_outputs] {{ puts "T $l [get_property $p full_name] [get_property $p slew_max]" }} }} }} }}
set_load {LD[0]} [all_outputs]; set_input_transition {CS[0]} [get_ports clk]
puts "=== L"
set_input_delay 0 -clock c $din
foreach b {{{' '.join('{'+x+'}' for x in groups)}}} {{ set q [get_ports -quiet [string map {{[ \\[ ] \\]}} $b]]; if {{[llength $q] == 0}} {{ set q [get_ports "$b\\[*\\]"] }}
  if {{1}} {{ set_input_delay 600 -clock c $q
    foreach s {{{' '.join(map(str, DS))}}} {{ set_input_transition $s $q; dump "L $b $s" [all_outputs] }}; set_input_transition {DS[0]} $q; set_input_delay 0 -clock c $q }} }}
puts "=== I"
unset_output_delay -clock c [all_outputs]
foreach c {{{' '.join(map(str, CS))}}} {{ set_input_transition $c [get_ports clk]; foreach s {{{' '.join(map(str, DS))}}} {{ set_input_transition $s $din; dump "I $c $s" $din }} }}
puts DONE
exit
"""
open(f'{d}/bnd.tcl', 'w').write(scr); subprocess.run([f'{W}/or.sh', f'{d}/bnd.tcl', f'{d}/bnd.log']); t = open(f'{d}/bnd.log').read(); assert '\nDONE' in t, t[-1500:]
f = lambda x: None if 'INF' in x.upper() or abs(float(x)) > 1e20 else float(x)
R = dict(DS=DS, CS=CS, LD=LD, out={}, inp={}, tr={}, thru={}, cap={}); nl, nd = len(LD), len(DS); half = u['mod'] == 'bf_flane'
for l in t.split('\n'):
    q = l.split()
    if len(q) == 6 and q[0] == 'O' and f(q[4]) is not None:
        o = R['out'].setdefault(q[3], [[[None]*nl for _ in CS] for _ in (0, 1)]); i, k = CS.index(int(q[1])), LD.index(int(q[2])); o[0][i][k] = round(1000-f(q[4]), 2); o[1][i][k] = round(f(q[5]), 2) if f(q[5]) is not None else None
    elif len(q) == 4 and q[0] == 'T': R['tr'].setdefault(q[2], [None]*nl)[LD.index(int(q[1]))] = f(q[3])
    elif len(q) == 6 and q[0] == 'L' and f(q[4]) is not None: R['thru'].setdefault(q[1], {}).setdefault(q[3], [None]*nd)[DS.index(int(q[2]))] = round(1000-f(q[4])-600, 2)
    elif len(q) == 6 and q[0] == 'I' and f(q[4]) is not None:
        o = R['inp'].setdefault(q[3], [[[None]*nd for _ in CS] for _ in (0, 1)]); i, k = CS.index(int(q[1])), DS.index(int(q[2])); h = f(q[5]); o[0][i][k] = round(1000-f(q[4]), 2)
        # latch enable of bf_flane (NOR of clock and enable): it must stay until the clock rises; the tool measures this hold against the edge one cycle later
        o[1][i][k] = None if h is None else round(-h+(1000 if half and q[3] == 'en' else 0), 2)
base = {o: v[0][0][0] for o, v in R['out'].items()}  # an output that does not depend on the late input keeps its clock-to-output arrival
for b in list(R['thru']):
    R['thru'][b] = {o: v for o, v in R['thru'][b].items() if v[0]+600 > base.get(o, -1e9)+1}
    if not R['thru'][b]: del R['thru'][b]
for x in re.split(r'(?m)^Net ', t.split('=== K')[0])[1:]:
    m = re.search(r'Total capacitance: (\S+)', x)
    if m: R['cap'][x.split('\n')[0].strip()] = max(map(float, m[1].split('-')))
r2r = re.findall(r'^\S+ \([^)]*\)\s+(\S+)\s+(\S+)\s+(\S+)\s*(?:\(\w+\))?\s*$', t.split('=== K')[1].split('=== O')[0], re.M); R['r2r'] = float(r2r[-1][-1]) if r2r else None
json.dump(R, open(f'{d}/bnd.json', 'w')); g = collections.defaultdict(list)
for k, v in R['inp'].items(): g[k.split('[')[0]].append(v)
print(cfg, unit, 'r2r slack', R['r2r'], 'clk cap', R['cap'].get('clk'))
for k, v in g.items(): print(f'  in {k:6s} setup(20/20) {min((x[0][0][0] for x in v if x[0][0][0] is not None), default=0):.0f}..{max((x[0][0][0] for x in v if x[0][0][0] is not None), default=0):.0f}  extra setup at', '/'.join(map(str, DS[1:])), '/'.join(f'{max((x[0][0][i]-x[0][0][0] for x in v if None not in x[0][0]), default=0):.0f}' for i in range(1, nd)), ' hold', max((x[1][0][0] for x in v if x[1][0][0] is not None), default=None), 'clk80', max((x[1][1][0] for x in v if x[1][1][0] is not None), default=None))
g = collections.defaultdict(list)
for k, v in R['out'].items(): g[k.split('[')[0]].append((v, R['tr'].get(k)))
for k, v in g.items(): print(f'  out {k:5s} latest', [max(x[0][0][0][i] for x in v) for i in range(nl)], 'earliest', min((x[0][1][0][0] for x in v if x[0][1][0][0] is not None), default=None), 'slew', [max((x[1][i] or 0) for x in v) for i in range(nl)] if v[0][1] else None)
for b, v in R['thru'].items(): print('  through', b, len(v), 'outputs', [max(x[i] for x in v.values()) for i in range(nd)])
