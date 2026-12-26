#!/usr/bin/env python3
"""pnr.py WORK CONFIG:UNIT [--util 65] [--ar 1] [--h um] [--thr 1] [--redo STEP]: unit-level place and route on ASAP7.
E9b netlist (syn.v, unchanged) -> floorplan with tap cells and power grid (M1/M2 rails, M5 straps) -> placement -> area pins on M6 (nearest free grid
slot to the pin's own cells) -> placement, repair_design -> CTS -> repair_timing setup+hold -> detailed placement, fill -> global and detailed routing on
M2-M5 (M6 only for the pins) -> OpenRCX -> STA setup and hold with SPEF. Results: WORK/impl/CONFIG/UNIT/route.{odb,v,spef,sdf} and sta.log. Resumable."""
import argparse, os, re, sys, subprocess, math, time, json
import numpy as np
from units import *
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cu'); a.add_argument('--util', type=float, default=65); a.add_argument('--ar', type=float, default=1.); a.add_argument('--h', type=float, default=0); a.add_argument('--thr', type=int, default=1); a.add_argument('--tag', default=''); a.add_argument('--syn', default='')
a.add_argument('--imin', type=float, default=130, help='earliest input arrival, ps (hold)'); a.add_argument('--top', default='M5'); a.add_argument('--stop', default=''); a = a.parse_args(); W = os.path.abspath(a.work); cfg, n = a.cu.split(':'); C = CFG[cfg]; u = units(C, W)[0][n] if n in units(C, W)[0] else None
S = os.path.dirname(W); PL = f'{S}/git/orfs/flow/platforms/asap7'; L = f'{W}/lib/asap7'; src = a.syn or next(p for p in (f'{S}/e9b/impl/asap7/{cfg}/{n}/syn.v', f'{W}/impl/asap7/{cfg}/{n}/syn.v') if os.path.exists(p))
d = f'{W}/impl/{cfg}/{n}{a.tag}'; os.makedirs(d, exist_ok=True); PER = 1000
# assumed arrival / required margins at the unit boundary (ps): first estimate of the neighbour's logic plus top-level wire; the real values are checked in xsta.py
IO = {'lane': (330, 300), 'flane': (280, 250), 'fix': (330, 300), 'slice': (330, 300), 'synd': (300, 330), 'weight': (400, 300), 'cnu': (300, 200), 'cmem': (300, 300), 'col': (300, 300)}
grp = 'fix' if 'zlane' in n else [g for g in ('flane', 'lane', 'slice', 'synd', 'phase', 'cnu', 'cmem', 'col') if g in n][0]; grp = {'phase': 'weight'}.get(grp, grp); idl, odl = IO[grp]
HEAD = f"""read_lef {PL}/lef/asap7_tech_1x_201209.lef
read_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_liberty {L}/sta.lib
"""
CONS = f"""create_clock -name c -period {PER} [get_ports clk]
set din {{}}; foreach p [all_inputs] {{ if {{[get_property $p full_name] ne "clk"}} {{lappend din $p}} }}
set_input_delay -max {idl} -clock c $din
set_input_delay -min {a.imin:g} -clock c $din
set_output_delay -max {odl} -clock c [all_outputs]
set_output_delay -min -60 -clock c [all_outputs]
set_input_transition 20 [all_inputs]
set_load 2 [all_outputs]
foreach p {{*/*x1p* */*xp* */SDF* */CK* */ICG*}} {{catch {{set_dont_use $p}}}}
source {PL}/setRC.tcl
"""
def go(name, body, need):
    out = f'{d}/{need}'
    if os.path.exists(out): return
    open(f'{d}/{name}.tcl', 'w').write(body+'\nexit\n'); t = time.time(); r = subprocess.run([f'{W}/or.sh', f'{d}/{name}.tcl', f'{d}/{name}.log'], env=dict(os.environ, THR=str(a.thr)))
    if r.returncode or not os.path.exists(out): print(open(f'{d}/{name}.log').read()[-1500:]); sys.exit(f'{a.cu} failed in {name}')
    print(a.cu, name, f'{time.time()-t:.0f} s', flush=True)
