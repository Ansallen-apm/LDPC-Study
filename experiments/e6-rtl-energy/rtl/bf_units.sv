// Two-bit column-layered bit flipping (CL2): per-32-bit state slice, syndrome layer, syndrome weight. Original work.
`default_nettype none
// W bits of one column slot for DEPTH column groups. State per bit: y (value read from the channel, written once and kept for the
// fallback decoder), m (decision differs from y) and strength; decision = y^m. MIS=0 drops m from the LUT index (true two-bit rule).
// act is the active LUT, entry e = m*10+strength*5+u, 2 bits: 0 keep/strong 1 keep/weak 2 flip/weak 3 flip/strong; u>4 counts as 4.
module bf_slice #(parameter int DEPTH = 37, W = 32, DV = 4, MIS = 1)
  (input wire clk, input wire en1, input wire [DEPTH-1:0] rsel, input wire en2, input wire [DEPTH-1:0] wsel, input wire ld, input wire [W-1:0] ld_d,
   input wire [DV*W-1:0] s, input wire [39:0] act, output wire [W-1:0] flip, output wire [DEPTH*W-1:0] y, output wire [DEPTH*W-1:0] m); /*verilator hier_block*/
  wire [DEPTH*W-1:0] st; logic [2*W-1:0] rd; wire [W-1:0] st2, m2; logic [W-1:0] f, wk;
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
  regbank #(.W(W)) u_f(.clk(clk), .en(en2 | ld), .d(ld ? ld_d : f), .q(flip));
endmodule

// One syndrome layer (Z checks) with merge of the flip lanes that can address it.
module bf_synd #(parameter int Z = 256, N = 7)
  (input wire clk, input wire clr, input wire en, input wire [N-1:0] sel, input wire [N*Z-1:0] f, output wire [Z-1:0] q, output wire nz); /*verilator hier_block*/
  logic [Z-1:0] d;
  always_comb begin d = '0; for (int n = 0; n < N; n++) d ^= f[n*Z +: Z] & {Z{sel[n]}}; end
  regbank #(.W(Z)) u_q(.clk(clk), .en(en | clr), .d((q ^ d) & {Z{~clr}}), .q(q));
  assign nz = |q;
endmodule

// Syndrome weight -> phase. Inputs are isolated unless en.
module bf_weight #(parameter int M = 4096, CW = $clog2(M+1), NT = 3)
  (input wire clk, input wire en, input wire [M-1:0] s, input wire [NT*CW-1:0] thr, output logic [NT-1:0] le); /*verilator hier_block*/
  wire [M-1:0] x = s & {M{en}}; wire [CW-1:0] w;
`ifdef SYNTH
  localparam int L = $clog2(M);
  wire [(L+1)*(M+1)*CW-1:0] t; // t[level][node]
  for (genvar i = 0; i < M; i++) begin : g0 assign t[i*CW +: CW] = CW'(x[i]); end
  for (genvar l = 1; l <= L; l++) begin : gl
    for (genvar i = 0; i < ((M + (1 << l) - 1) >> l); i++) begin : gi
      localparam int P = (M + (1 << (l-1)) - 1) >> (l-1);
      wire [l-1:0] a = t[((l-1)*(M+1)+2*i)*CW +: l];
      if (2*i+1 < P) begin : g2 wire [l-1:0] b = t[((l-1)*(M+1)+2*i+1)*CW +: l]; wire [l:0] y = a + b; assign t[(l*(M+1)+i)*CW +: CW] = CW'(y); end
      else begin : g1 assign t[(l*(M+1)+i)*CW +: CW] = CW'(a); end
    end
  end
  assign w = t[L*(M+1)*CW +: CW];
`else
  assign w = CW'($countones(x)); // same function; the explicit adder tree is very slow to simulate
`endif
  always_ff @(posedge clk) if (en) for (int i = 0; i < NT; i++) le[i] <= w <= thr[i*CW +: CW];
endmodule
`default_nettype wire
