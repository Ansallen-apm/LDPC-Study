#!/usr/bin/env python3
"""topsta.py WORK CONFIG TAG --out SUF [options]: placed top level with real repeaters, clock tree and timing repair under the table model (maclib.py), E14 flow.
 1 repeaters: BUFx12f only (0.34 instead of 0.46 ps/um for the BUFx4f of E13, repeater table of the platform library), spacing --len, limits with margin
 2 clock tree (optional useful skew: buffer chain in front of the clock pin of a macro type)   3 legalise, clock cells first
 4 setup repair with signal RC x --rc   5 legalise, repair of max slew and max cap, until no violation is left (at most --fix rounds)
 6 hold repair with RC x 1.0 and margin --hm, then step 5 again. Evaluate the result with topeval.py."""
import argparse, json, os, re, subprocess, time, maclib
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--out', default='_x'); a.add_argument('--len', type=float, default=200); a.add_argument('--rc', type=float, default=1.1); a.add_argument('--T', type=float, default=1000); a.add_argument('--skew', default=''); a.add_argument('--hm', type=float, default=15); a.add_argument('--sm', type=float, default=20, help='slew margin, percent'); a.add_argument('--fix', type=int, default=4); a.add_argument('--tns', type=float, default=40); a.add_argument('--buf', default='BUFx12f'); a.add_argument('--density', default='0.6'); a.add_argument('--weak', action='store_true', help='use smaller buffers for the hold and slew repair after legalisation'); a.add_argument('--opt', type=int, default=0, help='rounds of useful-skew optimisation (skewopt.py) for the types in --skew; chains must be three HB*/BUFx4f cells and a last BUFx4f'); a.add_argument('--stage', default='all'); a.add_argument('--ldskew', default=''); a.add_argument('--hm0', type=float, default=5); a = a.parse_args()
W = os.path.abspath(a.work); S = os.path.dirname(W); PL = f'{S}/git/orfs/flow/platforms/asap7'; d = f'{W}/top/{a.cfg}/{a.tag}'; I = json.load(open(f'{d}/info.json')); o = f'{d}/sta{a.out}'; maclib.write(W, a.cfg, d, a.T, f'{o}.lib')
N = open(f'{d}/net.v').read(); al = dict((y, x) for x, y in re.findall(r'(?m)^wire \w+; BUFx12f_ASAP7_75t_R nb\d+ \(\.A\((\w+)\), \.Y\((\w+)\)\);$', N)); N = re.sub(r'(?m)^wire \w+; BUFx12f_ASAP7_75t_R nb\d+ \(.*\n', '', N); rs = lambda x: rs(al[x]) if x in al else x; N = re.sub(r'\b(n\w+)\b', lambda m: rs(m[1]), N)  # E15: without the helper buffers of nets.py; rins.py isolates branches itself
SK = dict(x.split(':') for x in a.skew.split(';') if x); add = ''
for i, x in enumerate(I['items']):
    if x['type'] not in SK: continue
    m_ = re.search(rf'(?m)^\S+ m{i} \(.*$', N); ck = re.search(r'\.clk\(\{?(\w+)', m_[0])[1]; t = re.sub(r'\.clk\(\{?(\w+)\}?\)', f'.clk(sk{i}_end)', m_[0]); ch = SK[x['type']].split(','); N = N.replace(m_[0], t)
    for k, b in enumerate(ch): o_ = f'sk{i}_end' if k == len(ch)-1 else f'sk{i}_{k}'; add += f"wire {o_}; {b}_ASAP7_75t_R skb{i}_{k} (.A({ck if k == 0 else f'sk{i}_{k-1}'}), .Y({o_}));\n"
