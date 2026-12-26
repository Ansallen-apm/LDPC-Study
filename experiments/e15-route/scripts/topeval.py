#!/usr/bin/env python3
"""topeval.py WORK CONFIG TAG [--odb FILE] [--out SUF] [--T 1000] [--rc 1.0,1.1,1.2] [--routed LENFILE] [--paths]: timing of a finished top level under the table model of
maclib.py. For every signal-RC factor: worst setup/hold slack, TNS, max-slew and max-cap violations, worst setup slack per endpoint type. fmax: the slack s
of a normal path gives T - s; a path that starts or ends at the falling edge (bf_flane enable, latch opening) gives T - 2 s; confirm with --T.
--routed: every net family (macro net with its repeaters) gets RC from own trees scaled by max(1, routed length of gr.cpp / shortest tree)."""
import argparse, json, os, re, sys, subprocess, collections, maclib
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--odb', default=''); a.add_argument('--out', default=''); a.add_argument('--T', type=float, default=1000); a.add_argument('--rc', default='1.0,1.1,1.2'); a.add_argument('--routed', action='store_true'); a.add_argument('--paths', action='store_true'); a.add_argument('--name', default='eval'); a.add_argument('--libcfg', default=''); a.add_argument('--extra', default=''); a.add_argument('--iso', action='store_true', help='keep the paths through the bf_synd isolation input (real in E13: run rises in the cycle that reads the syndrome; from E14 on it is set at least one cycle earlier)'); a = a.parse_args()
W = os.path.abspath(a.work); S = os.path.dirname(W); PL = f'{S}/git/orfs/flow/platforms/asap7'; d = f'{W}/top/{a.cfg}/{a.tag}'; odb = a.odb or f'{d}/sta{a.out}.odb'; I = json.load(open(f'{d}/info.json')); T = a.T; b = f'{d}/{a.name}{a.out}'
maclib.write(W, a.libcfg or a.cfg, d, T, f'{b}.lib'); lef = open(f'{d}/macros.lef').read(); grp = collections.defaultdict(list); pins = {}
for mm in re.finditer(r'MACRO (\S+)\n(.*?)END \1\n', lef, re.S): pins[mm[1]] = {p.split('[')[0] for p in re.findall(r' PIN (\S+)\n  DIRECTION INPUT', mm[2])}-{'clk'}
for i, x in enumerate(I['items']):
    for p in pins[x['master']]: grp[x['type']+'.'+p].append(i)
FP = '{lut* thr* kick* kper* max_it* dump* et_en* max_slots*}'  # static configuration only; rst is timed (E15)
Q = '''proc grp {n l p} { set e {}; foreach i $l { foreach x [get_pins -quiet "m$i/$p"] { lappend e $x }; foreach x [get_pins -quiet "m$i/$p\\[*\\]"] { lappend e $x } }; if {[llength $e] == 0} { return }
  foreach m {max min} { foreach w [find_timing_paths -path_delay $m -to $e] { puts "GRP$m $n [get_property $w slack] [get_property [get_property $w startpoint] full_name] [get_property [get_property $w endpoint] full_name]" } } }
proc groups {} {\n'''+''.join('grp %s {%s} %s\n' % (k, ' '.join(map(str, v)), k.split('.')[1]) for k, v in sorted(grp.items()))+'''set e {}; foreach x [all_registers -data_pins] { if {![string match "m*" [get_property $x full_name]]} {lappend e $x} }
  if {[llength $e]} { foreach m {max min} { foreach w [find_timing_paths -path_delay $m -to $e] { puts "GRP$m control.D [get_property $w slack] [get_property [get_property $w startpoint] full_name] [get_property [get_property $w endpoint] full_name]" } } } }\n'''
