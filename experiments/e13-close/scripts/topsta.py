#!/usr/bin/env python3
"""topsta.py WORK CONFIG TAG [--len 130] [--cts]: top level with real repeaters. Writes a Liberty model of every macro from the boundary timing of the routed
units (bnd.json), places control cells, runs CTS on the macro clock pins and control flops, inserts repeaters (repair_design), repairs timing, and reports
setup/hold at 1 GHz with placement-based (Steiner) parasitics of the platform's layer RC. Results: WORK/top/CONFIG/TAG/sta.log, sta.json."""
import argparse, json, os, re, sys, subprocess, time, collections
from units import *
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--len', type=float, default=130); a.add_argument('--thr', default='1'); a.add_argument('--nodpl', action='store_true', help='repeaters stay where repair_design puts them (also above macros): timing estimate only, no legal placement, no hold repair'); a.add_argument('--skew', default='', help='useful skew: macro type:buffer,buffer;... = chain in front of the clock pin of these macros, e.g. bf_synd:HB2xp67,BUFx4f'); a.add_argument('--out', default='', help='suffix of the output files'); a.add_argument("--own", action="store_true", help="own legaliser (legal.cpp) instead of detailed_placement"); a.add_argument("--hm", default="5"); a.add_argument('--query', action='store_true', help='only re-read sta.odb and report the groups'); a = a.parse_args()
W = os.path.abspath(a.work); S = os.path.dirname(W); PL = f'{S}/git/orfs/flow/platforms/asap7'; d = f'{W}/top/{a.cfg}/{a.tag}'; I = json.load(open(f'{d}/info.json'))
tt = open(f'{W}/lib/asap7/sta.lib').read(); cb = tt[tt.index('cell (BUFx2_ASAP7_75t_R)'):]; cb = cb[:cb.index('\n\tcell (', 10) if '\n\tcell (' in cb[10:] else 60000]
def table(name):
    m = re.search(rf'{name}\s*\([^)]*\)\s*\{{(.*?)\}}', cb, re.S)[1]; ix = [list(map(float, x.split(','))) for x in re.findall(r'index_[12]\s*\(\s*"([^"]*)"', m)]; v = [list(map(float, x.split(','))) for x in re.findall(r'"([^"]*)"', m[m.index('values'):])]; return ix, v
