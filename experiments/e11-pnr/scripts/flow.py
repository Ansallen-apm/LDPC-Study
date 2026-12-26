#!/usr/bin/env python3
"""Unit-level implementation and power.
  flow.py LIB CONFIG WORK [--units a,b] [--rber 0.002,...] [--nosdf] [--wire 1.0]
synthesis (yosys/abc) -> placement and buffering (OpenROAD, estimated wires) -> gate simulation of recorded RTL vectors with SDF delays
(outputs are checked against the RTL) -> per-net toggles -> OpenSTA power inside OpenROAD. Results: WORK/res/CONFIG_LIB.json"""
import argparse, json, os, re, subprocess, sys, collections
from units import *
a = argparse.ArgumentParser(); a.add_argument('lib'); a.add_argument('cfg'); a.add_argument('work'); a.add_argument('--units', default=''); a.add_argument('--rber', default='0.002,0.004,0.006')
a.add_argument('--nosdf', action='store_true'); a.add_argument('--wire', type=float, default=1.0); a.add_argument('--tag', default=''); a.add_argument('--orfs', default=''); a.add_argument('--impl', action='store_true'); a.add_argument('--dir', default='impl/asap7'); a = a.parse_args()
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.abspath(a.work); C = CFG[a.cfg]
PL = f"{a.orfs or W+'/../git/orfs'}/flow/platforms/{a.lib}"; L = f'{W}/lib/{a.lib}'; OR = f'{W}/dl/orpkg/bin/openroad'
a.orfs = a.orfs or os.environ.get('ORFS', ''); PL = PL if not a.orfs else f'{a.orfs}/flow/platforms/{a.lib}'
env = dict(os.environ, LD_LIBRARY_PATH=f'{W}/mamba/envs/or/lib', PYTHONHOME=f'{W}/mamba/envs/or', TCL_LIBRARY=f'{W}/mamba/envs/or/lib/tcl8.6', QT_QPA_PLATFORM='offscreen')
A7 = a.lib == 'asap7'; V = 0.7 if A7 else 1.1; PER = 1000 if A7 else 2500  # ps; liberty unit ps (asap7) / ns (nangate45)
PU = PER if A7 else PER/1000; FF = 1.0  # both libraries use fF
icg = 'module clkgate(input CK, input E, output GCK); ' + ("ICGx2_ASAP7_75t_R u(.CLK(CK), .ENA(E), .SE(1'b0), .GCLK(GCK));" if A7 else 'CLKGATE_X2 u(.CK(CK), .E(E), .GCK(GCK));') + ' endmodule'
icg += ' module latgate(input CK, input E, output G); wire n; assign n = ~E; NOR2x2_ASAP7_75t_R u(.A(CK), .B(n), .Y(G)); endmodule module dffone(input CK, input D, output Q); wire n; assign n = ~D; DFFHQNx2_ASAP7_75t_R u(.CLK(CK), .D(n), .QN(Q)); endmodule module latcell(input G, input D, output Q); DHLx1_ASAP7_75t_R u(.CLK(G), .D(D), .Q(Q)); endmodule'
BOTH = os.environ.get('BOTH', '1') != '0'  # also count settled toggles
def run(cmd, log, **k):
    r = subprocess.run(cmd, stdout=open(log, 'w'), stderr=subprocess.STDOUT, **k)
    if r.returncode: print('\n'.join(l for l in open(log).read().split('\n') if 'STA-1212' not in l)[-2500:]); sys.exit(f'failed: {cmd}')
