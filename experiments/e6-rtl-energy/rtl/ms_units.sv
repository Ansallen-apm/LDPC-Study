// Layered normalised min-sum: posterior column and one check-node slice (including its C2V storage). Original work.
`default_nettype none
// Posterior storage of one block column. The column is kept in the rotation of the layer that wrote it last, so only
// one (relative) shifter per lane is needed.
module ms_appcol #(parameter int Z = 256, QP = 6, N = 2)
  (input wire clk, input wire ld, input wire [Z*QP-1:0] ld_d, input wire [N-1:0] we, input wire [N*Z*QP-1:0] wd, output wire [Z*QP-1:0] q); /*verilator hier_block*/
  logic [Z*QP-1:0] d;
  always_comb begin d = ld_d & {(Z*QP){ld}}; for (int n = 0; n < N; n++) d |= wd[n*Z*QP +: Z*QP] & {(Z*QP){we[n]}}; end
  regbank #(.W(Z*QP)) u_q(.clk(clk), .en(ld | (|we)), .d(d), .q(q));
endmodule

// Compressed C2V storage of one check slice: MB words {signs, |min1|, |min2|, idx}, one write and one read port,
// clock-gated flops with an AND-OR read. Kept separate so that it can be exchanged for a macro.
module ms_cmem #(parameter int MB = 16, RW = 49)
  (input wire clk, input wire we, input wire [MB-1:0] wsel, input wire [RW-1:0] wd, input wire [MB-1:0] rsel, output logic [RW-1:0] rd); /*verilator hier_block*/
  wire [MB*RW-1:0] mem;
  for (genvar r = 0; r < MB; r++) begin : g_mem
    regbank #(.W(RW), .GRP(RW)) u_w(.clk(clk), .en(we & wsel[r]), .d(wd), .q(mem[r*RW +: RW]));
  end
  always_comb begin rd = '0; for (int r = 0; r < MB; r++) rd |= mem[r*RW +: RW] & {RW{rsel[r]}}; end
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
// SM=1: posterior words arrive/leave in sign-magnitude, else two's complement. NUM/16 is the normalisation.
module ms_cnu #(parameter int W = 37, QM = 4, QP = 6, NUM = 12, SM = 1, PIPE_Q = 1, PIPE_M = 1, HOLE = 0, IW = $clog2(W), RW = W + 2*(QM-1) + IW)
  (input wire clk,
   input wire v2, input wire first2, input wire [RW-1:0] rd, input wire [W-1:0] used, input wire [W*QP-1:0] p, // stage 2
   input wire v3,                                                                                                 // stage 3
   input wire [W-1:0] used4, output wire [RW-1:0] wr,                                                                     // stage 4
   output wire [W*QP-1:0] l, output wire clean); /*verilator hier_block*/ // clean: parity of the read signs even and no sign changed
  localparam int MW = QM-1, PW = QP-1, PMAX = (1 << PW) - 1, MMAX = (1 << MW) - 1;
  wire [W-1:0] rs; wire [MW-1:0] ra, rb; wire [IW-1:0] ri; assign {rs, ra, rb, ri} = rd;
  // ---- stage 2: Q = sat(L - Rold), kept as sign + magnitude
  logic [W*QP-1:0] q2; logic [W-1:0] so2;
  for (genvar k = 0; k < W; k++) begin : g_sub
    wire [QP-1:0] x = p[k*QP +: QP], y; wire sx = x[QP-1];
    // two's-complement words are converted here, so that the arithmetic below is sign-magnitude for both formats
    wire [PW-1:0] ax = SM ? x[PW-1:0] : ((x[PW-1:0] ^ {PW{sx}}) + PW'(sx));
    wire un = HOLE ? used[k] : 1'b1;
    sm_add #(.PW(PW), .MW(MW)) u_s(.a(ax), .sa(sx), .b((ri == IW'(k)) ? rb : ra), .sb(~rs[k]), .en(~first2), .y(y));
    assign q2[k*QP +: QP] = {y[QP-1] & un, y[PW-1:0] | {PW{~un}}};
    assign so2[k] = sx & un;
  end
  wire [W*QP-1:0] q3; wire [W-1:0] so3; 
  if (PIPE_Q) begin : g_pq regbank #(.W(W*(QP+1))) u_q(.clk(clk), .en(v2), .d({so2, q2}), .q({so3, q3})); end
  else begin : g_nq assign q3 = q2; assign so3 = so2; end
  // ---- stage 3: tournament for the two smallest magnitudes; ties keep the lower index
  localparam int LV = IW, NL = 1 << LV;
  logic [MW-1:0] a1 [0:2*NL-1], a2 [0:2*NL-1]; logic [IW-1:0] ix [0:2*NL-1]; logic par3, sx3;
  always_comb begin
    for (int k = 0; k < NL; k++) begin
      a1[NL+k] = MW'(MMAX); a2[NL+k] = MW'(MMAX); ix[NL+k] = '0;
      if (k < W) a1[NL+k] = (PW > MW && |(q3[k*QP +: PW] >> MW)) ? MW'(MMAX) : q3[k*QP +: MW];
    end
    a1[0] = '0; a2[0] = '0; ix[0] = '0;
    for (int l = LV-1; l >= 0; l--) for (int n = (1 << l); n < (2 << l); n++) begin
      if (a1[2*n+1] < a1[2*n]) begin
        a1[n] = a1[2*n+1]; ix[n] = ix[2*n+1] | (IW'(1) << (LV-1-l)); a2[n] = (a1[2*n] < a2[2*n+1]) ? a1[2*n] : a2[2*n+1];
      end else begin
        a1[n] = a1[2*n]; ix[n] = ix[2*n]; a2[n] = (a1[2*n+1] < a2[2*n]) ? a1[2*n+1] : a2[2*n];
      end
    end
    par3 = ^so3; sx3 = 1'b0; for (int k = 0; k < W; k++) sx3 ^= q3[k*QP+PW];
  end
  wire [W*QP-1:0] q4; wire [W-1:0] so4; wire [MW-1:0] m1, m2; wire [IW-1:0] i4; wire par4, sx4;
  if (PIPE_M) begin : g_pm regbank #(.W(W*(QP+1) + 2*MW + IW + 2)) u_m(.clk(clk), .en(v3), .d({so3, q3, a1[1], a2[1], ix[1], par3, sx3}), .q({so4, q4, m1, m2, i4, par4, sx4})); end
  else begin : g_nm assign {so4, q4, m1, m2, i4, par4, sx4} = {so3, q3, a1[1], a2[1], ix[1], par3, sx3}; end
  // ---- stage 4: normalise, L = sat(Q + Rnew)
  localparam logic [4:0] NM = 5'(NUM);
  wire [MW+4:0] t1 = m1*NM + (MW+5)'(8), t2 = m2*NM + (MW+5)'(8);
  wire [MW-1:0] c1 = t1[4 +: MW], c2 = t2[4 +: MW]; wire [W-1:0] sn; logic [W-1:0] ch;
  for (genvar k = 0; k < W; k++) begin : g_add
    wire un = HOLE ? used4[k] : 1'b1; wire [QP-1:0] y; wire sy = y[QP-1];
    assign sn[k] = sx4 ^ q4[k*QP+PW];
    sm_add #(.PW(PW), .MW(MW)) u_a(.a(q4[k*QP +: PW]), .sa(q4[k*QP+PW]), .b((i4 == IW'(k)) ? c2 : c1), .sb(sn[k]), .en(1'b1), .y(y));
    assign l[k*QP +: QP] = SM ? y : {sy, (y[PW-1:0] ^ {PW{sy}}) + PW'(sy)};
    assign ch[k] = un & (sy ^ so4[k]);
  end
  assign wr = {sn, c1, c2, i4};
  assign clean = ~par4 & ~(|ch);
endmodule
`default_nettype wire
