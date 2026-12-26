#!/usr/bin/env python3
"""topact.py WORK CFG TAG NETLIST OUT [--build|--power SPEF ODB LIB]: switching activity of every top-level net of the placed netlist and the power of all top-level cells (E15).
--build: OUT/obj/sim = the placed netlist inside the unchanged test bench, with one toggle counter per net and phase (0 = core idle/loading, 1 = decoding); the file named by
  TOPACT (default act.bin in the current folder) is written after the last cycle. Zero-delay values: no glitches at top level.
--power: OpenROAD report_power of single instances with these activities and the routed parasitics; groups: control gates, control flops, load registers, hold/skew cells, repeaters, clock."""
import sys, re, os, json, subprocess, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
W, cfg, tag, nl, out = sys.argv[1:6]; W = os.path.abspath(W); H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = os.path.abspath(out)
CH = 512
if '--build' in sys.argv:
    subprocess.run([sys.executable, f'{H}/scripts/gatetop.py', W, cfg, tag, out, nl], check=True); v = open(f'{out}/net.v').read(); i = v.index('module top'); j = v.index('endmodule', i); top = v[i:j]
    nets = []
    for m in re.finditer(r'(?m)^\s*(wire|input|output)\s+(\[(\d+):0\]\s+)?([^;]+);', top):
        for n in m[4].split(','):
            n = n.strip()
            if '=' in n: continue
            nets += [f'{n}[{b}]' for b in range(int(m[3])+1)] if m[3] else [n+' ' if n[0] == '\\' else n]
    nets = [n for n in dict.fromkeys(nets) if n != 'clk']; json.dump([n.strip().lstrip('\\') for n in nets], open(f'{out}/nets.json', 'w')); s = '\n integer actf; reg phq; reg [31:0] cy[0:1]; initial begin cy[0]=0; cy[1]=0; phq=0; end always @(posedge clk) begin phq <= busy; cy[phq] <= cy[phq]+1; end\n'; f = ''
    for k in range(0, len(nets), CH):
        c = nets[k:k+CH]; w = len(c); u = k//CH; s += f" wire [{w-1}:0] ta{u} = {{{', '.join(reversed(c))}}}; tgl #({w}) tg{u}(.clk(clk), .ph(phq), .v(ta{u}));\n"
    v = v[:j]+s+v[j:]+f'''
module tgl #(parameter W = 1)(input wire clk, input wire ph, input wire [W-1:0] v);
 reg [W-1:0] p; reg [31:0] c0[0:W-1], c1[0:W-1]; integer i; initial begin p = 0; for (i = 0; i < W; i = i+1) begin c0[i] = 0; c1[i] = 0; end end
 always @(posedge clk) begin p <= v; for (i = 0; i < W; i = i+1) if (v[i] ^ p[i]) begin if (ph) c1[i] <= c1[i]+1; else c0[i] <= c0[i]+1; end end
 final for (i = 0; i < W; i = i+1) $display("TG %m %0d %0d %0d", i, c0[i], c1[i]);
endmodule
'''; v = v.replace(' integer actf;', ' final $display("TGCY %0d %0d", cy[0], cy[1]);', 1); open(f'{out}/net.v', 'w').write(v)
    b = open(f'{out}/build.sh').read(); tb = {'ms': 'ms', 'bf': 'bf'}[re.search(r'tb_(\w+)\.cpp|K=\$1', b) and ('bf' if cfg.startswith('bp') else 'ms')]; t = open(f'{H}/tb/tb_{tb}.cpp').read(); a = re.search(r'\bVms_top t;|\bVbf_top t;', t)[0]
    k = t.rindex('return ') if t.rstrip().rfind('return ') > t.rindex('printf') else t.rstrip().rindex('}'); t = t[:k]+'t.final();'+t[k:]; open(f'{out}/tb_act.cpp', 'w').write(t)
    b = b.replace('"$H/tb/tb_$K.cpp"', f'"{out}/tb_act.cpp"'); open(f'{out}/build.sh', 'w').write(b); print('BUILD files written', len(nets), 'nets'); sys.exit()
