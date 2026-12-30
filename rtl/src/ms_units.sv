// Units of the layered normalised min-sum decoder: posterior column, lane, C2V storage, check-node slice. E13 version: only the units of the selected
// decoder are kept (no ms_appcol); 1-bit load bus, registered clean output. Original work.
`default_nettype none
// One whole posterior column (FO folds of ZF positions) with the selection for the lanes at its output: lane n receives OR_f(fold f & sel[n][f]), so
// only ZF*QP wires per lane leave the column and they are 0 unless that lane reads it. The column is kept in the rotation of the layer that wrote it last.
// E13 loading: one bit per variable. ld_s writes the sign bank with d. ld_m writes the magnitude bank: with the strong magnitude A1 if ld_w = 0, with
// d ? A1 : A0 if ld_w = 1 (stored complemented). Hard read: ld_s and ld_m in one cycle. Soft read with two magnitudes (3 reads): one cycle ld_m + ld_w
// with the strength bit and one cycle ld_s with the sign bit, over the same wires.
module ms_colsel #(parameter int ZF = 64, QP = 6, N = 2, FO = 4, A1 = 7, A0 = 2)
  (input wire clk, input wire ld_s, input wire ld_m, input wire ld_w, input wire [FO*ZF-1:0] ld_d, input wire [N*FO-1:0] we, input wire [N*ZF*QP-1:0] wd, input wire [N*FO-1:0] sel,
`ifdef OBS
   output wire [FO*ZF*QP-1:0] obs, // test bench only
`endif
   input wire osel, output wire [FO*ZF-1:0] o, // sign bits for the read-out, still rotated; o[f*ZF+i] = position i*FO+f; zero unless osel
   output logic [N*ZF*QP-1:0] q); /*verilator hier_block*/
  localparam int B = ZF*QP, PW = QP-1; wire [FO*B-1:0] mem; localparam integer S1 = (1 << PW) - 1 - A1, S0 = (1 << PW) - 1 - A0; // integers: yosys 0.33 drops the ~ of ~PW'(A1)
`ifdef OBS
  assign obs = mem;
