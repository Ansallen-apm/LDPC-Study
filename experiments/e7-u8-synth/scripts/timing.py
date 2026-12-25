#!/usr/bin/env python3
"""timing.py LIB WORK CONFIG... : unit-level slack as in E6, then the register-to-register paths that cross unit boundaries (E6 did not check
these): the worst output arrival of a unit is applied as input delay of the unit it drives. Wires between units and control decoding are excluded.
Paths: column flop -> lane (select, shift) -> lane flop | C2V flop -> read mux -> check node stage 2 | check node stage 4 -> column write mux.
Prints one JSON line per config. Columns: worst column and lane unit present in the work directory."""
import sys, os, re, glob, json, subprocess
lib, W = sys.argv[1], os.path.abspath(sys.argv[2]); A7 = lib == 'asap7'; PER = 1000 if A7 else 2.5
env = dict(os.environ, LD_LIBRARY_PATH=f'{W}/mamba/envs/or/lib', PYTHONHOME=f'{W}/mamba/envs/or', TCL_LIBRARY=f'{W}/mamba/envs/or/lib/tcl8.6', QT_QPA_PLATFORM='offscreen')
PL = f'{W}/../git/orfs/flow/platforms/{lib}'; lef = [f'{PL}/lef/asap7_tech_1x_201209.lef', f'{PL}/lef/asap7sc7p5t_28_R_1x_220121a.lef'] if A7 else [f'{PL}/lef/NangateOpenCellLibrary.tech.lef', f'{PL}/lef/NangateOpenCellLibrary.macro.mod.lef']
def sta(d, delays, outs):
    """delays: {bus: arrival}; returns worst slack and the arrival at each output bus in outs"""
    t = '\n'.join(f'read_lef {x}' for x in lef)+f'\nread_liberty {W}/lib/{lib}/sta.lib\nread_db {d}/unit.odb\ncreate_clock -name c -period {PER} [get_ports clk]\nset_input_delay 0 -clock c [all_inputs]\nset_output_delay 0 -clock c [all_outputs]\nsource {PL}/setRC.tcl\nestimate_parasitics -placement\n'
    for b, v in delays.items(): t += f'set_input_delay {v} -clock c [get_ports {{{b}[*]}}]\n'
    t += 'puts "W"\nreport_worst_slack -max\n' + ''.join(f'puts "O {o}"\nreport_checks -path_delay max -format end -group_count 1 -to [get_ports {{{o}}}]\n' for o in outs)+'puts END\nexit\n'
    f = f'{W}/sta_{os.getpid()}.tcl'; open(f, 'w').write(t); r = subprocess.run([f'{W}/dl/orpkg/bin/openroad', '-no_splash', '-exit', f], capture_output=True, text=True, env=env).stdout; os.remove(f)
    ws = float(re.search(r'worst slack (\S+)', r)[1]); q = {}
    for o in outs: x = r.split(f'O {o}\n')[1]; q[o] = float(re.search(r'\(output\)\s+(\S+)\s+(\S+)\s+(\S+)', x)[2])
    return ws, q
for c in sys.argv[3:]:
    I = f'{W}/impl/{lib}/{c}'; cn = f'{I}/ms_cnu0'; col = sorted(d for d in glob.glob(f'{I}/ms_col*') if os.path.exists(d+'/unit.odb')); lan = sorted(d for d in glob.glob(f'{I}/ms_lane*') if os.path.exists(d+'/unit.odb')); cm = f'{I}/ms_cmem0'
    if not col or not lan: b = f'{W}/impl/{lib}/ms_d4'; col = col or sorted(glob.glob(b+'/ms_col*')); lan = lan or sorted(glob.glob(b+'/ms_lane*')); cm = cm if os.path.exists(cm+'/unit.odb') else b+'/ms_cmem0'
    r = dict(config=c, lib=lib, period=PER); u, o = sta(cn, {}, ['l[*]', 'wr[*]', 'clean']); r['cnu_unit_slack'] = u; r['cnu_l_out'] = o['l[*]']; r['cnu_clean_out'] = o['clean']
    x = [sta(d, {}, ['q[*]']) for d in col]; cq = max(v[1]['q[*]'] for v in x); r['col_unit_slack'] = min(v[0] for v in x); x = [sta(d, {}, ['q[*]']) for d in lan]; lq = max(v[1]['q[*]'] for v in x); r['lane_unit_slack'] = min(v[0] for v in x)
    cu, o2 = sta(cm, {}, ['rd[*]']); r['cmem_unit_slack'] = cu; r['cmem_rd_out'] = o2['rd[*]']; r['unit_fmax_mhz'] = round(1e6/(PER-min(u, cu, r['col_unit_slack'], r['lane_unit_slack']))/(1 if A7 else 1000), 1)
    r['x_col_lane'] = min(sta(d, {'d': cq}, [])[0] for d in lan); r['x_c2v_lane_cnu'] = sta(cn, {'rd': o2['rd[*]'], 'p': lq}, [])[0]; r['x_cnu_col'] = min(sta(d, {'wd': o['l[*]']}, [])[0] for d in col)
    r['cross_fmax_mhz'] = round(1e6/(PER-min(r['x_col_lane'], r['x_c2v_lane_cnu'], r['x_cnu_col'], u))/(1 if A7 else 1000), 1); print(json.dumps(r), flush=True)
