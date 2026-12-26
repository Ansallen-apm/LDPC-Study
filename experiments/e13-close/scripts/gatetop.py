#!/usr/bin/env python3
"""gatetop.py WORK CONFIG TAG OUT NETLIST.v: Verilator build of the placed top-level netlist (control cells, repeaters, clock buffers, hold buffers written by
OpenROAD) around the RTL of the units, with the unchanged test bench. Checks the glue logic, its synthesis and every repair step. Result: OUT/obj/sim."""
import sys, re, json, os, subprocess
W, cfg, tag, out, nl = sys.argv[1:6]; W = os.path.abspath(W); H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, H+'/scripts')
from units import *
C = CFG[cfg]; K = C['kind']; os.makedirs(out, exist_ok=True); I = json.load(open(f'{W}/top/{cfg}/{tag}/info.json'))['items']; m = json.load(open(f'{W}/top/{cfg}/top.json'))['modules']['top']['cells']
v = open(nl).read(); sh = []; hd = []
for i, x in enumerate(I):
    c = m[x['orig']]; t = c['type']; v, n = re.subn(rf'(?m)^(\s*){re.escape(x["master"])} m{i} \(', rf'\1S_m{i} m{i} (', v); assert n == 1, x
    P = [(p, len(b), c['port_directions'][p]) for p, b in c['connections'].items()]; loc = [q for q in P if q[0] in 'ym' and q[1] > 100]; P = [q for q in P if q not in loc]
    par = ', '.join(f".{k}({len(z)}'b{z})" for k, z in c.get('parameters', {}).items()); obs = t == 'ms_colsel'
    q = f"module S_m{i}({', '.join(f'{d} wire [{w-1}:0] {p}' for p, w, d in P)});\n"+''.join(f' wire [{w-1}:0] {p};\n' for p, w, d in loc)+(' wire [Z*6-1:0] obs;\n' if obs else '')
    sh.append(q+f" {t} #({par}) u({', '.join(f'.{p}({p})' for p, w, d in P+loc)}{', .obs(obs)' if obs else ''});\nendmodule\n"); a = re.findall(r'\[(\d+)\]', x['orig'])
    if t == 'bf_slice': hd.append(f'for (g = 0; g < G; g = g+1) begin : h{i} assign hd[(g*PC+{a[0]})*Z+{a[1]}*32 +: 32] = dut.m{i}.y[g*32 +: 32] ^ dut.m{i}.m[g*32 +: 32]; end')
    if t == 'bf_synd': hd.append(f'assign syn_o[{a[0]}*Z +: Z] = dut.m{i}.q;')
    if obs: hd.append(f'assign app[{a[0]}*Z*QP +: Z*QP] = dut.m{i}.obs;')
r = open(f'{H}/rtl/{K}_top.sv').read(); j = r.index(');\n', r.index(f'module {K}_top')); head = r[:j+3]; pn = [p for p in re.findall(r'(?:input|output) (?:wire|logic) (?:\[[^;]*?\] )?(\w+)', re.search(r'\(input wire clk.*', head, re.S)[0]) if p not in ('hd', 'syn_o', 'app', 'dump')]
open(f'{out}/{K}_top.sv', 'w').write(head+f" top dut({', '.join(f'.{p}({p})' for p in pn)});\n genvar g; generate\n "+'\n '.join(hd)+'\n endgenerate\nendmodule\n')
open(f'{out}/net.v', 'w').write(v+'\n'+''.join(sh)+'module TAPCELL_ASAP7_75t_R; endmodule\n')
e = dict(l.split('=', 1) for l in subprocess.run([sys.executable, f'{H}/scripts/units.py', cfg, W], capture_output=True, text=True).stdout.replace("'", '').replace('export ', '').split('\n') if '=' in l); open(f'{out}/env.txt', 'w').write(repr(e))
sub = open(f'{H}/scripts/build_sim.sh').read(); sub = sub.replace('"$H/rtl/${K}_top.sv"', f'"{os.path.abspath(out)}/{K}_top.sv" "{os.path.abspath(out)}/net.v" "{W}/lib/asap7/cells.v"').replace('rm -rf "$O"; ', '').replace('H=$(cd "$(dirname "$0")/.."; pwd)', f'H={H}'); open(f'{out}/build.sh', 'w').write(sub)
