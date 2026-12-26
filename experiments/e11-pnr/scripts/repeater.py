#!/usr/bin/env python3
"""repeater.py WORK: delay and energy of a wire with repeaters (OpenSTA, ASAP7 TT 0.7 V, layer RC of the platform's setRC.tcl). Chain of 12 equal segments;
the values are taken from the middle stages. Writes WORK/res/repeater.json: per layer pair, buffer and spacing: ps/um, fF/um equivalent (wire + repeater)."""
import os, re, sys, json, subprocess
W = os.path.abspath(sys.argv[1]); RC = {'M4M5': (18.5, .1714), 'M6M7': (12.2, .1752), 'M8M9': (8.67, .0984)}; os.makedirs(f'{W}/res', exist_ok=True); t = f'read_liberty {W}/lib/asap7/sta.lib\n'; K = []
N = 12; f = f'{W}/res/rep'
for i, (l, b, s) in enumerate((l, b, s) for l in RC for b in ('BUFx3', 'BUFx4f', 'BUFx6f', 'BUFx8', 'BUFx12f') for s in (40, 60, 80, 100, 130, 160)):
    R, C = RC[l]; K.append((l, b, s)); v = f'module r{i}(a, y); input a; output y; wire '+', '.join(f'w{j}' for j in range(1, N))+';\n'; sp = '*SPEF "IEEE 1481-1998"\n*DESIGN "r"\n*DATE "x"\n*VENDOR "x"\n*PROGRAM "x"\n*VERSION "1"\n*DESIGN_FLOW "x"\n*DIVIDER /\n*DELIMITER :\n*BUS_DELIMITER []\n*T_UNIT 1 PS\n*C_UNIT 1 FF\n*R_UNIT 1 OHM\n*L_UNIT 1 HENRY\n'
    for j in range(N): v += f"{b}_ASAP7_75t_R u{j}(.A({'a' if j == 0 else f'w{j}'}), .Y({'y' if j == N-1 else f'w{j+1}'}));\n"
    for j in range(1, N): # 4-section RC ladder
        q = C*s/4; sp += f'\n*D_NET w{j} {C*s:.4f}\n*CONN\n*I u{j-1}:Y O\n*I u{j}:A I\n*CAP\n1 u{j-1}:Y {q/2:.4f}\n2 w{j}:1 {q:.4f}\n3 w{j}:2 {q:.4f}\n4 w{j}:3 {q:.4f}\n5 u{j}:A {q/2:.4f}\n*RES\n1 u{j-1}:Y w{j}:1 {R*s/4:.3f}\n2 w{j}:1 w{j}:2 {R*s/4:.3f}\n3 w{j}:2 w{j}:3 {R*s/4:.3f}\n4 w{j}:3 u{j}:A {R*s/4:.3f}\n*END\n'
    open(f'{f}{i}.v', 'w').write(v+'endmodule\n'); open(f'{f}{i}.spef', 'w').write(sp)
    t += f'read_verilog {f}{i}.v\nlink_design r{i}\nread_spef {f}{i}.spef\ncreate_clock -name c -period 1000\nset_input_delay 0 -clock c a\nset_output_delay 0 -clock c y\nset_input_transition 30 a\nset_load 3 y\nputs "== {i}"\nreport_checks -path_delay max -fields {{slew cap}} -digits 3\nputs "== P{i}"\nset_power_activity -global -activity 1 -duty 0.5\nset_power_activity -input_ports a -activity 1e9 -duty .5\nreport_power -digits 6\n'
open(f'{f}.tcl', 'w').write(t+'exit\n'); env = dict(os.environ, LD_LIBRARY_PATH=f'{W}/mamba/envs/or/lib', PYTHONHOME=f'{W}/mamba/envs/or', TCL_LIBRARY=f'{W}/mamba/envs/or/lib/tcl8.6')
r = subprocess.run([f'{W}/dl/orpkg/bin/sta', '-no_splash', '-exit', f'{f}.tcl'], capture_output=True, text=True, env=env).stdout; out = []
for i, (l, b, s) in enumerate(K):
    x = r.split(f'== {i}\n')[1].split('== P')[0]; T = {int(m[2]): float(m[1]) for m in re.finditer(r'(\S+)\s+[v^] u(\d+)/Y', x)}; sl = [float(m[1]) for m in re.finditer(r'^\s*\S+\s+(\S+)\s+\S+\s+\S+\s+[v^] u8/A', x, re.M)]; p = re.search(r'^Total\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)', r.split(f'== P{i}\n')[1], re.M)
    out.append(dict(layer=l, buf=b, um=s, ps_um=round((T[9]-T[3])/6/s, 4), slew=sl[:1], W=float(p[4]) if p else None))
json.dump(out, open(f'{W}/res/repeater.json', 'w')); [print(o) for o in out]
for i in range(len(K)): os.remove(f'{f}{i}.v'); os.remove(f'{f}{i}.spef')
