#!/usr/bin/env python3
"""topsyn.py WORK CONFIG: top level with the real P20 connectivity: the E9b top RTL (syntax adapted for yosys 0.33, no functional change) is
elaborated with all units as black boxes; the control logic is mapped to ASAP7 cells. Output WORK/top/CONFIG/top.v (units + control cells) and top.json."""
import sys, os, re, subprocess
from units import *
W = os.path.abspath(sys.argv[1]); cfg = sys.argv[2]; C = CFG[cfg]; K = C['kind']; H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); d = f"{W}/top/{cfg}{'_obs' if '--obs' in sys.argv else ''}"; os.makedirs(d, exist_ok=True); L = f'{W}/lib/asap7'
t = open(f'{H}/rtl/{K}_top.sv').read()
R = [("function automatic int lidx(int e, int r); for (int n = 0; n < CN; n++) if (n < int'(BF_LANE_N[e*8 +: 8]) && int'(BF_LANE_L[(e*CN+n)*16 +: 16]) == r) return n; return 0; endfunction",
      "function automatic integer lidx(input integer e, input integer r); integer n; begin lidx = 0; for (n = CN-1; n >= 0; n = n-1) if (n < BF_LANE_N[e*8 +: 8] && BF_LANE_L[(e*CN+n)*16 +: 16] == r) lidx = n; end endfunction"),
     ("function automatic logic [31:0] nosel(int r); nosel = '0; for (int n = 0; n < int'(BF_LAYR_N[r*8 +: 8]); n++) nosel[n] = (DMX != 0) & ~BF_FIX[int'(BF_LAYR_L[(r*CN+n)*16 +: 16])]; endfunction",
      "function automatic [31:0] nosel(input integer r); integer n; begin nosel = 0; for (n = 0; n < CN; n = n+1) if (n < BF_LAYR_N[r*8 +: 8]) nosel = nosel | (((DMX != 0) & ~BF_FIX[BF_LAYR_L[(r*CN+n)*16 +: 16]]) << n); end endfunction"),
     ("function automatic logic [63:0] gslot(int r); gslot = 0; for (int n = 0; n < CN; n++) if (n < int'(BF_LAYR_N[r*8 +: 8])) gslot = gslot | (64'(BF_SLOT[int'(BF_LAYR_L[(r*CN+n)*16 +: 16])*8 +: 8]) << (SB*n)); endfunction",
      "function automatic [63:0] gslot(input integer r); integer n; begin gslot = 0; for (n = 0; n < CN; n = n+1) if (n < BF_LAYR_N[r*8 +: 8]) gslot = gslot | ({56'd0, BF_SLOT[BF_LAYR_L[(r*CN+n)*16 +: 16]*8 +: 8]} << (SB*n)); end endfunction"),
     ("return SW'((fi ? int'(MS_SH1[(s*WT+k)*16 +: 16]) : int'(MS_SHN[(s*WT+k)*16 +: 16])) + int'(f)); endfunction", "tot = (fi ? MS_SH1[(s*WT+k)*16 +: 16] : MS_SHN[(s*WT+k)*16 +: 16]) + f; endfunction"),
     ("input int k,", "input integer k,"),
     ("function automatic int adr(input logic [TW-1:0] t); return (int'(t[LW +: 8])*NS + int'(t[0 +: LW]))*FO + int'(t[LW+8 +: 8]); endfunction", "function automatic [31:0] adr(input [TW-1:0] t); adr = ({24'd0, t[LW +: 8]}*NS + {24'd0, t[0 +: LW]})*FO + {24'd0, t[LW+8 +: 8]}; endfunction"),
     ("function automatic logic [4*W-1:0] mkln(int q); for (int k = 0; k < W; k++) mkln[4*k +: 4] = DMX != 0 ? MS_LANE_N[(q*W+k)*8 +: 4] : 4'd1; endfunction", "function automatic [4*W-1:0] mkln(input integer q); mkln = {W{4'd1}}; endfunction"),
     ("function automatic int mkte(int q); mkte = 0; for (int k = 0; k < W; k++) mkte += DMX != 0 ? int'(MS_LANE_N[(q*W+k)*8 +: 8]) : 1; endfunction", "function automatic integer mkte(input integer q); mkte = W; endfunction"),
     ("function automatic int off(int q, int k); off = 0; for (int i = 0; i < k; i++) off += DMX != 0 ? int'(MS_LANE_N[(q*W+i)*8 +: 8]) : 1; endfunction", "function automatic integer off(input integer q, input integer k); off = k; endfunction"),
     ("function automatic int pos(int k, int c); for (int n = 0; n < CN; n++) if (n < int'(MS_LANE_N[k*8 +: 8]) && int'(MS_LANE_L[(k*CN+n)*16 +: 16]) == c) return n; return 0; endfunction",
      "function automatic integer pos(input integer k, input integer c); integer n; begin pos = 0; for (n = CN-1; n >= 0; n = n-1) if (n < MS_LANE_N[k*8 +: 8] && MS_LANE_L[(k*CN+n)*16 +: 16] == c) pos = n; end endfunction")]