area = float(re.findall(r'Design area (\S+)', open(f'{os.path.dirname(src)}/place.log').read())[-1]) if os.path.exists(f'{os.path.dirname(src)}/place.log') else json.load(open(f'{os.path.dirname(src)}/area.json'))
die = area/(a.util/100); H = a.h or math.sqrt(die/a.ar); RH = .27; H = round(H/(2*RH))*2*RH; WD = round(die/H/.432)*.432; core = f'0 0 {WD:.3f} {H:.3f}'
go('fp', f"""{HEAD}read_verilog {src}
link_design unit
{CONS}
initialize_floorplan -die_area "{core}" -core_area "{core}" -site asap7sc7p5t
source {PL}/openRoad/make_tracks.tcl
tapcell -distance 25 -tapcell_master TAPCELL_ASAP7_75t_R -endcap_master TAPCELL_ASAP7_75t_R
add_global_connection -net {{VDD}} -inst_pattern {{.*}} -pin_pattern {{^VDD$}} -power
add_global_connection -net {{VSS}} -inst_pattern {{.*}} -pin_pattern {{^VSS$}} -ground
global_connect
set_voltage_domain -name {{CORE}} -power {{VDD}} -ground {{VSS}}
define_pdn_grid -name {{top}} -voltage_domains {{CORE}} -pins {{M5}}
add_pdn_stripe -grid {{top}} -layer {{M1}} -width {{0.018}} -pitch {{0.54}} -offset {{0}} -followpins
add_pdn_stripe -grid {{top}} -layer {{M2}} -width {{0.018}} -pitch {{0.54}} -offset {{0}} -followpins
add_pdn_stripe -grid {{top}} -layer {{M5}} -width {{0.12}} -spacing {{0.072}} -pitch {{5.4}} -offset {{0.300}}
add_pdn_connect -grid {{top}} -layers {{M1 M2}}
add_pdn_connect -grid {{top}} -layers {{M2 M5}}
pdngen
global_placement -skip_io -density {min(.95, a.util/100+.1):.2f}
set f [open {d}/pins.txt w]
set block [[[ord::get_db] getChip] getBlock]
foreach bt [$block getBTerms] {{ set net [$bt getNet]; if {{[$net getSigType] in {{POWER GROUND}}}} continue
  set sx 0; set sy 0; set k 0; foreach it [$net getITerms] {{ set b [[$it getInst] getBBox]; incr sx [expr ([$b xMin]+[$b xMax])/2]; incr sy [expr ([$b yMin]+[$b yMax])/2]; incr k }}
  if {{$k == 0}} {{set k 1}}; puts $f "[$bt getName] [expr $sx/$k] [expr $sy/$k] [[$net getBlock] getDbUnitsPerMicron]" }}
close $f
write_db {d}/fp.odb
""", 'fp.odb')
if not os.path.exists(f'{d}/pins.tcl'):
    P = [l.split() for l in open(f'{d}/pins.txt')]; dbu = float(P[0][3]); xy = np.array([[float(p[1])/dbu, float(p[2])/dbu] for p in P])
    # grid: M6 tracks y = .016+.064 k, pin 0.128 x 0.032; steps chosen so that at least 1.3 x as many slots as pins exist
    ys, xs = .128, .288
    while True:
        gx = np.arange(.36, WD-.36, xs); gy = .016+.064*np.round((np.arange(.36, H-.36, ys)-.016)/.064); N = len(gx)*len(gy)
        if N > 1.8*len(P) and (ys < .5 or xs < .9): ys, xs = (ys+.064, xs) if ys < xs*.7 else (ys, xs+.048); continue
        break
    # slots must stay clear of nothing on M6 (the unit has no M6 straps); M5 straps below block vias: skip slots over them. E13: no pin row on a 3.78 um boundary (the detailed router fails there: DRT-0255)
    sx = [x for x in gx if not any(abs(((x-.3-o)+2.7) % 5.4-2.7) < .06+.064+.02 for o in (0, .192))]; gx = np.array(sx); gy = np.array([y for y in gy if abs((y+1.89) % 3.78-1.89) > .05]); N = len(gx)*len(gy); assert N >= len(P), (N, len(P))
    from scipy.spatial import cKDTree
    G = np.array([(x, y) for x in gx for y in gy]); T = cKDTree(G); free = np.ones(len(G), bool); order = np.argsort(np.linalg.norm(xy-[WD/2, H/2], axis=1)); pos = {}
    for i in order:
        k = 16
        while True:
            q = T.query(xy[i], min(k, len(G)))[1]; q = q[free[q]]
            if len(q): break
            k *= 4
        free[q[0]] = False; pos[i] = G[q[0]]
    with open(f'{d}/pins.tcl', 'w') as f:
        for i, p in enumerate(P): f.write(f'place_pin -pin_name {{{p[0]}}} -layer M6 -location {{{pos[i][0]:.3f} {pos[i][1]:.3f}}} -pin_size {{0.128 0.032}}\n')
    dist = np.linalg.norm(np.array([pos[i] for i in range(len(P))])-xy, axis=1); print(a.cu, 'pins', len(P), 'slots', N, f'step {xs:.3f} {ys:.3f} mean displacement {dist.mean():.2f} max {dist.max():.2f} um; die {WD:.2f} x {H:.2f}', flush=True)