def synth(u, d):
    src = f"{H}/rtl/common.sv {H}/rtl/{C['kind']}_units.sv" + (f' {H}/rtl/bf_path.sv' if u['mod'].startswith('path') else ''); open(f'{d}/icg.v', 'w').write(icg)
    drv, load = ('BUFx2_ASAP7_75t_R', 3.898) if A7 else ('BUF_X1', 3.898)
    open(f'{d}/abc.constr', 'w').write(f'set_driving_cell {drv}\nset_load {load} [all_outputs]\n')
    open(f'{d}/abc.script', 'w').write(f'strash\nifraig\nscorr\ndc2\ndc2\nstrash\n&get -n\n&dch -f\n&nf\n&put\nbuffer -c -N 16\ntopo\nstime -p\nupsize -D {int(PER*u.get('abcd', .55))}\ndnsize -D {int(PER*u.get('abcd', .55))}\nstime -p\n')
    P = ' '.join(f'-chparam {k} {v}' for k, v in u['par'].items())
    hi, lo = ('TIEHIx1_ASAP7_75t_R H', 'TIELOx1_ASAP7_75t_R L') if A7 else ('LOGIC1_X1 Z', 'LOGIC0_X1 Z')
    open(f'{d}/syn.ys', 'w').write(f"""read_liberty -lib -ignore_miss_func {L}/sta.lib
read_verilog -sv -DSYNTH {src} {d}/icg.v
hierarchy -check -top {u['mod']} {P}
synth -top {u['mod']} -flatten -run begin:fine
synth -run fine:check -noabc
dfflibmap -liberty {L}/syn.lib
opt
abc -liberty {L}/syn.lib -script {d}/abc.script -constr {d}/abc.constr
opt_clean -purge
hilomap -singleton -hicell {hi} -locell {lo}
rename -top unit
select -module unit
rename -enumerate -pattern cg_%_ unit/t:*ICG* unit/t:CLKGATE*
select -clear
check
stat -liberty {L}/sta.lib
splitnets
write_verilog -noattr -noexpr -nohex -nodec {d}/syn.v
""")
    run(['yosys', '-q', '-l', f'{d}/yosys.log', '-s', f'{d}/syn.ys'], f'{d}/yosys.out')
def loadlef():
    if A7: return f"read_lef {PL}/lef/asap7_tech_1x_201209.lef\nread_lef {PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef\n"
    return f"read_lef {PL}/lef/NangateOpenCellLibrary.tech.lef\nread_lef {PL}/lef/NangateOpenCellLibrary.macro.mod.lef\n"
def place(u, d):
    site, h, v = ('asap7sc7p5t', 'M2 M4 M6 M8', 'M3 M5 M7 M9') if A7 else ('FreePDK45_38x28_10R_NP_162NW_34O', 'metal3 metal5 metal7', 'metal2 metal4 metal6')
    trk = f'source {PL}/openRoad/make_tracks.tcl' if A7 else f'source {PL}/make_tracks.tcl'
    ck = f'create_clock -name c -period {PU} [get_ports clk]\nset_input_delay 0 -clock c [all_inputs]\nset_output_delay 0 -clock c [all_outputs]' if u['mod'] != 'rot' else f'create_clock -name c -period {PU}\nset_input_delay 0 -clock c [all_inputs]\nset_output_delay 0 -clock c [all_outputs]'
    open(f'{d}/place.tcl', 'w').write(f"""{loadlef()}read_liberty {L}/sta.lib
read_verilog {d}/syn.v
link_design unit
{ck}
foreach p {{{'*/*x1p* */*xp* */SDF* */CK*' if A7 else '*/CLKBUF* */SDFF*'}}} {{catch {{set_dont_use $p}}}}
set util 60
set r [catch {{initialize_floorplan -utilization $util -aspect_ratio 1 -core_space 1 -site {site}}} e]
if {{$r}} {{puts $e; exit 1}}
{trk}
source {PL}/setRC.tcl
if {{[catch {{place_pins -hor_layers "{h}" -ver_layers "{v}" -random -min_distance 1 -min_distance_in_tracks}} e]}} {{puts "PINS: $e"; puts "placing pins on every layer failed"; exit 1}}
global_placement -density 0.7 -skip_initial_place
estimate_parasitics -placement
buffer_ports -outputs
repair_design
detailed_placement
estimate_parasitics -placement
puts "=== timing"
report_checks -path_delay max -format end -group_count 1
report_worst_slack -max
puts "=== r2r"
report_checks -path_delay max -fields {{cap slew}} -digits 3
report_design_area
write_db {d}/unit.odb
write_verilog {d}/unit.v
write_sdf -no_timestamp {d}/unit.sdf
exit
""")
    run([OR, '-no_splash', '-exit', f'{d}/place.tcl'], f'{d}/place.log', env=env)