`endif
  for (genvar f = 0; f < FO; f++) begin : g_f
    wire [N-1:0] w; logic [B-1:0] d; wire [ZF-1:0] ds, qs; wire [ZF*PW-1:0] dm, qm; for (genvar n = 0; n < N; n++) begin : g_w assign w[n] = we[n*FO+f]; end
    always_comb begin d = '0; for (int n = 0; n < N; n++) d |= wd[n*B +: B] & {B{w[n]}}; end
    for (genvar i = 0; i < ZF; i++) begin : g_b wire l = ld_d[f*ZF+i]; wire wk = ld_w & ~l; wire [PW-1:0] k; // wk: weak
      assign ds[i] = d[i*QP+PW] | (l & ld_s); assign dm[i*PW +: PW] = d[i*QP +: PW] | k;
      for (genvar b = 0; b < PW; b++) begin : p localparam bit H1 = (S1 >> b) & 1, H0 = (S0 >> b) & 1; if (H1 & H0) begin : c1 assign k[b] = ld_m; end else if (H0) begin : c0 assign k[b] = wk; end else if (H1) begin : cs assign k[b] = ld_m & ~wk; end else begin : cz assign k[b] = 1'b0; end end
      assign mem[(f*ZF+i)*QP +: QP] = {qs[i], qm[i*PW +: PW]}; end
    assign o[f*ZF +: ZF] = qs & {ZF{osel}};
    regbank #(.W(ZF)) u_s(.clk(clk), .en(ld_s | (|w)), .d(ds), .q(qs)); regbank #(.W(ZF*PW)) u_m(.clk(clk), .en(ld_m | (|w)), .d(dm), .q(qm));
  end
  always_comb begin q = '0; for (int n = 0; n < N; n++) for (int f = 0; f < FO; f++) q[n*B +: B] |= mem[f*B +: B] & {B{sel[n*FO+f]}}; end
endmodule

// Lane for CSEL = 1: the sources are already gated, so they are only ORed, then rotated and registered.
module orlane #(parameter int Z = 64, B = 6, N = 7, SW = $clog2(Z), ORD = 2)
  (input wire clk, input wire en, input wire [N*Z*B-1:0] d, input wire [SW-1:0] sh, output wire [Z*B-1:0] q); /*verilator hier_block*/
  logic [Z*B-1:0] m; wire [Z*B-1:0] r;
  always_comb begin m = '0; for (int n = 0; n < N; n++) m |= d[n*Z*B +: Z*B]; end
  rot #(.Z(Z), .B(B), .ORD(ORD)) u_rot(.d(m), .sh(sh), .q(r)); regbank #(.W(Z*B)) u_q(.clk(clk), .en(en), .d(r), .q(q));
endmodule

// Compressed C2V storage of one check slice: MB words {signs, |min1|, |min2|, idx}, one write and one read port,
// clock-gated flops with an AND-OR read. Kept separate so that it can be exchanged for a macro.
// RR: registered output, rsel is given one cycle earlier.
module ms_cmem #(parameter int MB = 16, RW = 49, RR = 0)
  (input wire clk, input wire we, input wire [MB-1:0] wsel, input wire [RW-1:0] wd, input wire re, input wire [MB-1:0] rsel, output wire [RW-1:0] rd); /*verilator hier_block*/
  wire [MB*RW-1:0] mem; logic [RW-1:0] rm;
  for (genvar r = 0; r < MB; r++) begin : g_mem
    regbank #(.W(RW), .GRP(RW)) u_w(.clk(clk), .en(we & wsel[r]), .d(wd), .q(mem[r*RW +: RW]));
  end
  always_comb begin rm = '0; for (int r = 0; r < MB; r++) rm |= mem[r*RW +: RW] & {RW{rsel[r]}}; end
  if (RR != 0) begin : g_rr regbank #(.W(RW), .GRP(RW)) u_r(.clk(clk), .en(re), .d(rm), .q(rd)); end else begin : g_nr assign rd = rm; end
endmodule

// Saturating sign-magnitude sum of a posterior-size word and a (shorter) message; zero is always +0. en=0 passes a.
module sm_add #(parameter int PW = 5, MW = 3)(input wire [PW-1:0] a, input wire sa, input wire [MW-1:0] b, input wire sb, input wire en, output wire [PW:0] y);
  wire [MW-1:0] bb = b & {MW{en}}; wire sub = sa ^ sb;
  wire [PW:0] t = {1'b0, a} + ({(PW+1){sub}} ^ {{(PW+1-MW){1'b0}}, bb}) + (PW+1)'(sub);
  wire neg = sub & t[PW], ov = ~sub & t[PW];                      // a < b: then the result needs only MW bits
  wire [MW-1:0] nl = ~t[MW-1:0] + MW'(1);
  wire [PW-1:0] m = neg ? PW'(nl) : t[PW-1:0] | {PW{ov}};
  assign y = {(neg ? sb : sa) & (|m), m};
endmodule

// One of Z check-node slices: subtract, min1/min2 tree, normalise, add.
// SM=1: posterior words arrive/leave in sign-magnitude, else two's complement.
// Output function: NT=0: |R| = min(|Q|, MMAX)*NUM/16 rounded, stored normalised (E6). NT>0: table; index = number of thresholds
// THR[5j+:5] (j < NT) that |Q| (all QP-1 bits, not clipped) reaches, |R| = REC[4*index+:4] with RB bits. min1/min2 are kept, compared and
// stored as indices, so the C2V word stays W+2*(QM-1)+IW bits. PTREE=1: sign parity as a balanced tree instead of the E6 chain.
// TREE=1: min1/min2 from thermometer codes instead of the tournament (same outputs; min1's index differs only when min1 = min2, where
// both outputs are equal and the index does not matter). E9b: LATCH: the results pass a latch that is open in the low clock phase of v4 cycles, so
// that the wires to the columns see no glitches. DMX: one gated copy per destination column of a lane (LN: 4 bits per lane, TE: total), selected
// by ds. INV: posterior magnitudes are complemented outside this unit, so that a saturated posterior is all zero on wires and selectors. PIPE_X=1: extra register after half of the tournament (TREE=0 only).
module ms_cnu #(parameter int W = 37, QM = 4, QP = 6, NUM = 12, SM = 1, PIPE_Q = 1, PIPE_M = 1, HOLE = 0, NT = 0, RB = QM-1, PTREE = 0, TREE = 0, PIPE_X = 0, PIPE_L = 0, LATCH = 0, DMX = 0, INV = 0, TE = W,
   parameter [4*W-1:0] LN = {W{4'd1}}, parameter [39:0] THR = 0, parameter [31:0] REC = 0, parameter int IW = $clog2(W), RW = W + 2*(QM-1) + IW)
  (input wire clk,
   input wire v2, input wire first2, input wire [RW-1:0] rd, input wire [W-1:0] used, input wire [W*QP-1:0] p, // stage 2
   input wire v3,                                                                                                 // stage 3
   input wire [W-1:0] used4, input wire v4, input wire [TE-1:0] ds, output wire [RW-1:0] wr,                      // stage 4
   output wire [TE*QP-1:0] l, output wire clean); /*verilator hier_block*/ // clean: parity of the read signs even and no sign changed
  localparam int MW = QM-1, PW = QP-1, PMAX = (1 << PW) - 1, MMAX = NT > 0 ? NT : (1 << MW) - 1;
  function automatic logic [(1<<PW)*MW-1:0] mkq(input logic [39:0] th); // |Q| -> index
    mkq = '0; for (int a = 0; a < (1 << PW); a++) for (int j = 0; j < NT; j++) if (a >= th[5*j +: 5]) mkq[a*MW +: MW] = MW'(j+1);
  endfunction
  localparam logic [(1<<PW)*MW-1:0] QT = mkq(THR);
  wire [W-1:0] rs; wire [MW-1:0] ra, rb; wire [IW-1:0] ri; assign {rs, ra, rb, ri} = rd;
  wire [RB-1:0] da, db; // stored word -> |R|
  if (NT > 0) begin : g_dr assign da = REC[ra*4 +: RB]; assign db = REC[rb*4 +: RB]; end else begin : g_nr assign da = ra; assign db = rb; end
  // ---- stage 2: Q = sat(L - Rold), kept as sign + magnitude
  logic [W*QP-1:0] q2; logic [W-1:0] so2;
  for (genvar k = 0; k < W; k++) begin : g_sub
    wire [QP-1:0] x = p[k*QP +: QP] ^ {1'b0, {PW{INV != 0}}}, y; wire sx = x[QP-1];
    // two's-complement words are converted here, so that the arithmetic below is sign-magnitude for both formats
    wire [PW-1:0] ax = SM ? x[PW-1:0] : ((x[PW-1:0] ^ {PW{sx}}) + PW'(sx));
    wire un = HOLE ? used[k] : 1'b1;
    sm_add #(.PW(PW), .MW(RB)) u_s(.a(ax), .sa(sx), .b((ri == IW'(k)) ? db : da), .sb(~rs[k]), .en(~first2), .y(y));
    assign q2[k*QP +: QP] = {y[QP-1] & un, y[PW-1:0] | {PW{~un}}};
    assign so2[k] = sx & un;
  end
  wire [W*QP-1:0] q3; wire [W-1:0] so3; 
  if (PIPE_Q) begin : g_pq regbank #(.W(W*(QP+1))) u_q(.clk(clk), .en(v2), .d({so2, q2}), .q({so3, q3})); end
  else begin : g_nq assign q3 = q2; assign so3 = so2; end
  // ---- stage 3: tournament for the two smallest magnitudes; ties keep the lower index
  localparam int LV = IW, NL = 1 << LV;
  logic [MW-1:0] a1 [0:2*NL-1], a2 [0:2*NL-1]; logic [IW-1:0] ix [0:2*NL-1]; logic par3, sx3; logic [W-1:0] sv;
  logic [MW-1:0] o1, o2; logic [IW-1:0] oi; // selected result
  localparam int CL = 1 << (LV/2), CB = 2*MW+IW; // PIPE_X: nodes CL..2*CL-1 of the tree are registered together with Q and the parities
  wire [CL*CB-1:0] cx, cy; wire [W*QP-1:0] qx; wire [W-1:0] sox; wire parx, sxx, v3x;
  for (genvar n = 0; n < CL; n++) begin : g_cx assign cx[n*CB +: CB] = {ix[CL+n], a2[CL+n], a1[CL+n]}; end
  if (PIPE_X) begin : g_px
    logic v; always_ff @(posedge clk) v <= v3; assign v3x = v;
    regbank #(.W(W*(QP+1)+2+CL*CB)) u_x(.clk(clk), .en(v3), .d({so3, q3, par3, sx3, cx}), .q({sox, qx, parx, sxx, cy}));
  end else begin : g_npx assign {sox, qx, parx, sxx, cy} = {so3, q3, par3, sx3, cx}; assign v3x = v3; end
  if (TREE) begin : g_th
    // le[k][t]: index of lane k is at most t (padding lanes: never). any/two: at least one / two lanes at most t
    logic [MMAX-1:0] any [0:2*NL-1], two [0:2*NL-1]; logic [MMAX-1:0] oh; logic [W-1:0] hit;
    always_comb begin
      any[0] = '0; two[0] = '0;
      for (int k = 0; k < NL; k++) begin any[NL+k] = '0; two[NL+k] = '0;
        if (k < W) for (int t = 0; t < MMAX; t++) any[NL+k][t] = q3[k*QP +: PW] < (NT > 0 ? THR[5*t +: 5] : 5'(t+1)); end
      for (int n = NL-1; n > 0; n--) begin any[n] = any[2*n] | any[2*n+1]; two[n] = two[2*n] | two[2*n+1] | (any[2*n] & any[2*n+1]); end
      oh = any[1] & ~(any[1] << 1);                               // one-hot level of min1
      o1 = MW'(MMAX); o2 = MW'(MMAX); for (int t = MMAX-1; t >= 0; t--) begin if (any[1][t]) o1 = MW'(t); if (two[1][t]) o2 = MW'(t); end
      oi = '0; for (int k = 0; k < W; k++) begin hit[k] = |(any[NL+k] & oh); if (hit[k]) oi |= IW'(k); end
    end
  end else begin : g_to assign o1 = b1[1]; assign o2 = b2[1]; assign oi = bx[1]; end
  always_comb begin
    for (int k = 0; k < NL; k++) begin
      a1[NL+k] = MW'(MMAX); a2[NL+k] = MW'(MMAX); ix[NL+k] = '0;
      if (k < W) a1[NL+k] = NT > 0 ? QT[q3[k*QP +: PW]*MW +: MW] : (PW > MW && |(q3[k*QP +: PW] >> MW)) ? MW'(MMAX) : q3[k*QP +: MW];
    end
    a1[0] = '0; a2[0] = '0; ix[0] = '0;
    for (int l = LV-1; l >= LV/2; l--) for (int n = (1 << l); n < (2 << l); n++) begin
      if (a1[2*n+1] < a1[2*n]) begin
        a1[n] = a1[2*n+1]; ix[n] = ix[2*n+1] | (IW'(1) << (LV-1-l)); a2[n] = (a1[2*n] < a2[2*n+1]) ? a1[2*n] : a2[2*n+1];
      end else begin
        a1[n] = a1[2*n]; ix[n] = ix[2*n]; a2[n] = (a1[2*n+1] < a2[2*n]) ? a1[2*n+1] : a2[2*n];
      end
    end
    par3 = ^so3; sx3 = 1'b0; if (PTREE) begin for (int k = 0; k < W; k++) sv[k] = q3[k*QP+PW]; sx3 = ^sv; end else begin sv = '0; for (int k = 0; k < W; k++) sx3 ^= q3[k*QP+PW]; end
  end
  logic [MW-1:0] b1 [0:2*CL-1], b2 [0:2*CL-1]; logic [IW-1:0] bx [0:2*CL-1];
  always_comb begin
    b1[0] = '0; b2[0] = '0; bx[0] = '0;
    for (int n = 0; n < CL; n++) {bx[CL+n], b2[CL+n], b1[CL+n]} = cy[n*CB +: CB];
    for (int l = LV/2-1; l >= 0; l--) for (int n = (1 << l); n < (2 << l); n++) begin
      if (b1[2*n+1] < b1[2*n]) begin
        b1[n] = b1[2*n+1]; bx[n] = bx[2*n+1] | (IW'(1) << (LV-1-l)); b2[n] = (b1[2*n] < b2[2*n+1]) ? b1[2*n] : b2[2*n+1];
      end else begin
        b1[n] = b1[2*n]; bx[n] = bx[2*n]; b2[n] = (b1[2*n+1] < b2[2*n]) ? b1[2*n+1] : b2[2*n];
      end
    end
  end
  wire [W*QP-1:0] q4; wire [W-1:0] so4; wire [MW-1:0] m1, m2; wire [IW-1:0] i4; wire par4, sx4;
  if (PIPE_M) begin : g_pm regbank #(.W(W*(QP+1) + 2*MW + IW + 2)) u_m(.clk(clk), .en(v3x), .d({sox, qx, o1, o2, oi, parx, sxx}), .q({so4, q4, m1, m2, i4, par4, sx4})); end
  else begin : g_nm assign {so4, q4, m1, m2, i4, par4, sx4} = {sox, qx, o1, o2, oi, parx, sxx}; end
  // ---- stage 4: normalise, L = sat(Q + Rnew)
  localparam logic [4:0] NM = 5'(NUM);
  wire [MW+4:0] t1 = m1*NM + (MW+5)'(8), t2 = m2*NM + (MW+5)'(8);
  wire [RB-1:0] c1, c2; wire [2*MW-1:0] st; // |R| for the adders, stored pair
  if (NT > 0) begin : g_dn assign c1 = REC[m1*4 +: RB]; assign c2 = REC[m2*4 +: RB]; assign st = {m1, m2}; end
  else begin : g_nn assign c1 = t1[4 +: MW]; assign c2 = t2[4 +: MW]; assign st = {c1, c2}; end
  wire [W-1:0] sn; logic [W-1:0] ch; wire [W*QP-1:0] lo, ll;
  for (genvar k = 0; k < W; k++) begin : g_add
    wire un = HOLE ? used4[k] : 1'b1; wire [QP-1:0] y; wire sy = y[QP-1];
    assign sn[k] = sx4 ^ q4[k*QP+PW];
    sm_add #(.PW(PW), .MW(RB)) u_a(.a(q4[k*QP +: PW]), .sa(q4[k*QP+PW]), .b((i4 == IW'(k)) ? c2 : c1), .sb(sn[k]), .en(1'b1), .y(y));
    assign lo[k*QP +: QP] = SM ? y ^ {1'b0, {PW{INV != 0}}} : {sy, (y[PW-1:0] ^ {PW{sy}}) + PW'(sy)};
    assign ch[k] = un & (sy ^ so4[k]);
  end
  if (PIPE_L != 0) begin : g_pl regbank #(.W(W*QP)) u_l(.clk(clk), .en(v4), .d(lo), .q(ll)); end // E11: register before the long wires to the columns
  else if (LATCH != 0) begin : g_l latbank #(.W(W*QP)) u_l(.clk(clk), .en(v4), .d(lo), .q(ll)); end else begin : g_nl assign ll = lo; end
  function automatic integer off(input integer k); integer i; begin off = 0; for (i = 0; i < k; i = i+1) off = off + LN[4*i +: 4]; end endfunction
  if (DMX != 0) begin : g_dm
    wire [TE-1:0] dl; latbank #(.W(TE)) u_s(.clk(clk), .en(1'b1), .d(ds), .q(dl));
    for (genvar k = 0; k < W; k++) for (genvar n = 0; n < LN[4*k +: 4]; n++) begin : o localparam int O = off(k)+n; assign l[O*QP +: QP] = ll[k*QP +: QP] & {QP{dl[O]}}; end
  end else begin : g_nd assign l = ll; end
  assign wr = {sn, st, i4};
  wire cl = ~par4 & ~(|ch); if (PIPE_L != 0) begin : g_pc regbank #(.W(1)) u_c(.clk(clk), .en(v4), .d(cl), .q(clean)); end else begin : g_nc assign clean = cl; end // E13: registered
endmodule
`default_nettype wire