T = {k: table(k) for k in ('cell_rise', 'cell_fall', 'rise_transition', 'fall_transition')}; (sl, ld), _ = T['cell_rise']; r0 = min(range(len(sl)), key=lambda i: abs(sl[i]-20))
import numpy as np; row = {k: v[1][r0] for k, v in T.items()}; at2 = lambda k: float(np.interp(2, ld, row[k]))
h = 'library (macros) {\n technology (cmos); delay_model : table_lookup; time_unit : "1ps"; voltage_unit : "1V"; current_unit : "1mA"; capacitive_load_unit (1, ff); pulling_resistance_unit : "1kohm"; leakage_power_unit : "1pW"; nom_process : 1; nom_voltage : 0.7; nom_temperature : 25;\n default_max_transition : 320; slew_lower_threshold_pct_rise : 10; slew_upper_threshold_pct_rise : 90; slew_lower_threshold_pct_fall : 10; slew_upper_threshold_pct_fall : 90; input_threshold_pct_rise : 50; input_threshold_pct_fall : 50; output_threshold_pct_rise : 50; output_threshold_pct_fall : 50;\n'
h += f' lu_table_template (tl) {{ variable_1 : total_output_net_capacitance; index_1 ("{", ".join(map(str, ld))}"); }}\n'; types = set(); cells = ''
lef = open(f'{d}/macros.lef').read()
for mm in re.finditer(r'MACRO (\S+)\n(.*?)END \1\n', lef, re.S):
    nm, body = mm[1], mm[2]; u = I['masters'][nm]['unit']; p = f'{W}/impl/{u}' if '/' in u else f'{W}/impl/{a.cfg}/{u}'; p = next(q for q in (p, p.replace('/p4f4r/', '/p4f4/'), p.replace('/p4r/', '/p4/'), p.replace('/p4r/', '/p4f4/')) if os.path.exists(q+'/bnd.json')); B = json.load(open(p+'/bnd.json')); mx = {}
    for k in ('out', 'inp'):
        for n, v in B[k].items(): q = mx.setdefault((k, n.split('[')[0]), [-1e9, 1e9, -1e9]); q[0] = max(q[0], v[0]); q[1] = min(q[1], v[1] if v[1] is not None else 1e9); q[2] = max(q[2], v[1] if v[1] is not None else -1e9)
    bus = {}
    for pm in re.finditer(r' PIN (\S+)\n  DIRECTION (\w+)', body): bus.setdefault(pm[1].split('[')[0], []).append((pm[1], pm[2]))
    cells += f' cell ({nm}) {{ area : {I["masters"][nm]["cell"]:.1f}; is_macro_cell : true; interface_timing : true;\n'; late = {b: max(v.values()) for b, v in B['late'].items() if v}
    for b, l in bus.items():
        n = len(l); isb = '[' in l[0][0]
        if isb: types.add(n); cells += f'  bus ({b}) {{ bus_type : b{n}; direction : {l[0][1].lower()};\n'
        for pn, dr in l:
            if dr == 'OUTPUT':
                v = B['out'].get(pn) or [mx.get(('out', b), [0])[0], mx.get(('out', b), [0, 0])[1]]; t0 = v[0]; arcs = [('clk', 'timing_type : rising_edge;', t0)] + ([(f'd[{int(pn.split("[")[1][:-1]) % 256}]', 'timing_sense : positive_unate; timing_type : combinational;', late['d'])] if 'd' in late and u.startswith('bf_flane') else [])
                cells += f'   pin ({pn}) {{ direction : output; max_capacitance : 46;\n'
                for rp, ty, x in arcs: cells += f'    timing () {{ related_pin : "{rp}"; {ty}\n'+''.join(f'     {k} (tl) {{ values ("{", ".join(f"{(x-at2(k) if k.startswith("cell") else 0)+z:.2f}" for z in row[k])}"); }}\n' for k in row)+'    }\n'
                cells += '   }\n'
            elif pn == 'clk': cells += f'   pin (clk) {{ direction : input; clock : true; capacitance : {B["cap"].get("clk", 2):.2f}; }}\n'
            else:
                v = B['inp'].get(pn); v = v if v else ([mx[('inp', b)][0], mx[('inp', b)][2]] if ('inp', b) in mx else [50, 0]); latched = u.startswith('bf_flane') and b in ('d', 'sh', 'sel'); su = v[0]-500 if latched else v[0]
                cells += f'   pin ({pn}) {{ direction : input; capacitance : {B["cap"].get(pn, 1.5):.2f}; timing () {{ related_pin : "clk"; timing_type : setup_rising; rise_constraint (scalar) {{ values ("{su:.1f}"); }} fall_constraint (scalar) {{ values ("{su:.1f}"); }} }} timing () {{ related_pin : "clk"; timing_type : hold_rising; rise_constraint (scalar) {{ values ("{(v[1] if v[1] is not None else 0):.1f}"); }} fall_constraint (scalar) {{ values ("{(v[1] if v[1] is not None else 0):.1f}"); }} }} }}\n'
        if isb: cells += '  }\n'
    cells += ' }\n'
h += ''.join(f' type (b{n}) {{ base_type : array; data_type : bit; bit_width : {n}; bit_from : {n-1}; bit_to : 0; downto : true; }}\n' for n in sorted(types)); open(f'{d}/macros{a.out}.lib', 'w').write(h+cells+'}\n')
grp = collections.defaultdict(set)
for i, x in enumerate(I['items']):
    for b in {p.split('[')[0] for p in re.findall(r' PIN (\S+)\n  DIRECTION INPUT', re.search(rf"MACRO {re.escape(x['master'])}\n(.*?)END {re.escape(x['master'])}\n", lef, re.S)[1])}-{'clk'}: grp[x['type']+'.'+b].add(i)