one = lambda k, t='': f'''puts "=== RC {k}{t}"\nreport_worst_slack -max\nreport_tns\nreport_worst_slack -min\nputs "--- slew"\nreport_check_types -max_slew -max_capacitance -violators\nputs "--- groups"\ngroups\n'''+('report_checks -path_delay max -fields {net cap slew} -format full_clock_expanded\nreport_checks -path_delay min -fields {net cap slew} -format full_clock_expanded\n' if a.paths else '')
head = f'''read_liberty {W}/lib/asap7/sta.lib
read_liberty {b}.lib
read_db {odb}
create_clock -name c -period {T} [get_ports clk]
set_propagated_clock [all_clocks]
create_clock -name io -period {T}
set_max_transition 320 [current_design]
set_clock_latency 550 [get_clocks io]
set din {{}}; foreach p [all_inputs] {{ if {{[get_property $p full_name] ne "clk"}} {{lappend din $p}} }}
set_input_delay 300 -clock io $din
set_output_delay 200 -clock io [all_outputs]
set_false_path -from [get_ports {FP}]
source {PL}/setRC.tcl
proc rc {{k}} {{ set_wire_rc -signal -resistance [expr 1.07e-2*$k] -capacitance [expr 1.44E-01*$k]; set_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01; estimate_parasitics -placement }}
{Q}'''
body = ''.join(f'rc {k}\n'+one(k) for k in a.rc.split(',')) if not a.routed else ''
if a.routed:
    import segroute as G; open(f'{b}_n.tcl', 'w').write(f'read_db {odb}\n{G.DUMP % (b+".nets")}exit\n'); subprocess.run([f'{W}/or.sh', f'{b}_n.tcl', f'{b}_n.log']); ks = [float(x) for x in a.rc.split(',')]
    N_ = G.load(b+'.nets'); OV = G.route(W, N_, I, b); Tr = G.trees(b); G.spef(N_, Tr, b, ks); det = G.detours(N_, Tr); print('routed: overflow', {k: v['overflow_pct'] for k, v in OV.items()}, 'wire mm', round(OV['20/15']['wl_um']/1e3), 'detour of 2-pin nets um p50 p90 p99 p99.9 max', det, flush=True)
    body = 'rc 1.0\n'+''.join(f'read_spef {b}_{k}.spef\n'+one(k, ' routed') for k in ks)
open(f'{b}.tcl', 'w').write(head+a.extra.replace('\\n', '\n')+'\n'+body+'set u [report_design_area]\ncheck_placement -verbose\nputs PLACE_OK\nputs DONE\nexit\n'); subprocess.run([f'{W}/or.sh', f'{b}.tcl', f'{b}.log']); L = open(f'{b}.log').read()
assert '\nDONE' in L or 'PLACE_OK' not in L, L[-600:]
name = lambda x: (lambda m: I['items'][int(m[1])]['type']+'.'+m[2] if m else 'control flop')(re.match(r'm(\d+)/(\w+)', x)); R = dict(cfg=a.cfg, tag=a.tag, odb=os.path.basename(odb), T=T, routed=a.routed, legal='\nPLACE_OK' in L and 'failed' not in L.split('--- groups')[-1], rc={})
for s in L.split('=== RC ')[1:]:
    k = s.split('\n')[0]; ws = list(map(float, re.findall(r'worst slack (\S+)', s))); v = [l.split() for l in s.split('--- slew')[1].split('--- groups')[0].split('\n') if 'VIOL' in l]; sl = s.split('--- slew')[1].split('--- groups')[0]; i = sl.find('max capacitance'); nslew = (sl if i < 0 else sl[:i]).count('VIOL'); ncap = 0 if i < 0 else sl[i:].count('VIOL')
    g = {m: {} for m in ('max', 'min')}
    for q in re.finditer(r'(?m)^GRP(max|min) (\S+) (\S+) (\S+) (\S+)', s): g[q[1]][q[2]] = (float(q[3]), name(q[4]), q[5])
    half = [x[0] for n, x in g['max'].items() if n == 'bf_flane.en' or x[1] == 'bf_flane.q']; Tm = max([T-ws[0]]+[T-2*x for x in half])
    R['rc'][k] = dict(setup=ws[0], hold=ws[1], tns=float(re.search(r'tns (\S+)', s)[1]), slew_viol=nslew, worst_slew=max([float(x[2]) for x in v if float(x[1]) == 320] or [0]), cap_viol=ncap, T_min=round(Tm, 1), fmax=round(1e6/Tm), groups=dict(sorted(g['max'].items(), key=lambda x: x[1][0])), hold_groups=dict(sorted(g['min'].items(), key=lambda x: x[1][0])[:8]))
R.update(dict(overflow={k: v['overflow_pct'] for k, v in OV.items()}, router=OV, detour=det) if a.routed else {}); json.dump(R, open(f'{b}.json', 'w'), indent=1); print(a.cfg, a.tag, R['odb'], 'T', T, 'legal', R['legal'])
for k, v in R['rc'].items(): print(f"  RC {k}: setup {v['setup']} tns {v['tns']} hold {v['hold']} slew viol {v['slew_viol']} (worst {v['worst_slew']}) cap viol {v['cap_viol']} -> Tmin {v['T_min']} fmax {v['fmax']};", ', '.join(f'{n} {x[0]:.0f}<-{x[1]}' for n, x in list(v['groups'].items())[:7]), '| hold', ', '.join(f'{n} {x[0]:.0f}<-{x[1]}' for n, x in list(v['hold_groups'].items())[:3]))
