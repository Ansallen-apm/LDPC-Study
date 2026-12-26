#!/usr/bin/env python3
"""toproute.py WORK CONFIG TAG [--thr 1] [--it 30] [--adj .25]: top-level cell placement (control logic in the channels) and global routing of the
floorplan made by topfp.py, without repeaters (they are added by toptime.py). M6-M9 above the macros, M2-M9 in the channels. Appends one line to
WORK/top/route.jsonl: overflow, usage per layer, length per bus type."""
import argparse, json, re, os, sys, subprocess, collections, time
a = argparse.ArgumentParser(); a.add_argument('work'); a.add_argument('cfg'); a.add_argument('tag'); a.add_argument('--it', type=int, default=30); a.add_argument('--adj', type=float, default=.25); a.add_argument('--thr', type=int, default=1); a.add_argument('--suf', default=''); a.add_argument('--open', action='store_true'); a = a.parse_args()
W = os.path.abspath(a.work); S = os.path.dirname(W); PL = f'{S}/git/orfs/flow/platforms/asap7'; d = f'{W}/top/{a.cfg}/{a.tag}'; I = json.load(open(f'{d}/info.json'))
s = a.suf or ('_open' if a.open else ''); lef = f'{d}/macros.lef'
# --open: M4 and M5 above a macro may be used by top-level wires as far as the routed unit left them free: capacity = 1 - (tracks used by the unit) - 0.25
# (0.25 = power straps, spacing, pin access; the same margin as on M6-M9). Without --open M1-M5 are fully blocked above macros.
if a.open:
    lef = f'{d}/macros_open.lef'; open(lef, 'w').write(re.sub(r'  LAYER M[45] ;\n   RECT 0 0 [^\n]*\n', '', open(f'{d}/macros.lef').read())); use = {}
    def used(u):
        if u not in use:
            p = f"{W}/impl/{u if '/' in u else a.cfg+'/'+u}/route.log"; p = p if os.path.exists(p) else p.replace('/p4/', '/p4f4/').replace('/p4f4r/', '/p4f4/'); t = open(p).read() if os.path.exists(p) else ''; q = {l: re.findall(rf'wire length on LAYER {l} = (\d+)', t) for l in ('M4', 'M5')}
            fp = re.search(r'-die_area "0 0 (\S+) (\S+)"', open(p.replace('route.log', 'fp.tcl')).read()) if t else None; ok = fp and all(q.values()) and 'Complete detail routing' in t
            use[u] = tuple(int(q[l][-1])*.048/(float(fp[1])*float(fp[2])) for l in ('M4', 'M5')) if ok else (.2, .15); print('unit', u, 'M4/M5 use', [round(x, 3) for x in use[u]], '' if ok else '(assumed, not routed yet)')
        return use[u]
    A = sum(m['w']*m['h'] for m in I['items']); av = [min(.95, .25+sum(m['w']*m['h']*used(m['unit'])[k] for m in I['items'])/I['area']) for k in (0, 1)]  # one value per layer (area mean):
    # the region adjustment command of this OpenROAD version removes almost all capacity whatever the value, so it is not used
    print('M4/M5 adjustment', [round(x, 3) for x in av])
open(f'{d}/gr{s}.tcl', 'w').write(f"""read_lef {PL}/lef/asap7_tech_1x_201209.lef
read_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_lef {lef}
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
set_global_routing_layer_adjustment M2-M3 0.5
set_global_routing_layer_adjustment M4 {av[0] if a.open else .5:.3f}
set_global_routing_layer_adjustment M5 {av[1] if a.open else .5:.3f}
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
hpwl = re.search(r'pin HPWL \S+ -> (\S+)', I['sa'])[1]; o = dict(cfg=a.cfg, tag=a.tag, suf=s, area=I['area'], cell_frac=I['cell']/I['area'], adj=a.adj, open=a.open, adj45=av if a.open else None, it=a.it, layers=lay, wl_um={k: round(v) for k, v in wl.items()}, nets=nn, max_um={k: round(v) for k, v in mx.items()}, hpwl_um=float(hpwl), total_um=round(sum(wl.values())), sec=round(time.time()-t))
open(f'{W}/top/route.jsonl', 'a').write(json.dumps(o)+'\n'); print(json.dumps(o))
