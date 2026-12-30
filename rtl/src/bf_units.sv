// Two-bit column-layered bit flipping (CL2): per-32-bit state slice, syndrome layer, syndrome weight. Original work.
`default_nettype none
// W bits of one column slot for DEPTH column groups. State per bit: y (value read from the channel, written once and kept for the
// fallback decoder), m (decision differs from y) and strength; decision = y^m. MIS=0 drops m from the LUT index (true two-bit rule).
// act is the active LUT, entry e = m*10+strength*5+u, 2 bits: 0 keep/strong 1 keep/weak 2 flip/weak 3 flip/strong; u>4 counts as 4.
// E13: act_d/acte: the LUT of the iteration is captured here (one copy per slice), one cycle before its first use, so that the long wires from the
// phase unit have a whole cycle. af: registered "this slice flipped" (or loading), valid together with flip.
module bf_slice #(parameter int DEPTH = 37, W = 32, DV = 4, MIS = 1)
  (input wire clk, input wire en1, input wire [DEPTH-1:0] rsel, input wire en2, input wire [DEPTH-1:0] wsel, input wire ld, input wire [W-1:0] ld_d,
   input wire [DV*W-1:0] s, input wire acte, input wire [39:0] act_d, output wire [W-1:0] flip, output wire [DEPTH*W-1:0] y, output wire [DEPTH*W-1:0] m, output wire af,
   input wire [DEPTH-1:0] osel, input wire oraw, output logic [W-1:0] o); /*verilator hier_block*/
  wire [DEPTH*W-1:0] st; logic [2*W-1:0] rd; wire [W-1:0] st2, m2; logic [W-1:0] f, wk; wire [39:0] act;
  regbank #(.W(40), .GRP(40)) u_act(.clk(clk), .en(acte), .d(act_d), .q(act));
  always_comb begin rd = '0; for (int g = 0; g < DEPTH; g++) rd |= {m[g*W +: W], st[g*W +: W]} & {(2*W){rsel[g]}}; end
  regbank #(.W(2*W)) u_st(.clk(clk), .en(en1), .d(rd), .q({m2, st2}));
  logic [2:0] u; logic [1:0] a; logic [4:0] hot; logic [3:0] row; logic [9:0] ro;
  always_comb for (int i = 0; i < W; i++) begin
    u = '0; for (int k = 0; k < DV; k++) u += 3'(s[k*W+i]);
    for (int e = 0; e < 5; e++) hot[e] = (e == 4) ? u[2] : (u == 3'(e));
    for (int r = 0; r < 4; r++) row[r] = {(MIS != 0) & m2[i], st2[i]} == 2'(r);
    ro = '0; for (int r = 0; r < 4; r++) ro |= act[r*10 +: 10] & {10{row[r]}};
    a = '0; for (int e = 0; e < 5; e++) a |= ro[e*2 +: 2] & {2{hot[e]}};
    f[i] = a[1]; wk[i] = a[0] ^ a[1];
  end
  wire chs = en2 & (|(wk ^ st2)), chm = en2 & (|f);
  for (genvar g = 0; g < DEPTH; g++) begin : g_m
    regbank #(.W(W)) u_s(.clk(clk), .en(wsel[g] & (chs | ld)), .d(wk & {W{~ld}}), .q(st[g*W +: W]));
    regbank #(.W(W)) u_m(.clk(clk), .en(wsel[g] & (chm | ld)), .d((m2 ^ f) & {W{~ld}}), .q(m[g*W +: W]));
    regbank #(.W(W)) u_y(.clk(clk), .en(wsel[g] & ld), .d(ld_d), .q(y[g*W +: W]));
  end
  // read-out (one-hot osel): decision y^m, or the channel bits y for the fallback decoder (oraw). Zero when no group is selected.
  always_comb begin o = '0; for (int g = 0; g < DEPTH; g++) o |= (y[g*W +: W] ^ (m[g*W +: W] & {W{~oraw}})) & {W{osel[g]}}; end
  regbank #(.W(W+1), .GRP(W+1)) u_f(.clk(clk), .en(en2 | ld), .d({ld | (|f), ld ? ld_d : f}), .q({af, flip}));
endmodule

// One syndrome layer (Z checks) with merge of the flip lanes that can address it. ISO: outputs are 0 unless iso (= decoding) is set, so the
// partial syndromes of the load pass stay inside. NOSEL[n]: source n is already gated by its lane.
// OM: lanes of the same column slot never address the same layer together, so they are merged with OR and only the NP slots (GS: slot number
// of each source, clog2(NP) bits each) with XOR; clr then acts on the feedback, which needs sel = 0 in the clear cycle.
module bf_synd #(parameter int Z = 256, N = 7, ISO = 0, parameter logic [31:0] NOSEL = '0, parameter int OM = 0, parameter int NP = 4, parameter logic [63:0] GS = 0)
  (input wire clk, input wire clr, input wire en, input wire iso, input wire [N-1:0] sel, input wire [N*Z-1:0] f, output wire [Z-1:0] q, output wire nz); /*verilator hier_block*/
  wire [Z-1:0] qr;
  if (OM != 0) begin : g_om
    wire [Z-1:0] d;
    localparam int SB = $clog2(NP); logic [NP*Z-1:0] m;
    always_comb begin m = '0; for (int n = 0; n < N; n++) m[GS[SB*n +: SB]*Z +: Z] |= f[n*Z +: Z] & {Z{sel[n] | NOSEL[n]}}; end
    for (genvar z = 0; z < Z; z++) begin : x wire [NP-1:0] b; for (genvar i = 0; i < NP; i++) begin : y assign b[i] = m[i*Z+z]; end assign d[z] = ^b; end
    regbank #(.W(Z)) u_q(.clk(clk), .en(en | clr), .d((qr & {Z{~clr}}) ^ d), .q(qr));
  end else begin : g_x
    logic [Z-1:0] d;
    always_comb begin d = '0; for (int n = 0; n < N; n++) d ^= f[n*Z +: Z] & {Z{sel[n] | NOSEL[n]}}; end
    regbank #(.W(Z)) u_q(.clk(clk), .en(en | clr), .d((qr ^ d) & {Z{~clr}}), .q(qr));
  end
  assign q = ISO != 0 ? qr & {Z{iso}} : qr; assign nz = |q;
endmodule

// Read lane whose shift is constant: selection and output register only, the shift is wiring outside.
module sellane #(parameter int Z = 256, N = 6)
  (input wire clk, input wire en, input wire [N*Z-1:0] d, input wire [N-1:0] sel, output wire [Z-1:0] q); /*verilator hier_block*/
  logic [Z-1:0] m; always_comb begin m = '0; for (int n = 0; n < N; n++) m |= d[n*Z +: Z] & {Z{sel[n]}}; end
  regbank #(.W(Z)) u_q(.clk(clk), .en(en), .d(m), .q(q));
endmodule

// Write lane: shifter followed by a latch that is transparent in the low clock phase of cycles with flips. The syndrome layers and the long
// wires to them see one transition per cycle instead of the shifter's glitches. DMX: one gated copy of the output per destination layer.
module bf_flane #(parameter int Z = 256, N = 1, DMX = 0, ORD = 0, SW = $clog2(Z))
  (input wire clk, input wire en, input wire [Z-1:0] d, input wire [SW-1:0] sh, input wire [N-1:0] sel, output wire [N*Z-1:0] q); /*verilator hier_block*/
  wire [Z-1:0] r, l; rot #(.Z(Z), .B(1), .ORD(ORD)) u_r(.d(d), .sh(sh), .q(r));
  latbank #(.W(Z)) u_l(.clk(clk), .en(en), .d(r), .q(l));
  if (DMX != 0) begin : g_d // sel is latched too, so that lane data and selection change together
    wire [N-1:0] sl; latbank #(.W(N)) u_s(.clk(clk), .en(1'b1), .d(sel), .q(sl));
    for (genvar n = 0; n < N; n++) begin : o assign q[n*Z +: Z] = l & {Z{sl[n]}}; end
  end else begin : g_nd assign q = l; end
endmodule

// Pipelined syndrome weight and LUT selection. E13: [ones of 32 checks each] [carry-save sum to at most 10 terms] [carry-save sum, comparison with the
// thresholds by the sign of w - thr - 1, decoded LUT index] and, without a register, [LUT mux, wires to the slices]: act_d is captured in every bf_slice at
// the end of the cycle that reads the first column group.
module bf_phase #(parameter int M = 4096, CW = $clog2(M+1), NT = 3, NLUT = 5, LS = 5)
  (input wire clk, input wire enp, input wire en1, input wire [M-1:0] s, input wire en2, input wire en2b, input wire kicked, input wire [NT*CW-1:0] thr, input wire [NLUT*40-1:0] lut, output wire [39:0] act_d); /*verilator hier_block*/
  localparam int K = 1 << LS, N1 = M / K, NB = 10; wire [M-1:0] x; wire [N1*(LS+1)-1:0] a, aq; wire [N1-1:0] ec;
  // enp: en1 one cycle ahead; the input isolation is driven by one registered copy per 2**LS inputs instead of a slow 4096-load tree
  for (genvar i = 0; i < N1; i++) begin : ge dffone u(.CK(clk), .D(enp), .Q(ec[i])); end
  for (genvar i = 0; i < N1; i++) begin : g1 assign x[i*K +: K] = s[i*K +: K] & {K{ec[i]}}; popc #(.M(K)) u(.x(x[i*K +: K]), .n(a[i*(LS+1) +: LS+1])); end
  regbank #(.W(N1*(LS+1))) u_a(.clk(clk), .en(en1), .d(a), .q(aq));
  wire [NB*CW-1:0] b, bq; csa #(.N(N1), .W(LS+1), .CW(CW), .NO(NB)) u_c(.x(aq), .y(b)); regbank #(.W(NB*CW)) u_b(.clk(clk), .en(en2), .d(b), .q(bq));
  wire [2*CW-1:0] v; csa #(.N(NB), .W(CW), .CW(CW), .NO(2)) u_t(.x(bq), .y(v)); wire [CW-1:0] v0 = v[0 +: CW], v1 = v[CW +: CW];
  wire [NT-1:0] le; logic [NLUT-2:0] hot, hq; logic [39:0] o;
  for (genvar i = 0; i < NT; i++) begin : gt wire [CW-1:0] n = ~thr[i*CW +: CW]; wire [CW:0] p = {1'b0, v0 ^ v1 ^ n}, c = {(v0 & v1) | (v0 & n) | (v1 & n), 1'b0}; wire [CW:0] d = p + c; assign le[i] = ~d[CW]; end // w + (2^CW - 1 - thr) < 2^CW
  always_comb for (int i = 0; i < NLUT-1; i++) hot[i] = $countones(le) == i;
  regbank #(.W(NLUT-1)) u_h(.clk(clk), .en(en2b), .d(hot), .q(hq));
  always_comb begin o = lut[(NLUT-1)*40 +: 40] & {40{kicked}}; for (int i = 0; i < NLUT-1; i++) o |= lut[i*40 +: 40] & {40{hq[i] & ~kicked}}; end
  assign act_d = o;
endmodule
// carry-save (3:2) reduction of N terms of W bits to NO terms (unused outputs are 0)
module csa #(parameter int N = 64, W = 7, CW = 13, NO = 2)(input wire [N*W-1:0] x, output wire [NO*CW-1:0] y);
  if (N <= NO) begin : g1 for (genvar i = 0; i < NO; i++) begin : o if (i < N) begin : u assign y[i*CW +: CW] = CW'(x[i*W +: W]); end else begin : z assign y[i*CW +: CW] = '0; end end end
  else begin : g
    localparam int T = N/3, R = N - 3*T, N2 = 2*T + R, W2 = (W < CW) ? W+1 : CW; wire [N2*W2-1:0] t;
    for (genvar i = 0; i < T; i++) begin : f wire [W-1:0] a = x[3*i*W +: W], b = x[(3*i+1)*W +: W], c = x[(3*i+2)*W +: W];
      assign t[2*i*W2 +: W2] = W2'(a ^ b ^ c); assign t[(2*i+1)*W2 +: W2] = W2'({(a & b) | (a & c) | (b & c), 1'b0}); end
    for (genvar i = 0; i < R; i++) begin : r assign t[(2*T+i)*W2 +: W2] = W2'(x[(3*T+i)*W +: W]); end
    csa #(.N(N2), .W(W2), .CW(CW), .NO(NO)) u(.x(t), .y(y));
  end
endmodule
module popc #(parameter int M = 64, L = $clog2(M))(input wire [M-1:0] x, output wire [L:0] n);
  if (M == 1) begin : g1 assign n = x; end
  else begin : g wire [L-1:0] a, b; popc #(.M(M/2)) u0(.x(x[0 +: M/2]), .n(a)); popc #(.M(M/2)) u1(.x(x[M/2 +: M/2]), .n(b)); assign n = a + b; end
endmodule
`default_nettype wire