SKO = {i: SK[x['type']].split(',')[:3] for i, x in enumerate(I['items']) if x['type'] in SK}; json.dump(SKO, open(f'{o}.chains.json', 'w')); FL = ' '.join(f'm{i}/clk' for i, x in enumerate(I['items']) if x['type'] == 'bf_flane')
sko = '' if not a.opt else f'''catch {{{{rsz::repair_design_cmd 0 {a.sm} {a.sm} 0}}}} e
own_legal
estimate_parasitics -placement
rep "B1 before skew optimisation"
for {{set r 0}} {{$r < {a.opt}}} {{incr r}} {{
  set f [open {o}.paths w]; foreach w [find_timing_paths -path_delay max -group_count 400000] {{ puts $f "[get_property $w slack] [get_property [get_property $w startpoint] full_name] [get_property [get_property $w endpoint] full_name]" }}
  foreach w [find_timing_paths -path_delay max -group_count 100000 -from [get_pins {{{FL}}}]] {{ puts $f "[get_property $w slack] [get_property [get_property $w startpoint] full_name] [get_property [get_property $w endpoint] full_name]" }}; close $f
  catch {{exec env -u PYTHONHOME -u LD_LIBRARY_PATH {os.sys.executable} {os.path.dirname(os.path.abspath(__file__))}/skewopt.py {d}/info.json {o}.paths {o}.chains.json {o}.eco.tcl}} e; puts $e; source {o}.eco.tcl; own_legal; estimate_parasitics -placement; rep "B2 skew round $r"
}}
file delete {o}.paths {o}.eco.tcl
'''.replace('{{', '{').replace('}}', '}')
j_ = N.index('TIELOx1'); open(f'{o}.v', 'w').write(N[:j_]+add+N[j_:])
# gates of the flane enable next to the pin: the long way from the slices is then driven by repeaters only
gp = ''
if a.cfg[:2] == 'bp':
    cg = {}; dr = {}
    for m_ in re.finditer(r'(?m)^((?:AND2|NOR2|NAND4)\w*) (c\d+) \((.*)\);$', N): p_ = dict(re.findall(r'\.(\w+)\((\w+)\)', m_[3])); cg[m_[2]] = p_; dr[p_['Y']] = m_[2]
    bf_ = {m_[1]: dict(re.findall(r'\.(\w+)\((\w+)\)', m_[2])) for m_ in re.finditer(r'(?m)^BUFx4f_ASAP7_75t_R (c\d+) \((.*)\);$', N)}
    lef_ = open(f'{d}/macros.lef').read()
    for i, x in enumerate(I['items']):
        if x['type'] != 'bf_flane': continue
        l_ = re.search(rf'(?m)^\S+ m{i} \(.*$', N)[0]; b_ = re.search(rf"MACRO {x['master']}\n(.*?)END {x['master']}\n", lef_, re.S)[1]; q_ = re.search(r' PIN en\n.*?RECT (\S+) (\S+) (\S+) (\S+)', b_, re.S); px, py = (float(q_[1])+float(q_[3]))/2, (float(q_[2])+float(q_[4]))/2
        px = x['x']+(x['w']-px if x['o'] in ('MY', 'R180') else px); py = x['y']+(x['h']-py if x['o'] in ('MX', 'R180') else py); e_ = dr[re.search(r'\.en\((\w+)\)', l_)[1]]; y_ = cg[e_]['B']; g_ = [e_, dr[y_]]+[dr[cg[dr[y_]][k]] for k in 'ABCD']+[c for b_, p0 in bf_.items() if p0['A'] == y_ for c in [b_]+[c for c, p_ in cg.items() if p_.get('B') == p0['Y']]]
        for c in g_: gp += f'pg $b {c} {px:.3f} {py:.3f}\n'
    gp = 'proc pg {b n x y} { set i [$b findInst $n]; $i setLocation [expr round($x*1000)] [expr round($y*1000)]; $i setPlacementStatus PLACED }\nset b [[[ord::get_db] getChip] getBlock]\n'+gp