Q = 'proc grp {n l p} { set e {}; foreach i $l { foreach x [get_pins -quiet "m$i/$p"] { lappend e $x }; foreach x [get_pins -quiet "m$i/$p\\[*\\]"] { lappend e $x } }; if {[llength $e] == 0} { return }; set q [find_timing_paths -path_delay max -to $e]; foreach w $q { puts "GRP $n [get_property $w slack] [get_property [get_property $w startpoint] full_name]" } }\n'
Q += ''.join('grp %s {%s} %s\n' % (k, ' '.join(map(str, sorted(v))), k.split('.')[1]) for k, v in grp.items())
Q += 'set e {}; foreach x [all_registers -data_pins] { if {![string match "m*" [get_property $x full_name]]} {lappend e $x} }; if {[llength $e]} { foreach w [find_timing_paths -path_delay max -to $e] { puts "GRP control.D [get_property $w slack] [get_property [get_property $w startpoint] full_name]" } }\n'
Q += 'set t 0; set nb 0; foreach n [get_nets *] { set nm [get_property $n full_name]; if {$nm eq "clk" || [string match "clknet*" $nm]} { incr nb; with_output_to_variable s "report_net -digits 4 $nm"; if {[regexp {Total capacitance: ([0-9.]+)} $s a b]} { set t [expr $t+$b] } } }; puts "TREE_fF $t nets $nb"\n'
N = open(f'{d}/net.v').read(); SK = dict(x.split(':') for x in a.skew.split(';') if x); add = ''
for i, x in enumerate(I['items']):
    if x['type'] not in SK: continue
    m_ = re.search(rf'(?m)^\S+ m{i} \(.*$', N); t = re.sub(r'\.clk\(\{?(\w+)\}?\)', f'.clk(sk{i}_end)', m_[0]); assert t != m_[0]; ck = re.search(r'\.clk\(\{?(\w+)', m_[0])[1]; ch = SK[x['type']].split(','); N = N.replace(m_[0], t)
    for k, b in enumerate(ch): o_ = f'sk{i}_end' if k == len(ch)-1 else f'sk{i}_{k}'; add += f"wire {o_}; {b}_ASAP7_75t_R skb{i}_{k} (.A({ck if k == 0 else f'sk{i}_{k-1}'}), .Y({o_}));\n"