# table look-ups with a run-time group or slot index: AND-OR over the few index values instead of one shifter over the whole table (same function)
def rom(name, idx, n, expr, w, cnt):  # wire name[e*w +: w] = expr(g = idx, e)
    return (f"wire [{cnt}*{w}-1:0] {name}; wire [{n}-1:0] {name}_h; for (genvar gg = 0; gg < {n}; gg++) begin : gh_{name} assign {name}_h[gg] = {idx} == gg; end\n"
            f"  for (genvar ee = 0; ee < {cnt}; ee++) for (genvar bb = 0; bb < {w}; bb++) begin : gr_{name} wire [{n}-1:0] q; for (genvar gg = 0; gg < {n}; gg++) begin : o localparam [{w}-1:0] K = {expr}; assign q[gg] = {name}_h[gg] & K[bb]; end assign {name}[ee*{w}+bb] = |q; end\n")
if K == 'bf':
    R += [("sel[e*CN+n] <= int'(BF_LAY[(ng*NE+e)*16 +: 16]) == R;", "sel[e*CN+n] <= lay_n[e*16 +: 16] == R[15:0];"), ("SW'((Z - int'(BF_SH[(ng*NE+e)*16 +: 16])) % Z)", "(~sh_n[e*16 +: SW] + 1'b1)"),
          ("q <= int'(BF_LAY[(g2_ld*NE+e)*16 +: 16]) == R;", "q <= lay_2[e*16 +: 16] == R[15:0];"), ("shf3[e*SW +: SW] <= BF_SH[(g2_ld*NE+e)*16 +: SW];", "shf3[e*SW +: SW] <= sh_2[e*16 +: SW];"),
          ("s[n] <= int'(BF_LAY[(g2_ld*NE+E)*16 +: 16]) == r;", "s[n] <= lay_2[E*16 +: 16] == r;"),
          ("  logic [NE*CN-1:0] sel;", '  '+rom('lay_n', 'nxt', 'G', 'BF_LAY[(gg*NE+ee)*16 +: 16]', 16, 'NE')+'  '+rom('sh_n', 'nxt', 'G', 'BF_SH[(gg*NE+ee)*16 +: 16]', 16, 'NE')+"  logic [NE*CN-1:0] sel;"),
          ("  // ---- active LUT", '  '+rom('lay_2', 'g2_ld', 'G', 'BF_LAY[(gg*NE+ee)*16 +: 16]', 16, 'NE')+'  '+rom('sh_2', 'g2_ld', 'G', 'BF_SH[(gg*NE+ee)*16 +: 16]', 16, 'NE')+"  // ---- active LUT")]
    if '--obs' not in sys.argv: R += [(", output wire [PC*G*Z-1:0] hd, output wire [MB*Z-1:0] syn_o", ""), ("assign syn_o = syn;", ""), ("begin : o assign hd[(g*PC+p)*Z + c*CH +: CH] = y[g*CH +: CH] ^ m[g*CH +: CH]; end", "begin : o end")]
