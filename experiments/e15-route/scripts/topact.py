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
# --power
odb, spef, act, info = sys.argv[sys.argv.index('--power')+1:][:4]; names = json.load(open(f'{out}/nets.json')); tg = {}; cy = None
for l in open(act):
    if l.startswith('TGCY'): cy = list(map(int, l.split()[1:3]))
    elif l.startswith('TG '):
        q = l.split(); u = int(re.search(r'\btg(\d+)', q[1])[1]); tg[names[u*CH+int(q[2])]] = (int(q[3]), int(q[4]))
F = json.loads([l for l in open(act) if l.startswith('{')][-1]); nf = F['frames']; T = 1000.; lib = open(re.sub(r'\.odb$', '.tcl', odb)).read(); base = f'{out}/pw'
its = nf*(F['avg_iter'] if 'avg_iter' in F else F['avg_slots']/json.load(open(info))['mb']) if 'avg_iter' in F or os.path.exists(info) else None
head = lib[:lib.index('proc own_legal')]; assert cy and len(tg) == len(names), (cy, len(tg), len(names))
def power(ph):
    with open(base+'.tcl', 'w') as f:
        f.write('\n'.join(re.findall(r'(?m)^read_liberty .*$', head))+f'\nread_db {odb}\ncreate_clock -name c -period {T} [get_ports clk]\nset_propagated_clock [get_clocks c]\nsource {os.environ["ORFS"]}/flow/platforms/asap7/setRC.tcl\nread_spef {spef}\nset b [[[ord::get_db] getChip] getBlock]\n')
        f.write('proc a {n v} { global b; set x [$b findNet $n]; if {$x eq "NULL"} { return }; set d [$x getFirstOutput]; if {$d eq "NULL"} { return }; set p [get_pins "[[$d getInst] getName]/[[$d getMTerm] getName]"]; if {[llength $p]} { set_power_activity -pins $p -activity $v -duty 0.5 } }\nset_power_activity -input -activity 0 -duty 0.5\n')
        for n, c in tg.items(): f.write('a {%s} %.6g\n' % (n, c[ph]/max(1, cy[ph])))
        f.write('report_power -digits 6 -instances [get_cells *]\nputs PWEND\nexit\n')
    subprocess.run([f'{W}/or.sh', base+'.tcl', base+f'{ph}.log']); G = collections.defaultdict(lambda: [0., 0., 0., 0]); L = open(base+f'{ph}.log').read()
    for q in re.finditer(r'(?m)^\s*([-\d.e+]+)\s+([-\d.e+]+)\s+([-\d.e+]+)\s+([-\d.e+]+)\s+(\S+)\s*$', L):
        n = q[5]; k = 'macro output nets' if re.match(r'm\d+$', n) else 'repeaters' if re.match(r'(rb|rc\d+x)|(wire|max_cap|max_length|load_slew|fanout|rebuffer|split|place)\d', n) else 'hold cells' if n.startswith('hold') else 'clock tree' if n.startswith(('clkbuf', 'skb', 'clkload', 'delaybuf')) else 'control'
        if k == 'control': k = 'control '+('flops' if n in FF else 'clock gates' if n in ICG else 'logic')
        g = G[k]; [g.__setitem__(i, g[i]+float(q[i+1])) for i in range(3)]; g[3] += 1
    return {k: dict(internal=v[0], switching=v[1], leakage=v[2], cells=v[3]) for k, v in G.items()}
v = open(nl).read(); FF = set(re.findall(r'(?m)^\s*DFF\w+ (\S+) \(', v)) | set(re.findall(r'(?m)^\s*DLL\w+ (\S+) \(', v)); ICG = set(re.findall(r'(?m)^\s*ICG\w+ (\S+) \(', v)); R = {}
for ph, nm in ((1, 'iter'), (0, 'load')):
    p = power(ph); div = (its if ph == 1 else nf); R[nm] = {k: dict(x, nJ=(x['internal']+x['switching']+x['leakage'])*T*1e-12*cy[ph]/div*1e9) for k, x in p.items()}
R['cycles'] = cy; R['frames'] = F; json.dump(R, open(f'{out}/power.json', 'w'), indent=1)
for nm in ('iter', 'load'): print(cfg, nm, {k: (round(x['nJ'], 4), x['cells']) for k, x in R[nm].items()})