j_ = N.index('TIELOx1'); open(f'{d}/net{a.out}.v', 'w').write(N[:j_]+add+N[j_:])
open(f'{d}/sta{a.out}.tcl', 'w').write(f"""read_lef {PL}/lef/asap7_tech_1x_201209.lef
read_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_lef {d}/macros.lef
read_liberty {W}/lib/asap7/sta.lib
read_liberty {d}/macros{a.out}.lib
read_verilog {d}/net{a.out}.v
link_design top
create_clock -name c -period 1000 [get_ports clk]
set din {{}}; foreach p [all_inputs] {{ if {{[get_property $p full_name] ne "clk"}} {{lappend din $p}} }}
create_clock -name io -period 1000
set_clock_latency 550 [get_clocks io]
set_input_delay 300 -clock io $din
set_output_delay 200 -clock io [all_outputs]
set_false_path -from [get_ports {{lut* thr* kick* kper* max_it* rst* dump* et_en* max_slots*}}]
foreach p {{*/*x1p* */*xp* */SDF* */CK* */ICG* */BUFx2_* */BUFx3_* */HB*}} {{catch {{set_dont_use $p}}}}
initialize_floorplan -die_area "0 0 {I['W']:.3f} {I['H']:.3f}" -core_area "0 0 {I['W']:.3f} {I['H']:.3f}" -site asap7sc7p5t
source {PL}/openRoad/make_tracks.tcl
source {d}/place.tcl
tapcell -distance 25 -tapcell_master TAPCELL_ASAP7_75t_R -halo_width_x 0.108 -halo_width_y 0.27
source {PL}/setRC.tcl
set_wire_rc -signal -resistance 1.07e-2 -capacitance 1.44E-01
set_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01
global_placement -skip_io -density 0.6{' -bin_grid_count 256 -overflow 0.2' if a.nodpl or a.own else ''}
write_db {d}/sta{a.out}_a.odb
place_pins -hor_layers {{M4 M6 M8}} -ver_layers {{M5 M7 M9}}
repair_design -max_wire_length {a.len}
detailed_placement
estimate_parasitics -placement
puts "=== A repeaters inserted, ideal clock"
report_worst_slack -max
report_tns
report_design_area
report_cell_usage
clock_tree_synthesis -clk_nets clk -root_buf BUFx12f_ASAP7_75t_R -buf_list "BUFx8_ASAP7_75t_R BUFx12f_ASAP7_75t_R" -sink_clustering_enable -sink_clustering_size 30 -sink_clustering_max_diameter 60 -balance_levels
set_propagated_clock [get_clocks c]
repair_clock_nets
estimate_parasitics -placement
puts "=== B after CTS"
report_clock_skew
report_worst_slack -max
report_tns
report_worst_slack -min
write_db {d}/sta{a.out}_b.odb
catch {{repair_timing -setup -repair_tns 30}} e; puts $e
catch {{repair_timing -hold -hold_margin {a.hm} -allow_setup_violations}} e; puts $e
if {{[catch {{detailed_placement}} e]}} {{puts "DPL $e"}}
estimate_parasitics -placement
puts "=== C after repair_timing"
report_clock_skew
report_worst_slack -max
report_tns
report_worst_slack -min
report_design_area
report_cell_usage
puts "=== paths"
report_checks -path_delay max -group_count 400 -format end
report_checks -path_delay max -fields {{net cap slew}} -format full_clock_expanded
report_checks -path_delay min -format full_clock_expanded
write_db {d}/sta{a.out}.odb
puts {{=== groups}}
{Q}puts DONE
exit
""")
LG = f"""proc own_legal {{}} {{
  set b [[[ord::get_db] getChip] getBlock]; set bl {{}}; set ce {{}}; set in {{}}
  foreach i [$b getInsts] {{ set m [$i getMaster]; set bb [$i getBBox]; if {{[$i isFixed]}} {{ lappend bl "[$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]" }} else {{ lappend in $i; lappend ce "[$bb xMin] [$bb yMin] [$m getWidth]" }} }}
  set r [$b getDieArea]; set f [open {d}/lg{a.out}.in w]; puts $f "[$r xMax] [$r yMax] [llength $bl] [llength $ce] [llength [$b getRows]]"; foreach r [$b getRows] {{ set bb [$r getBBox]; puts $f "[$bb xMin] [$bb yMin] [$bb xMax] [expr {{[$r getOrient] eq "MX"}}]" }}; puts $f [join $bl "\\n"]; puts $f [join $ce "\\n"]; close $f
  catch {{exec {W}/legal < {d}/lg{a.out}.in > {d}/lg{a.out}.out 2> {d}/lg{a.out}.err}}; set f [open {d}/lg{a.out}.err]; puts [read $f]; close $f; set f [open {d}/lg{a.out}.out]
  foreach i $in {{ gets $f l; lassign $l x y r; if {{$x >= 0}} {{ $i setOrient [expr {{$r ? "MX" : "R0"}}]; $i setLocation $x $y; $i setPlacementStatus PLACED }} }}; close $f; file delete {d}/lg{a.out}.in {d}/lg{a.out}.out
}}
"""
if a.own: q = open(f'{d}/sta{a.out}.tcl').read().replace('if {[catch {detailed_placement} e]} {puts "DPL $e"}', 'own_legal\ncatch {check_placement -verbose} e; puts "CHECK $e"').replace('\ndetailed_placement\n', '\nown_legal\n').replace('estimate_parasitics -placement\nputs "=== B', 'own_legal\nestimate_parasitics -placement\nputs "=== B').replace('\nread_verilog', '\n'+LG+'read_verilog', 1); open(f'{d}/sta{a.out}.tcl', 'w').write(q)
if a.query: open(f'{d}/q.tcl', 'w').write(f"read_liberty {W}/lib/asap7/sta.lib\nread_liberty {d}/macros{a.out}.lib\nread_db {d}/sta{a.out}.odb\ncreate_clock -name c -period 1000 [get_ports clk]\nset_propagated_clock [all_clocks]\nset_false_path -from [get_ports {{lut* thr* kick* kper* max_it* rst* dump* et_en* max_slots*}}]\nsource {PL}/setRC.tcl\nset_wire_rc -signal -resistance 1.07e-2 -capacitance 1.44E-01\nset_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01\nestimate_parasitics -placement\nreport_worst_slack -max\n{Q}exit\n"); subprocess.run([f'{W}/or.sh', f'{d}/q.tcl', f'{d}/q.log'], env=dict(os.environ, THR='1')); open(f'{d}/sta{a.out}.log', 'a').write(open(f'{d}/q.log').read()); sys.exit()
if a.nodpl:
    q = open(f'{d}/sta{a.out}.tcl').read().replace('\ndetailed_placement\n', '\n').replace('catch {repair_timing -hold', '# catch {repair_timing -hold').replace('if {[catch {detailed_placement} e]} {puts "DPL $e"}', '').replace('-repair_tns 30', '-repair_tns 0'); open(f'{d}/sta{a.out}.tcl', 'w').write(q)
t = time.time(); r = subprocess.run([f'{W}/or.sh', f'{d}/sta{a.out}.tcl', f'{d}/sta{a.out}.log'], env=dict(os.environ, THR=a.thr)); L = open(f'{d}/sta{a.out}.log').read(); print(a.cfg, a.tag, 'exit', r.returncode, f'{time.time()-t:.0f} s'); [print(l) for l in re.findall(r'(?m)^(?:===.*|worst slack.*|tns.*|Design area.*|.*Inserted.*|\[ERROR.*|Error.*)$', L)]
