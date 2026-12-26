#!/usr/bin/env python3
"""gaterand.py WORK CONFIG UNIT NCYC [--neg K]: routed netlist (with SDF) against the RTL of the unit under random stimulus (one-hot selects, dense random data,
unlike the recorded traces where almost all bits are 0). --neg K: K copies with one AO22 or NAND2/AND2 gate exchanged; the number of detected copies is printed."""
import sys, os, re, subprocess, random
W, cfg, un, nc = sys.argv[1:5]; W = os.path.abspath(W); H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); K = int(sys.argv[6]) if '--neg' in sys.argv else 0
from units import *
U = units(CFG[cfg], W)[0][un]; d = f'{W}/log/rand_{un}'; os.makedirs(d, exist_ok=True); I, O = U['inp'], U['out']; src = f'{W}/rt/{cfg}/{un}'
if not os.path.exists(f'{src}/unit.v'): src = f'{W}/impl/asap7/{cfg}/{un}'
par = ', '.join(f'.{k}({v})' for k, v in U['par'].items()); s = ['`timescale 1ps/1fs', 'module tb;']; onehot = {'rsel', 'wsel', 'sel', 'we'} if un.startswith(('ms_col', 'ms_cmem', 'bf_slice')) else set(); st = []
for n, w, _ in I:
    s.append(f'reg [{w-1}:0] {n};')
    if n == 'thr': st.append(f'if (i % 50 == 0) begin {n} = {{{w//13}{{13\'d0}}}}; '+' '.join(f'{n}[{13*k} +: 13] = {[2000, 1900, 1800][k]} + ($urandom % 200);' for k in range(3))+' end')
    elif n == 'lut': st.append(f'if (i % 50 == 0) for (k = 0; k < {w}; k = k+1) {n}[k] = $urandom;')
    elif w == 1: st.append(f'{n} = ($urandom % 4) != 0;' if not n.startswith('ld') else f'{n} = ($urandom % 8) == 0;')
    elif n in onehot and un.startswith('ms_col'): f = 4; st.append(f'{n} = 0; if ($urandom % 4) {n}[$urandom % {w}] = 1;')
    elif n in onehot: st.append(f'{n} = 0; {n}[$urandom % {w}] = 1;')
    else: st.append(f'for (k = 0; k < {w}; k = k+1) {n}[k] = $urandom;')
if un.startswith('ms_col'): st.append('if (|we) begin ld_s = 0; ld_m = 0; ld_w = 0; end if (!ld_m) ld_w = 0;')  # the source buses are zero unless written: loads and writes never coincide
if un == 'bf_phase':  # new syndrome every 5 cycles, any density, thresholds within +-3 of its weight, so that a wrong count of one check is visible
    w = dict((x[0], x[1]) for x in I); st = [f'enp = 1; en1 = 1; en2 = 1; en2b = 1; if (i % 5 == 0) begin den = $urandom % 64; for (k = 0; k < {w["s"]}; k = k+1) s[k] = ($urandom % 64) < den; for (k = 0; k < {w["lut"]}; k = k+1) lut[k] = $urandom; kicked = ($urandom % 8) == 0; '+' '.join(f'thr[{13*k} +: 13] = $countones(s) + ($urandom % 7) - 3;' for k in range(3))+' end']
W_ = {n: w for n, w, _ in I}  # E14: lanes, latched write lanes, syndrome layers. One selected source at a time, because sources are ORed and dense data in all of them would hide errors
if U['mod'] in ('rdlane', 'sellane'): st = [x for x in st if not x.startswith('for (k = 0; k < %d; k = k+1) sel' % W_['sel'])]+[f'sel = 0; if ($urandom % 8) sel[$urandom % {W_["sel"]}] = 1;']
if U['mod'] == 'orlane': N_ = U['par']['N']; B_ = W_['d']//N_; st = [x for x in st if ') d[k]' not in x]+[f'd = 0; den = $urandom % {N_}; for (k = 0; k < {B_}; k = k+1) d[den*{B_}+k] = $urandom;']
if U['mod'] == 'bf_flane': st = [x for x in st if ') sel[k]' not in x]+[f'sel = (i % 4) ? {{{W_["sel"]}{{1\'b1}}}} : $urandom;']
if U['mod'] == 'bf_synd':  # of every 16 cycles: clear with at most one wrong check (tests the zero flag), two idle cycles, then sparse to dense flips
    st = [f"clr = i % 16 == 0; iso = ($urandom % 8) != 0; en = (i % 16 == 0) | ((i % 16 > 2) & (($urandom % 4) != 0)); den = 1+$urandom % 24; for (k = 0; k < {W_['sel']}; k = k+1) sel[k] = $urandom; f = 0; if (i % 16 == 0) begin if (i % 32) begin f[$urandom % {W_['f']}] = 1; sel = ~0; end end else for (k = 0; k < {W_['f']}; k = k+1) f[k] = ($urandom % 64) < den;"]
