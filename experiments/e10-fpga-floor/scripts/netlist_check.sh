#!/bin/bash
# netlist_check.sh TABDIR OUTDIR : random co-simulation of the yosys UltraScale+ netlists of ms_cnu, e10_lane and e10_speck+e10_gap against their RTL (Verilator)
set -e; H=$(cd "$(dirname "$0")/.."; pwd); T=$(realpath $1); mkdir -p $2; O=$(realpath $2); cd $T; X=$(yosys-config --datdir 2>/dev/null || echo /usr/share/yosys)/xilinx/cells_sim.v
cat > $O/w.sv <<'V'
module w_cnu(input wire clk, input wire first2, input wire [49:0] rd, input wire [37:0] used, input wire [227:0] p, input wire [37:0] used4, output wire [49:0] wr, output wire [227:0] l, output wire clean);
  ms_cnu #(.W(38), .NUM(0), .HOLE(1), .NT(7), .RB(4), .PTREE(1), .TREE(1), .PIPE_T(1), .THR(40'h2ce629061), .REC(32'h85433210)) u(.clk(clk), .v2(1'b1), .first2(first2), .rd(rd), .used(used), .p(p), .v3(1'b1), .used4(used4), .v4(1'b1), .ds(38'd0), .wr(wr), .l(l), .clean(clean));
endmodule
module w_lane(input wire clk, input wire [5:0] ra, input wire [5:0] hi, input wire we, input wire [5:0] wa, input wire [447:0] wd, output wire [447:0] q); e10_lane u(.clk(clk), .ra(ra), .hi(hi), .we(we), .wa(wa), .wd(wd), .q(q)); endmodule
module w_rng(input wire clk, input wire [63:0] pt, input wire [863:0] rk, input wire we, input wire [8:0] wa, input wire [31:0] wd, input wire [31:0] u, output wire [63:0] ct, output wire [7:0] gap, output wire none);
  e10_speck a(.clk(clk), .pt(pt), .rk(rk), .ct(ct)); e10_gap b(.clk(clk), .u(u), .we(we), .wa(wa), .wd(wd), .gap(gap), .none(none)); endmodule
V
for u in w_cnu w_lane w_rng; do
  yosys -q -l $O/$u.log -p "read_verilog -sv -I. $H/rtl/e9b_common.sv $H/rtl/e9b_ms_units.sv $H/rtl/e10_gen.sv $H/rtl/e10_dec.sv $O/w.sv; hierarchy -top $u; synth_xilinx -family xcup -flatten -noiopad -noclkbuf; rename $u ${u}_n; write_verilog -noattr $O/$u.v" > /dev/null 2>&1
done
python3 - $O <<'P'
import sys
O=sys.argv[1]; U=dict(w_cnu=dict(i=dict(first2=1,rd=50,used=38,p=228,used4=38),o=dict(wr=50,l=228,clean=1)),w_lane=dict(i=dict(ra=6,hi=6,we=1,wa=6,wd=448),o=dict(q=448)),w_rng=dict(i=dict(pt=64,rk=864,we=1,wa=9,wd=32,u=32),o=dict(ct=64,gap=8,none=1)))
f=open(O+'/tb.sv','w'); f.write('module tb(input wire clk); int n = 0; int bad = 0; int act = 0; logic [31:0] gc = 32\'h5a3c96f1; always @(posedge clk) if (n % 4000 == 0) gc <= $urandom;\n'); chk=''
for u,d in U.items():
    for k,w in d['i'].items():
      if u=='w_rng' and k in ('wd','u'): f.write(f' logic [31:0] {u}_{k}; always @(posedge clk) {u}_{k} <= gc ^ (32\'d1 << ($urandom & 31)) ^ (($urandom & 1) != 0 ? 32\'d1 << ($urandom & 31) : 32\'d0);\n'); continue  # near-equal values: every comparator bit decides
      f.write(f' logic [{w-1}:0] {u}_{k}; always @(posedge clk) {u}_{k} <= {w}\'({{{(w+31)//32}{{$urandom}}}});\n' if w<=32 else f' logic [{(w+31)//32*32-1}:0] {u}_{k}_r; always @(posedge clk) for (int i = 0; i < {(w+31)//32}; i++) {u}_{k}_r[i*32 +: 32] <= $urandom; wire [{w-1}:0] {u}_{k} = {u}_{k}_r[{w-1}:0];\n')
    for k,w in d['o'].items(): f.write(f' wire [{w-1}:0] {u}_{k}_a, {u}_{k}_b;\n'); chk+=f' if ({u}_{k}_a !== {u}_{k}_b) begin bad <= bad + 1; if (bad < 5) $display("{u}.{k} differs at %0d", n); end if (^{u}_{k}_a) act <= act + 1;\n'
    for v in 'ab': f.write(f' {u}{"_n" if v=="b" else ""} {u}_{v}(.clk(clk), '+', '.join([f'.{k}({u}_{k})' for k in d['i']]+[f'.{k}({u}_{k}_{v})' for k in d['o']])+');\n')
f.write(' always @(posedge clk) begin n <= n + 1; if (n > 3000) begin\n'+chk+' end if (n == 43000) begin $display("cycles compared 40000, mismatches %0d, activity %0d", bad, act); $finish; end end\nendmodule\n')
open(O+'/m.cpp','w').write('#include "Vtb.h"\n#include "verilated.h"\nint main(){Vtb t;while(!Verilated::gotFinish()){t.clk=0;t.eval();t.clk=1;t.eval();}}\n')
P
export VERILATOR_ROOT=${VROOT:-$VERILATOR_ROOT} PATH=${VROOT:+$VROOT/bin:}$PATH; echo 'module GSR_dummy; endmodule' > /dev/null
verilator --cc --exe --build -j 1 -O3 --x-initial 0 -Wno-fatal -Wno-lint -Wno-WIDTH -Wno-UNOPTFLAT -Wno-MULTITOP -Wno-TIMESCALEMOD -Wno-STMTDLY -Wno-ASSIGNDLY --no-timing --top-module tb -I. --Mdir $O/obj $H/rtl/e9b_common.sv $H/rtl/e9b_ms_units.sv $H/rtl/e10_gen.sv $H/rtl/e10_dec.sv $O/w.sv $O/w_cnu.v $O/w_lane.v $O/w_rng.v $X $O/tb.sv $O/m.cpp -o t -MAKEFLAGS "OPT_FAST=-O1 OPT_SLOW=-O0" > $O/build.log 2>&1 || { grep -m8 -A2 Error $O/build.log; exit 1; }
$O/obj/t