else:
    R += [("wire [SW-1:0] t = tot(sg, k, fg, fc);", "wire [SW-1:0] t = (fg ? sh1_g[k*16 +: 16] : shn_g[k*16 +: 16]) + fc;"), ("(int'(MS_COL[(sg*WT+k)*16 +: 16]) == C)", "(col_g[k*16 +: 16] == C[15:0])"), ("MS_GAP[sc*8 +: 8]", "gap_g[7:0]"), ("MS_COLC[c*32 + sg]", "colc_g[c]"),
          ("MS_COL[(sl2*WT+k)*16 +: 16] != 16'hffff", "col_2[k*16 +: 16] != 16'hffff"), ("MS_COL[(sl4*WT+k)*16 +: 16] != 16'hffff", "col_4[k*16 +: 16] != 16'hffff"), ("(int'(MS_COL[(sl5*WT+k)*16 +: 16]) == C)", "(col_5[k*16 +: 16] == C[15:0])"), ("  if (PIPE_L != 0 && (DMX != 0 || CX != 1)) $error(\"PIPE_L needs DMX = 0, CX = 1\");\n", ""),
          ("  // stage 1 (registered issue)", '  '+'  '.join(rom(*x) for x in (('sh1_g', 'sg', 'NS', 'MS_SH1[(gg*WT+ee)*16 +: 16]', 16, 'WT'), ('shn_g', 'sg', 'NS', 'MS_SHN[(gg*WT+ee)*16 +: 16]', 16, 'WT'), ('col_g', 'sg', 'NS', 'MS_COL[(gg*WT+ee)*16 +: 16]', 16, 'WT'), ('gap_g', 'sc', 'NS', 'MS_GAP[gg*8 +: 8]', 8, '1'), ('colc_g', 'sg', 'NS', 'MS_COLC[ee*32+gg]', 1, 'NB')))+"  // stage 1 (registered issue)"),
          ("  logic [WC-1:0] rsel, wsel;", '  '+'  '.join(rom(*x) for x in (('col_2', 'sl2', 'NS', 'MS_COL[(gg*WT+ee)*16 +: 16]', 16, 'WT'), ('col_4', 'sl4', 'NS', 'MS_COL[(gg*WT+ee)*16 +: 16]', 16, 'WT'), ('col_5', 'sl5', 'NS', 'MS_COL[(gg*WT+ee)*16 +: 16]', 16, 'WT')))+"  logic [WC-1:0] rsel, wsel;")]
    if '--obs' not in sys.argv: R += [(", output wire [CX*NB*Z*QP-1:0] app", ""), (" assign app[c*Z*QP +: Z*QP] = obs;", ""), ("for (genvar x = 0; x < CX; x++) begin : a assign app[((x*NB+c)*FO+f)*ZF*QP +: ZF*QP] = obs[x*ZF*QP +: ZF*QP]; end", "")]
assert not C.get('DMX') or K == 'bf'
for x, y in R:
    if x not in t and (x.split('(')[0].split() or [''])[-1] not in ('lidx', 'nosel', 'gslot', 'tot', 'adr', 'mkln', 'mkte', 'off', 'pos') and not x.startswith(('return', 'input int')): sys.exit('pattern not found: '+x[:80])
    t = t.replace(x, y)
assert 'return' not in re.sub(r'//.*', '', t), [l for l in t.split('\n') if 'return' in l]
t = t.replace("int'(", "32'(").replace('$error', '$display') if 0 else re.sub(r"\bint'\(", "32'(", t)
t = re.sub(r'if \([^()]*\) \$error\("[^"]*"\);', '', t); t = re.sub(r'\.obs\(\w+\),? ?', '', t)
if K == 'ms': t = t.replace("assign app[((x*NB+c)*FO+f)*ZF*QP +: ZF*QP] = obs[x*ZF*QP +: ZF*QP];", "assign app[((x*NB+c)*FO+f)*ZF*QP +: ZF*QP] = cq[(c*FO+f)*ZF*QP +: ZF*QP];")  # result read-out taken from the column output
open(f'{d}/top_y.sv', 'w').write(t)
open(f'{d}/code_pkg.svh', 'w').write(re.sub(r'localparam bit ', 'localparam ', open(f'{W}/gen/{tab(C)}.svh').read())+f'`define {K.upper()}_PARAMS {params(C, W)}\n')
bb = ''
for f, ms in ((f'{H}/rtl/common.sv', ['rdlane']), (f'{H}/rtl/{K}_units.sv', ['bf_slice', 'bf_synd', 'sellane', 'bf_flane', 'bf_phase'] if K == 'bf' else ['ms_appcol', 'ms_cmem', 'ms_cnu', 'ms_colsel', 'orlane'])):
    s = open(f).read(); s = re.sub(r'`ifndef SYNTH.*?`endif', '', s, flags=re.S)
    for m in ms:
        h = re.search(rf'module {m} .*?\)\s*;', re.sub(r'//.*', '', s), re.S)[0]; h = re.sub(r'\b(output|input) (wire|logic)', r'\1', h); bb += '(* blackbox *) '+h+'\nendmodule\n'
open(f'{d}/bb.sv', 'w').write(bb)
open(f'{d}/abc.constr', 'w').write('set_driving_cell BUFx2_ASAP7_75t_R\nset_load 3.898 [all_outputs]\n')
open(f'{d}/syn.ys', 'w').write(f"""read_verilog -sv -DSYNTH -I{d} {d}/bb.sv {d}/top_y.sv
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
