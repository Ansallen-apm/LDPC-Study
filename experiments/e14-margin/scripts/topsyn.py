#!/usr/bin/env python3
"""topsyn.py WORK CONFIG: top level with the real P20 connectivity: the E9b top RTL (syntax adapted for yosys 0.33, no functional change) is
elaborated with all units as black boxes; the control logic is mapped to ASAP7 cells. Output WORK/top/CONFIG/top.v (units + control cells) and top.json."""
import sys, os, re, subprocess
from units import *
W = os.path.abspath(sys.argv[1]); cfg = sys.argv[2]; C = CFG[cfg]; K = C['kind']; H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = f"{W}/top/{cfg}{'_obs' if '--obs' in sys.argv else ''}"; os.makedirs(d, exist_ok=True); L = f'{W}/lib/asap7'
t = open(f'{H}/rtl/{K}_top.sv').read()
t = re.sub(r'(?m)^\s*if \(.*\$error\(.*$', '', t)
open(f'{d}/top_y.sv', 'w').write(t)
open(f'{d}/code_pkg.svh', 'w').write(re.sub(r'localparam bit ', 'localparam ', open(f'{W}/gen/{tab(C)}.svh').read())+f'`define {K.upper()}_PARAMS {params(C, W)}\n')
bb = ''
for f, ms in ((f'{H}/rtl/common.sv', ['rdlane']), (f'{H}/rtl/{K}_units.sv', ['bf_slice', 'bf_synd', 'sellane', 'bf_flane', 'bf_phase'] if K == 'bf' else ['ms_cmem', 'ms_cnu', 'ms_colsel', 'orlane'])):
    s = open(f).read(); s = re.sub(r'`ifndef SYNTH.*?`endif', '', s, flags=re.S)
    for m in ms:
        h = re.search(rf'module {m} .*?\)\s*;', re.sub(r'//.*', '', s), re.S)[0]; h = re.sub(r'\b(output|input) (wire|logic)', r'\1', h); bb += '(* blackbox *) '+h+'\nendmodule\n'
open(f'{d}/bb.sv', 'w').write(bb); c_ = open(f'{H}/rtl/common.sv').read(); open(f'{d}/prim.sv', 'w').write(re.search(r'module rom1h .*?endmodule', c_, re.S)[0]+'\n'+'(* blackbox *) module DFFHQNx2_ASAP7_75t_R(input CLK, input D, output QN); endmodule module dffone(input CK, input D, output Q); wire n; assign n = ~D; DFFHQNx2_ASAP7_75t_R u(.CLK(CK), .D(n), .QN(Q)); endmodule\n'+'(* blackbox *) module NOR2x1_ASAP7_75t_R(input A, input B, output Y); endmodule\n(* blackbox *) module NAND4xp75_ASAP7_75t_R(input A, input B, input C, input D, output Y); endmodule\n(* blackbox *) module AND2x4_ASAP7_75t_R(input A, input B, output Y); endmodule\n(* blackbox *) module AND2x2_ASAP7_75t_R(input A, input B, output Y); endmodule\n'
 '(* blackbox *) module BUFx4f_ASAP7_75t_R(input A, output Y); endmodule\n(* blackbox *) module ICGx2_ASAP7_75t_R(input CLK, input ENA, input SE, output GCLK); endmodule\nmodule clkgate(input CK, input E, output GCK); ICGx2_ASAP7_75t_R u(.CLK(CK), .ENA(E), .SE(1\'b0), .GCLK(GCK)); endmodule\n'
+re.search(r'module regbank .*?endmodule', c_, re.S)[0]+'\n'+'module anygate #(parameter N = 5)(input [7:0] af, input v, input [N-1:0] s, input [3:0] sh, output en, output [N-1:0] so, output [3:0] sho); wire [3:0] n; wire y, yb; BUFx4f_ASAP7_75t_R b(.A(y), .Y(yb)); NAND4xp75_ASAP7_75t_R a(.A(n[0]), .B(n[1]), .C(n[2]), .D(n[3]), .Y(y)); AND2x4_ASAP7_75t_R e(.A(v), .B(y), .Y(en)); genvar i; generate for (i = 0; i < 4; i = i+1) begin : g NOR2x1_ASAP7_75t_R o(.A(af[2*i]), .B(af[2*i+1]), .Y(n[i])); end for (i = 0; i < N; i = i+1) begin : h AND2x2_ASAP7_75t_R t(.A(s[i]), .B(yb), .Y(so[i])); end for (i = 0; i < 4; i = i+1) begin : j AND2x2_ASAP7_75t_R t(.A(sh[i]), .B(yb), .Y(sho[i])); end endgenerate endmodule\n')
open(f'{d}/abc.constr', 'w').write('set_driving_cell BUFx2_ASAP7_75t_R\nset_load 3.898 [all_outputs]\n')
open(f'{d}/syn.ys', 'w').write(f"""read_verilog -sv -DSYNTH -I{d} {d}/bb.sv {d}/prim.sv {d}/top_y.sv
hierarchy -check -top {K}_top
proc
flatten
opt -full
wreduce
peepopt
opt_clean
alumacc
share
opt -full
memory -nomap
opt_clean
techmap
opt -full
dfflegalize -cell $_DFF_P_ x
techmap
opt
dfflibmap -liberty {L}/syn.lib
opt
abc -liberty {L}/syn.lib -constr {d}/abc.constr -D 450
opt_clean -purge
hilomap -singleton -hicell TIEHIx1_ASAP7_75t_R H -locell TIELOx1_ASAP7_75t_R L
rename -top top
check
stat
write_json {d}/top.json
splitnets
write_verilog -noattr -noexpr -nohex -nodec {d}/top.v
""")
r = subprocess.run(['yosys', '-q', '-l', f'{d}/yosys.log', '-s', f'{d}/syn.ys'], stdout=open(f'{d}/yosys.out', 'w'), stderr=subprocess.STDOUT); print(cfg, 'yosys exit', r.returncode); print(open(f'{d}/yosys.out').read()[-1500:] if r.returncode else re.findall(r'Number of cells:[\s\S]*', open(f'{d}/yosys.log').read())[-1][:3500])