def gatetb(u, d):
    I, O = u['inp'], u['out']; ni, no = sum(p[1] for p in I), sum(p[1] for p in O); s = ['`timescale 1ps/1fs', 'module tb;']
    ck = u['mod'] != 'rot'
    for n, w, _ in I+O: s.append(f"{'reg' if (n, w, _) in I else 'wire'} [{w-1}:0] {n};")
    # stimulus words: phase digit followed by all ports, each padded to whole hex digits (see simulate)
    nib = lambda w: 4*((w+3)//4); tw = 4+sum(nib(x[1]) for x in I+O); sl = {}; at = tw-4
    for x in I+O: at -= nib(x[1]); sl[x[0]] = f'v[{at+x[1]-1}:{at}]'
    s.append(f"reg [{tw-1}:0] mem [0:`NVEC-1]; reg [{tw-1}:0] v; wire [{no-1}:0] ex = {{{', '.join(sl[x[0]] for x in O)}}}; reg [1:0] ph; reg clk, g; integer r, n, bad; wire [{no-1}:0] o = {{{', '.join(x[0] for x in O)}}};")
    s.append(f"unit dut({'.clk(clk), ' if ck else ''}{', '.join(f'.{x[0]}({x[0]})' for x in I+O)});")
    s.append('reg [8*300:1] fn, vf, sf; initial begin if ($value$plusargs("sdf=%s", sf)) $sdf_annotate(sf, dut); end')
    s.append(f"""initial begin r = $value$plusargs("in=%s", fn); r = $value$plusargs("vcd=%s", vf); $dumpfile(vf); $dumpvars(0, ph); $dumpvars(1, dut); // cells are below level 1
  $readmemh(fn, mem); ph = 0; clk = 0; g = 0; bad = 0; v = 0; {{{', '.join(x[0] for x in I)}}} = 0; #1000;
  for (n = 0; n < `NVEC; n = n + 1) begin
    v = mem[n]; ph = v[{tw-1}:{tw-4}]; #1 clk = g; #120 {{{', '.join(x[0] for x in I)}}} = {{{', '.join(sl[x[0]] for x in I)}}}; #1 g = {u['ucg'] if u['ucg'] else "1'b0"}; #2878 clk = 0; #2000 if (o !== ex) bad = bad + 1;
  end
  $display("cycles %0d mismatches %0d", n, bad); $finish; end
endmodule""")
    open(f'{d}/tb.v', 'w').write('\n'.join(s))
def cleansdf(d):
    """keep cell IOPATH delays only (iverilog cannot parse OpenSTA's COND/TIMINGCHECK output); wire delay is in none of them, it is small here"""
    o = ['(DELAYFILE (SDFVERSION "3.0") (DESIGN "unit") (DIVIDER .) (TIMESCALE 1ps)']; ct = inst = None; io = {}
    k = 1.0 if A7 else 1000.0
    def flush():
        if inst and io: o.append(f'(CELL (CELLTYPE "{ct}") (INSTANCE {inst}) (DELAY (ABSOLUTE ' + ' '.join(f'(IOPATH {p[0]} {p[1]} ({v[0]:.3f}) ({v[1]:.3f}))' for p, v in io.items()) + ')))')
    for l in open(f'{d}/unit.sdf'):
        if m := re.search(r'\(CELLTYPE "(\w+)"', l): flush(); ct = m[1]; inst = None; io = {}
        elif m := re.search(r'\(INSTANCE (\S+)\)', l): inst = m[1]
        elif m := re.search(r'\(IOPATH (\w+) (\w+) \((.*?)\) \((.*?)\)\)', l):
            v = [max(map(float, x.split('::'))) * k if x else 0. for x in m.group(3, 4)]; q = io.setdefault(m.group(1, 2), [0., 0.]); io[m.group(1, 2)] = [max(a_, b_) for a_, b_ in zip(q, v)]
    flush(); o.append(')'); open(f'{d}/sim.sdf', 'w').write('\n'.join(o) + '\n')
def simulate(u, n, d, r):
    t = f'{W}/dump/{a.cfg}/{r}/{n}.txt'; o = f'{d}/{n}_{r}{a.tag}'; fifo = o+'.vcd'
    if os.path.exists(fifo): os.remove(fifo)
    vec = [l.replace(' ', '') for l in open(t)]; open(o+'.hex', 'w').writelines(vec)
    run(['iverilog', '-g2012', '-gspecify', f'-DNVEC={len(vec)}', '-o', f'{d}/tb.vvp', f'{d}/tb.v', f'{d}/unit.v', f'{L}/cells.v'], f'{d}/iv.log')
    os.mkfifo(fifo); q = subprocess.Popen([f'{W}/vcdcount', fifo, o+'.act']) if not BOTH else subprocess.Popen(['bash', '-c', f'cat {fifo} | tee >(SETTLED=1 {W}/vcdcount /dev/stdin {o}_set.act; touch {o}.done) | {W}/vcdcount /dev/stdin {o}.act'])
    run(['vvp', f'{d}/tb.vvp', f'+in={o}.hex', f'+vcd={fifo}'] + ([] if a.nosdf else [f'+sdf={d}/sim.sdf']), o+'.sim'); q.wait(); os.remove(fifo)
    if BOTH:
        import time
        while not os.path.exists(o+'.done'): time.sleep(.2)
        os.remove(o+'.done')
    if 1: os.remove(o+'.hex')
    m = re.search(r'cycles (\d+) mismatches (\d+)', open(o+'.sim').read()); ph = [0, 0, 0]
    for l in open(t): ph[int(l[0])] += 1
    return int(m[1]), int(m[2]), ph
def netlist(d):
    """instance -> (cell, {pin: net}) from the written netlist"""
    t = open(f'{d}/unit.v').read(); I = {}
    for m in re.finditer(r'^\s*(\w+)\s+(\\\S+\s|\w+)\s*\(\s*(\..*?)\);', t, re.S | re.M):
        I[m[2].strip().lstrip('\\')] = (m[1], {p: x.strip().replace('\\', '').replace(' ', '') for p, x in re.findall(r'\.(\w+)\s*\(([^()]*)\)', m[3])})
    return I
OUTP = {'Y', 'QN', 'Q', 'GCLK', 'H', 'L', 'Z', 'ZN', 'GCK', 'CON', 'SN', 'CO', 'S'}
def power(u, n, d, jobs):
    """jobs: list of (rber, phase, act file, cycles). Activity is set on every cell output and input port; the clock is virtual, so that
    recorded activity (with clock gating) is used everywhere instead of an assumed clock. This OpenSTA version takes the activity as
    transitions per second, hence the 1e9: reported watts correspond to a 1 ns cycle, i.e. 1 mW = 1 pJ per cycle."""
    I = netlist(d); ports = [(f'{p[0]}[{i}]' if p[1] > 1 else p[0]) for p in u['inp'] for i in range(p[1])] + (['clk'] if u['mod'] != 'rot' else [])
    T = [f"{loadlef()}read_liberty {L}/sta.lib\nread_db {d}/unit.odb\ncreate_clock -name v -period {PU}\nsource {PL}/setRC.tcl\n"]
    if a.wire != 1.0:
        rc = (2.65684e-2, .16579) if A7 else (3.57e-3, .104)  # kohm/um, fF/um (nangate45: metal3 approximation)
        T.append(f'set_wire_rc -signal -resistance {rc[0]} -capacitance {rc[1]*a.wire}\n')
    T.append(f'read_spef {d}/unit.spef\n' if os.path.exists(f'{d}/unit.spef') else 'estimate_parasitics -placement\n')  # E11: extracted parasitics of the routed unit
    T.append(f"file delete {d}/{n}{a.tag}_ports.txt\nforeach p {{{' '.join('{'+p+'}' for p in ports)}}} {{ catch {{report_net $p >> {d}/{n}{a.tag}_ports.txt}} }}\n")
    pins = [(i, p) for i, (c, m) in I.items() for p in m if p in OUTP]
    for k, (r, ph, f, cyc) in enumerate(jobs):
        act = {}
        for l in open(f):
            if l[0] != '#': q = l.rsplit(' ', 4); act[q[0]] = (int(q[1+2*(ph-1)]), float(q[2+2*(ph-1)]))
        with open(f'{d}/{n}_{k}{a.tag}.tcl', 'w') as g:
            miss = 0
            for i, p in pins:
                x = act.get(I[i][1][p]);
                if x is None: miss += 1; x = (0, .5)
                g.write(f'set_power_activity -pins {{{i}/{p}}} -activity {x[0]/cyc*1e9:.6g} -duty {x[1]:.4f}\n')
            for p in ports:
                x = act.get(p, (0, .5)); g.write(f'set_power_activity -input_ports {{{p}}} -activity {x[0]/cyc*1e9:.6g} -duty {x[1]:.4f}\n')
            if miss: print('  warning: no activity for', miss, 'pins')
        T.append(f'source {d}/{n}_{k}{a.tag}.tcl\nputs "=== job {k}"\nreport_power -digits 6\n' + f'report_power -instances [get_cells *] -digits 6 > {d}/{n}_{k}{a.tag}.inst\n')
    T.append('exit\n'); open(f'{d}/{n}_pwr{a.tag}.tcl', 'w').write(''.join(T)); run([OR, '-no_splash', '-exit', f'{d}/{n}_pwr{a.tag}.tcl'], f'{d}/{n}_pwr{a.tag}.log', env=env)
    return I
if __name__ == '__main__':
    U, j = units(C, W); sel = [x for x in a.units.split(',') if x] or list(U); os.makedirs(f'{W}/res', exist_ok=True)
    def one(n):
        u = U[n]; b = u.get('same', n); d = f'{W}/{a.dir}/{a.cfg}/{b}'; os.makedirs(d, exist_ok=True)
        if not os.path.exists(f'{d}/unit.sdf'): # units with the same source and parameters are implemented once and shared between configurations
            import hashlib, shutil
            src = ''.join(open(f'{H}/rtl/{x}').read() for x in ('common.sv', f"{C['kind']}_units.sv")); k = f'{W}/cache/{a.lib}_'+hashlib.md5(json.dumps([u['mod'], u['par'], u.get('abcd', 0), src]).encode()).hexdigest(); os.makedirs(W+'/cache', exist_ok=True)
            if not os.path.exists(k+'/unit.sdf'): shutil.rmtree(k, ignore_errors=True); os.makedirs(k); synth(u, k); place(u, k)
            for x in os.listdir(k): (os.path.exists(f'{d}/{x}') and os.remove(f'{d}/{x}')); os.link(f'{k}/{x}', f'{d}/{x}')
        if a.impl: print(n, a.cfg, re.findall(r'worst slack \S+', open(f'{d}/place.log').read())[-1], re.findall(r'Design area \S+', open(f'{d}/place.log').read())[-1], flush=True); return
        if a.wire != 1.0:  # activity of the nominal run is reused (delays are not recomputed)
            jobs = [x for x in json.load(open(f'{d}/{n}.jobs.json'))['jobs'] if x[0] in a.rber.split(',')]
            power(u, n, d, jobs); json.dump(dict(jobs=jobs), open(f'{d}/{n}{a.tag}.jobs.json', 'w')); print(n, 'wire x', a.wire, flush=True); return
        gatetb(u, d); cleansdf(d); jobs = []
        for r in a.rber.split(','):
            c, m, ph = simulate(u, n, d, r); print(n, a.lib, r, 'cycles', c, 'gate/RTL mismatches', m, 'SDF errors', open(f'{d}/{n}_{r}{a.tag}.sim').read().count('SDF ERROR'), flush=True)
            for p in (1, 2):
                if ph[p]: jobs.append((r, p, f'{d}/{n}_{r}{a.tag}.act', ph[p]))
        power(u, n, d, jobs); json.dump(dict(jobs=jobs), open(f'{d}/{n}{a.tag}.jobs.json', 'w'))
        if BOTH: # second result from the same simulation: settled toggles only
            js = [(r, p, f[:-4]+'_set.act', c) for r, p, f, c in jobs]; tg = a.tag; a.tag = tg+'_set'; power(u, n, d, js); json.dump(dict(jobs=js), open(f'{d}/{n}{a.tag}.jobs.json', 'w')); a.tag = tg
        for f in __import__('glob').glob(f'{d}/{n}_*.tcl')+__import__('glob').glob(f'{d}/{n}_*.inst')+[f'{d}/tb.vvp']: os.remove(f) if os.path.exists(f) else None
    for n in sel:
        try: one(n)
        except SystemExit as e: print(n, 'SKIPPED', e, flush=True)