for n, w, _ in O: s.append(f'wire [{w-1}:0] {n}_a, {n}_b;')
con = lambda x: ', '.join([f'.{n}({n})' for n, w, _ in I]+[f'.{n}({n}_{x})' for n, w, _ in O])
s += [f"reg clk, g; integer i, k, bad, den; {U['mod']} #({par}) a(.clk(clk), {con('a')}); unit b(.clk(clk), {con('b')});", 'reg [8*300:1] sf; initial if ($value$plusargs("sdf=%s", sf)) $sdf_annotate(sf, b);',
 'initial begin bad = 0; clk = 0; g = 0; '+' '.join(f'{n} = 0;' for n, w, _ in I)+' #1000;', f'for (i = 0; i < {nc}; i = i+1) begin #1 clk = g; #300 '+'\n '.join(st)+f"\n #1 g = {U['ucg'] or 1}; #2698 clk = 0; #2000 if (i > {min(400, int(nc)//3)} && {{{', '.join(n+'_a' for n, w, _ in O)}}} !== {{{', '.join(n+'_b' for n, w, _ in O)}}}) bad = bad+1; end", '$display("RESULT %0d %0d", i, bad); $finish; end endmodule']
open(f'{d}/tb.v', 'w').write('\n'.join(s)); v = open(f'{src}/unit.v').read()
rtl = re.sub(r'wire (\[[^\]]*\]) x = ([^;]*), y;', r'wire \1 y; wire \1 x = \2;', open(f'{H}/rtl/{CFG[cfg]["kind"]}_units.sv').read()); open(f'{d}/rtl.sv', 'w').write(rtl)  # iverilog cannot parse the mixed declaration
def sim(nl, tag):
    open(f'{d}/{tag}.v', 'w').write(nl); r = subprocess.run(['iverilog', '-g2012', '-gspecify', '-o', f'{d}/{tag}.vvp', f'{d}/tb.v', f'{d}/{tag}.v', f'{W}/lib/asap7/cells.v', f'{H}/rtl/common.sv', f'{d}/rtl.sv'], capture_output=True, text=True); assert r.returncode == 0, r.stderr[:1500]
    o = subprocess.run(['vvp', f'{d}/{tag}.vvp']+([f'+sdf={src}/sim.sdf'] if os.path.exists(f'{src}/sim.sdf') else []), capture_output=True, text=True).stdout; return int(re.search(r'RESULT (\d+) (\d+)', o)[2])
b = sim(v, 'ref'); det = []
if K:
    random.seed(7); g = [(m.start(), m.end(), {'AO22x1_': 'OA22x2_', 'NAND2x1_': 'NOR2x1_', 'AND2x2_': 'OR2x2_', 'AOI22x1_': 'OAI22x1_'}[m[0]]) for m in re.finditer(r'\b(?:AO22x1_|NAND2x1_|AND2x2_|AOI22x1_)', v)]
    if len(g) < K:  # small units: other two-input gates and inverting pairs as well
        M_ = {'NAND2xp5_': 'NOR2xp33_', 'NAND2xp33_': 'NOR2xp33_', 'NOR2xp33_': 'NAND2xp5_', 'NOR2x1_': 'NAND2x1_', 'OR2x2_': 'AND2x2_', 'INVx1_': 'BUFx2_', 'BUFx2_': 'INVx1_', 'AND3x1_': 'OR3x1_', 'AOI22xp5_': 'OAI22xp5_', 'AO22x2_': 'OA22x2_'}; g += [(m.start(), m.end(), M_[m[0]]) for m in re.finditer(r'\b(?:'+'|'.join(M_)+')', v)]
    for k, (x, y, z) in enumerate(random.sample(g, K)): det.append(sim(v[:x]+z+v[y:], 'neg'))
print(cfg, un, 'source', os.path.relpath(src, W), 'random cycles', nc, 'mismatches', b, *(['broken copies detected', sum(x > 0 for x in det), 'of', K, det] if K else []), flush=True)