import segroute as G
PY = f'env -u PYTHONHOME -u LD_LIBRARY_PATH {os.sys.executable} {os.path.dirname(os.path.abspath(__file__))}'; ARG = f'{W} {a.cfg} {a.tag} {o}'
PROC = f"""
proc dump {{}} {{ {G.DUMP % (o+'.nets')} }}
proc ap {{n pre bl sl}} {{ set b [[[ord::get_db] getChip] getBlock]; set M [[ord::get_db] findMaster BUFx12f_ASAP7_75t_R]; set net [$b findNet $n]; set k 0; set NN {{}}; foreach {{p x y}} $bl {{ lappend NN [odb::dbNet_create $b "${{pre}}_n$k"]; incr k }}; set k 0
  foreach {{p x y}} $bl {{ set i [odb::dbInst_create $b $M "${{pre}}_$k"]; $i setLocation $x $y; $i setPlacementStatus PLACED; [$i findITerm A] connect [expr {{$p < 0 ? $net : [lindex $NN $p]}}]; [$i findITerm Y] connect [lindex $NN $k]; incr k }}
  foreach {{i t q}} $sl {{ set z [[$b findInst $i] findITerm $t]; $z disconnect; $z connect [lindex $NN $q] }} }}
proc insert {{args}} {{ dump; puts [eval exec {PY}/rins.py {ARG} $args 2>@1]; source {o}.eco.tcl; file delete {o}.eco.tcl; own_legal }}
proc routed {{k args}} {{ dump; puts [eval exec {PY}/rspef.py {ARG} $k $args 2>@1]; read_spef {o}_$k.spef; file delete {o}_$k.spef }}
"""
ALLB = ['BUFx4', 'BUFx4f', 'BUFx5', 'BUFx6f', 'BUFx8', 'BUFx10', 'BUFx12', 'BUFx12f', 'BUFx16f', 'BUFx24']; bufs = a.buf.split(',')
skw = f"""
for {{set r 0}} {{$r < {a.opt}}} {{incr r}} {{
  routed 1.0; rep "S$r routed"
  set f [open {o}.paths w]; foreach w [find_timing_paths -path_delay max -group_count 400000] {{ puts $f "[get_property $w slack] [get_property [get_property $w startpoint] full_name] [get_property [get_property $w endpoint] full_name]" }}
  foreach w [find_timing_paths -path_delay max -group_count 100000 -from [get_pins {{{FL}}}]] {{ puts $f "[get_property $w slack] [get_property [get_property $w startpoint] full_name] [get_property [get_property $w endpoint] full_name]" }}; close $f
  catch {{exec {PY}/skewopt.py {d}/info.json {o}.paths {o}.chains.json {o}.eco.tcl}} e; puts $e; source {o}.eco.tcl; own_legal
}}
file delete {o}.paths {o}.eco.tcl
""" if a.opt else ''
lds = f'dump; puts [exec {PY}/ldskew.py {d}/info.json {o} {o}.eco.tcl {a.ldskew}]; source {o}.eco.tcl; file delete {o}.eco.tcl; own_legal; estimate_parasitics -placement; rep "L delayed clock of the load registers"\n' if a.ldskew else ''
BODY = f'write_db {o}.odb\nputs DONE\nexit\n' if a.stage == 'place' else f"""
rc {a.rc}; estimate_parasitics -placement; rep "A repeaters on routes, ideal clock"
use {{BUFx12f}}
rsz::repair_design_cmd 0 {a.sm} {a.sm} 0
use {{BUFx8 BUFx12f}}
clock_tree_synthesis -clk_nets clk -root_buf BUFx12f_ASAP7_75t_R -buf_list "BUFx8_ASAP7_75t_R BUFx12f_ASAP7_75t_R" -sink_clustering_enable -sink_clustering_size 30 -sink_clustering_max_diameter 60 -balance_levels
set_propagated_clock [get_clocks c]
repair_clock_nets
own_legal
estimate_parasitics -placement; rep "B after clock tree"
write_db {o}_b.odb
use {{BUFx4f BUFx6f BUFx12f BUFx16f}}
set_false_path -from [get_pins m*/clk]; catch {{repair_timing -setup -repair_tns {a.tns}}} e; puts $e; unset_path_exceptions -from [get_pins m*/clk]; own_legal; estimate_parasitics -placement; rep "H paths from control flops repaired"
{lds}{skw}
proc viol {{}} {{ with_output_to_variable s {{report_check_types -max_slew -max_capacitance -violators}}; set b [[[ord::get_db] getChip] getBlock]; set f [open {o}.viol w]; foreach l [split $s "\\n"] {{ if {{[regexp {{^ *(\\S+)/(\\S+) .*VIOL}} $l x i p]}} {{ set z [$b findInst $i]; if {{$z ne "NULL"}} {{ set t [$z findITerm $p]; if {{$t ne "NULL" && [$t getNet] ne "NULL"}} {{ puts $f [[$t getNet] getName] }} }} }} }}; close $f }}
use {{BUFx4f BUFx6f BUFx12f BUFx16f}}
rc 1.0; estimate_parasitics -placement; rep "H estimate"
catch {{repair_timing -hold -hold_margin {a.hm0} -allow_setup_violations}} e; puts $e; own_legal
proc newrep {{h l}} {{ viol; if {{$l}} {{ exec cat {o}.long >> {o}.viol }}; exec sort -u -o {o}.viol {o}.viol; set ::env(RPRE) "rc${{h}}x"; insert --only {o}.viol; routed 1.0; rep "V$h routed after new repeaters" }}
for {{set h 0}} {{$h < {a.fix}}} {{incr h}} {{
  routed 1.0; rep "R$h routed"
  if {{$::viol > 0 || $h == 0}} {{ newrep $h [expr {{$h == 0}}] }}
  if {{[string trim $::hold] >= ($h < 2 ? {a.hm}-5 : 0)}} break
  if {{$h < {a.fix}-1}} {{ catch {{repair_timing -hold -hold_margin {a.hm} -allow_setup_violations}} e; puts $e; own_legal }}
}}
for {{set h 10}} {{$h < 14 && $::viol > 0}} {{incr h}} {{ newrep $h 0 }}
puts "=== CHECK"
report_design_area
check_placement -verbose
puts PLACE_OK
write_db {o}.odb
puts DONE
exit
"""
open(f'{o}.tcl', 'w').write(f"""read_lef {PL}/lef/asap7_tech_1x_201209.lef
read_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_lef {d}/macros.lef
read_liberty {W}/lib/asap7/sta.lib
read_liberty {o}.lib
proc own_legal {{}} {{
  set b [[[ord::get_db] getChip] getBlock]; set bl {{}}; set ce {{}}; set in {{}}
  foreach i [$b getInsts] {{ set m [$i getMaster]; set bb [$i getBBox]; if {{[$i isFixed]}} {{ lappend bl "[$bb xMin] [$bb yMin] [$bb xMax] [$bb yMax]" }} else {{ lappend in $i; lappend ce "[$bb xMin] [$bb yMin] [$m getWidth] [regexp {{^(clkbuf|skb|c[0-9]+$|kf|ki)}} [$i getName]]" }} }}
  set r [$b getDieArea]; set f [open {o}.lgin w]; puts $f "[$r xMax] [$r yMax] [llength $bl] [llength $ce] [llength [$b getRows]]"; foreach r [$b getRows] {{ set bb [$r getBBox]; puts $f "[$bb xMin] [$bb yMin] [$bb xMax] [expr {{[$r getOrient] eq "MX"}}]" }}; puts $f [join $bl "\\n"]; puts $f [join $ce "\\n"]; close $f
  catch {{exec {W}/legal < {o}.lgin > {o}.lgout 2> {o}.lgerr}}; set f [open {o}.lgerr]; puts [read $f]; close $f; set f [open {o}.lgout]
  foreach i $in {{ gets $f l; lassign $l x y r; if {{$x >= 0}} {{ $i setOrient [expr {{$r ? "MX" : "R0"}}]; $i setLocation $x $y; $i setPlacementStatus PLACED }} }}; close $f; file delete {o}.lgin {o}.lgout {o}.lgerr
}}
proc gated {{nm}} {{ set n [[[[ord::get_db] getChip] getBlock] findNet $nm]; set t [$n getFirstOutput]; if {{$t ne "NULL" && [string match ICG* [[[$t getInst] getMaster] getName]]}} {{ return [[$t getInst] getName] }}; return "" }}
proc rc {{k}} {{ set_wire_rc -signal -resistance [expr 1.07e-2*$k] -capacitance [expr 1.44E-01*$k]; set_wire_rc -clock -resistance 1.22e-2 -capacitance 1.75E-01 }}
proc use {{l}} {{ foreach b {{{' '.join(ALLB)}}} {{ if {{$b in $l}} {{ unset_dont_use "*/${{b}}_ASAP7*" }} else {{ set_dont_use "*/${{b}}_ASAP7*" }} }} }}
proc rep {{t}} {{ puts "=== $t [clock format [clock seconds] -format %H:%M:%S]"; report_worst_slack -max; report_tns; with_output_to_variable s {{report_worst_slack -min}}; puts $s; regexp {{slack (\\S+)}} $s x ::hold; with_output_to_variable s {{report_check_types -max_slew -max_capacitance -violators}}; set ::viol [regexp -all VIOL $s]; puts "violations $::viol" }}
proc fix {{t {{m {a.sm}}}}} {{ for {{set k 0}} {{$k < {a.fix}}} {{incr k}} {{ own_legal; estimate_parasitics -placement; rep "$t.$k"; if {{$::viol == 0}} {{ return }}; catch {{rsz::repair_design_cmd 0 $m $m 0}} e; puts $e }}; own_legal; estimate_parasitics -placement; rep "$t.end" }}
{PROC}read_verilog {o}.v
link_design top
create_clock -name c -period {a.T} [get_ports clk]
set din {{}}; foreach p [all_inputs] {{ if {{[get_property $p full_name] ne "clk"}} {{lappend din $p}} }}
create_clock -name io -period {a.T}
set_max_transition 320 [current_design]
set_clock_latency 550 [get_clocks io]
set_input_delay 300 -clock io $din
set_output_delay 200 -clock io [all_outputs]
set_false_path -from [get_ports {{lut* thr* kick* kper* max_it* dump* et_en* max_slots*}}]
foreach p {{*/*x1p* */*xp* */SDF* */CK* */ICG* */BUFx2_* */BUFx3_* */HB*}} {{catch {{set_dont_use $p}}}}
initialize_floorplan -die_area "0 0 {I['W']:.3f} {I['H']:.3f}" -core_area "0 0 {I['W']:.3f} {I['H']:.3f}" -site asap7sc7p5t
source {PL}/openRoad/make_tracks.tcl
source {d}/place.tcl
tapcell -distance 25 -tapcell_master TAPCELL_ASAP7_75t_R -halo_width_x 0.108 -halo_width_y 0.27
source {PL}/setRC.tcl
rc {a.rc}
global_placement -skip_io -density {a.density} -bin_grid_count 256 -overflow 0.2
place_pins -hor_layers {{M4 M6 M8}} -ver_layers {{M5 M7 M9}}
{gp}own_legal
insert
{BODY}""")
t = time.time(); r = subprocess.run([f'{W}/or.sh', f'{o}.tcl', f'{o}.log'], env=dict(os.environ, THR='1')); L = open(f'{o}.log').read(); print(a.cfg, a.tag, a.out, 'exit', r.returncode, f'{time.time()-t:.0f} s'); print('\n'.join(re.findall(r'(?m)^(?:===.*|worst slack.*|tns.*|violations.*|Design area.*|LEGAL.*|.*Inserted.*|.*esized.*|\[ERROR.*|Error.*|PLACE_OK|DONE)$', L)))