go('place', f"""{HEAD}read_db {d}/fp.odb
{CONS}
source {d}/pins.tcl
global_placement -density {min(.95, a.util/100+.1):.2f}
estimate_parasitics -placement
buffer_ports -outputs
repair_design
detailed_placement
estimate_parasitics -placement
puts "=== placed"
report_worst_slack -max
report_design_area
set_wire_rc -clock -layer M5
clock_tree_synthesis -clk_nets clk -root_buf BUFx8_ASAP7_75t_R -buf_list "BUFx4_ASAP7_75t_R BUFx8_ASAP7_75t_R" -sink_clustering_enable -sink_clustering_size 30 -sink_clustering_max_diameter 30 -balance_levels
set_propagated_clock [all_clocks]
detailed_placement
estimate_parasitics -placement
puts "=== cts"
report_clock_skew
report_worst_slack -max
report_worst_slack -min
catch {{repair_timing -setup -setup_margin 20}} e
catch {{repair_timing -hold -hold_margin 10}} e; puts $e
detailed_placement
optimize_mirroring
check_placement -verbose
estimate_parasitics -placement
puts "=== repaired"
report_worst_slack -max
report_worst_slack -min
report_design_area
filler_placement {{FILLERxp5_ASAP7_75t_R FILLER_ASAP7_75t_R DECAPx1_ASAP7_75t_R DECAPx2_ASAP7_75t_R DECAPx4_ASAP7_75t_R DECAPx6_ASAP7_75t_R DECAPx10_ASAP7_75t_R}}
global_connect
write_db {d}/place.odb
""", 'place.odb')
if a.stop == 'place': sys.exit(0)
go('route', f"""{HEAD}read_db {d}/place.odb
{CONS}
set_propagated_clock [all_clocks]
foreach n {{zero_ one_}} {{ set x [[[[ord::get_db] getChip] getBlock] findNet $n]; if {{$x ne "NULL" && [llength [$x getITerms]] == 0}} {{odb::dbNet_destroy $x}} }}
set_global_routing_layer_adjustment M2-{a.top} 0.2
{'set_global_routing_layer_adjustment M6 0.95' if a.top == 'M5' else ''}
set_routing_layers -signal M2-M6 -clock M2-M6
global_route -congestion_iterations 50 -allow_congestion -guide_file {d}/route.guide
detailed_route -output_drc {d}/drc.rpt -output_maze /dev/null -bottom_routing_layer M2 -top_routing_layer M6 -droute_end_iter 40 -verbose 1
write_db {d}/route.odb
""", 'route.odb')
go('rcx', f"""{HEAD}read_db {d}/route.odb
{CONS}
set_propagated_clock [all_clocks]
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file {PL}/rcx_patterns.rules
write_spef {d}/route.spef
read_spef {d}/route.spef
puts "=== routed"
report_worst_slack -max
report_worst_slack -min
report_clock_skew
report_design_area
puts "=== r2r"
report_checks -path_delay max -from [all_registers -clock_pins] -to [all_registers -data_pins] -format end
report_checks -path_delay min -from [all_registers -clock_pins] -to [all_registers -data_pins] -format end
puts "=== paths"
report_checks -path_delay max -format full_clock_expanded
report_checks -path_delay min -format full_clock_expanded
report_check_types -max_slew -max_capacitance -violators -format slack_only > {d}/viol.txt
report_wire_length -net * -detailed_route -file {d}/wl.csv
write_verilog {d}/route.v
write_sdf -no_timestamp {d}/route.sdf
exec touch {d}/done
""", 'done')
t = open(f'{d}/rcx.log').read(); drc = open(f'{d}/drc.rpt').read().count('violation type') if os.path.exists(f'{d}/drc.rpt') else -1
ws = re.findall(r'worst slack (\S+)', t); print(a.cu+a.tag, f'die {WD:.2f}x{H:.2f}', 'cells', re.findall(r'Design area (\S+) u\^2 (\S+)', t)[-1], 'setup/hold', ws, 'DRC', drc, flush=True)
