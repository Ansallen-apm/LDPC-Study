#!/usr/bin/env python3
"""toproute.py WORK CONFIG TAG [--thr 1] [--it 30] [--adj .25]: top-level cell placement (control logic in the channels) and global routing of the
floorplan made by topfp.py, without repeaters (they are added by toptime.py). M6-M9 above the macros, M2-M9 in the channels. Appends one line to
WORK/top/route.jsonl: overflow, usage per layer, length per bus type."""
import argparse, json, re, os, sys, subprocess, collections, time
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--it', type=int, default=30); a.add_argument('--adj', type=float, default=.25); a.add_argument('--thr', type=int, default=1); a.add_argument('--suf', default=''); a = a.parse_args()
W = os.path.abspath(a.work); S = os.path.dirname(W); PL = f'{S}/git/orfs/flow/platforms/asap7'; d = f'{W}/top/{a.cfg}/{a.tag}'; I = json.load(open(f'{d}/info.json'))
s = a.suf
open(f'{d}/gr{s}.tcl', 'w').write(f"""read_lef {PL}/lef/asap7_tech_1x_201209.lef
read_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_lef {d}/macros.lef
read_liberty {W}/lib/asap7/sta.lib
read_verilog {d}/net.v
link_design top
create_clock -name c -period 1000 [get_ports clk]
initialize_floorplan -die_area "0 0 {I['W']:.3f} {I['H']:.3f}" -core_area "0 0 {I['W']:.3f} {I['H']:.3f}" -site asap7sc7p5t
source {PL}/openRoad/make_tracks.tcl
source {d}/place.tcl
tapcell -distance 25 -tapcell_master TAPCELL_ASAP7_75t_R -halo_width_x 0.108 -halo_width_y 0.27
source {PL}/setRC.tcl
global_placement -skip_io -density 0.6
place_pins -hor_layers {{M4 M6 M8}} -ver_layers {{M5 M7 M9}}
detailed_placement
write_db {d}/pl{s}.odb
set_global_routing_layer_adjustment M2-M5 0.5
set_global_routing_layer_adjustment M6-M9 {a.adj}
set_routing_layers -signal M2-M9 -clock M4-M9
global_route -congestion_iterations {a.it} -allow_congestion -verbose
report_wire_length -net * -global_route -file {d}/wl{s}.csv
write_db {d}/gr{s}.odb
estimate_parasitics -global_routing
exit
""")
t = time.time(); r = subprocess.run([f'{W}/or.sh', f'{d}/gr{s}.tcl', f'{d}/gr{s}.log'], env=dict(os.environ, THR=str(a.thr))); L = open(f'{d}/gr{s}.log').read()
if r.returncode or 'Final congestion report' not in L: print(L[-1500:]); sys.exit(1)
rep = L.split('Final congestion report')[1]; lay = {m[1]: [int(m[2]), int(m[3]), float(m[4]), m[5]] for m in re.finditer(r'^(M\d|Total)\s+(\d+)\s+(\d+)\s+(\S+)%\s+(.*)$', rep, re.M)}
wl = collections.defaultdict(float); nn = collections.Counter(); mx = collections.defaultdict(float)
for l in open(f'{d}/wl{s}.csv'):
    q = re.match(r'grt: (\S+) (\S+)', l)
    if q: k = I['bus'].get(q[1], 'control'); v = float(q[2]); wl[k] += v; nn[k] += 1; mx[k] = max(mx[k], v)
hpwl = re.search(r'pin HPWL \S+ -> (\S+)', I['sa'])[1]; o = dict(cfg=a.cfg, tag=a.tag, suf=s, area=I['area'], cell_frac=I['cell']/I['area'], adj=a.adj, it=a.it, layers=lay, wl_um={k: round(v) for k, v in wl.items()}, nets=nn, max_um={k: round(v) for k, v in mx.items()}, hpwl_um=float(hpwl), total_um=round(sum(wl.values())), sec=round(time.time()-t))
open(f'{W}/top/route.jsonl', 'a').write(json.dumps(o)+'\n'); print(json.dumps(o))
