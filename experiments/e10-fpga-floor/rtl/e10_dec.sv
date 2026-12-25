// u8 layered min-sum decoder for FPGAs with built-in comparison against the transmitted codeword. Original work of this study.
// Arithmetic: ms_cnu of E9b, unchanged. Storage and schedule are new:
//  * posteriors live in NL banks (distributed RAM); columns of one bank share no layer, so lane k only ever talks to bank k and no column
//    multiplexers are needed. Every word is {x, sign, magnitude}: the transmitted bit x travels with its posterior through all rotations, so
//    errors can be counted when a layer writes back, without a second memory or alignment network.
//  * CX frames are interleaved (barrel, FO cycles per layer and frame), so the pipeline never waits for a data dependency, for any code.
//  * early stop as in E9b: NS consecutive layers whose checks were satisfied and that changed no sign.
// Residual: every column is counted at its last layer. Success: over the NS clean layers (no sign changes there, so this is exact).
// Failure: over the last iteration (last write of every column), also exact.
`default_nettype none
`include "e10_tab.svh"
module e10_lane #(parameter int ZF = 64, BW = 7, AW = 6, PX = 0, HW = $clog2(ZF))
  (input wire clk, input wire [AW-1:0] ra, input wire [HW-1:0] hi, input wire we, input wire [AW-1:0] wa, input wire [ZF*BW-1:0] wd, output logic [ZF*BW-1:0] q); /*verilator hier_block*/
  (* ram_style = "distributed" *) logic [ZF*BW-1:0] mem [0:(1<<AW)-1]; logic [ZF*BW-1:0] r2, r2p, r3; logic [HW-1:0] h2, h2p; logic [1:0] h3;
  always_ff @(posedge clk) begin if (we) mem[wa] <= wd; r2 <= mem[ra]; h2 <= hi; end
  if (PX != 0) begin : g_px always_ff @(posedge clk) begin r2p <= r2; h2p <= h2; end end else begin : g_np assign r2p = r2; assign h2p = h2; end
  // out[i] = in[(i+hi) mod ZF]: high bits first, last radix-4 stage after a register
  localparam int NB1 = (HW-1)/2; // number of stages before the register: radix-4 (one LUT6 per bit), the first one radix-2 if HW is odd
  wire [ZF*BW-1:0] s1; logic [ZF*BW-1:0] s2; wire [(NB1+1)*ZF*BW-1:0] st; assign st[0 +: ZF*BW] = r2p; assign s1 = st[NB1*ZF*BW +: ZF*BW];
  for (genvar j = 0; j < NB1; j++) begin : g_r
    localparam int LO = 2*(NB1-j) + 0, SH = 1 << LO; wire [1:0] h; if (LO + 1 < HW) begin : f assign h = h2p[LO +: 2]; end else begin : o assign h = {1'b0, h2p[LO]}; end
    for (genvar i = 0; i < ZF; i++) begin : b
      wire [BW-1:0] i0 = st[(j*ZF + i)*BW +: BW], i1 = st[(j*ZF + (i+SH)%ZF)*BW +: BW], i2 = st[(j*ZF + (i+2*SH)%ZF)*BW +: BW], i3 = st[(j*ZF + (i+3*SH)%ZF)*BW +: BW]; logic [BW-1:0] o;
      always_comb case (h) 2'd0: o = i0; 2'd1: o = i1; 2'd2: o = i2; default: o = i3; endcase
      assign st[((j+1)*ZF + i)*BW +: BW] = o; end
  end
  always_comb begin case (h3) 2'd0: s2 = r3; 2'd1: s2 = (r3 >> BW) | (r3 << ((ZF-1)*BW)); 2'd2: s2 = (r3 >> 2*BW) | (r3 << ((ZF-2)*BW)); default: s2 = (r3 >> 3*BW) | (r3 << ((ZF-3)*BW)); endcase end
  always_ff @(posedge clk) begin r3 <= s1; h3 <= h2p[1:0]; q <= s2; end
endmodule

// Simple dual-port block RAM, output register (read latency 2).
module e10_bram #(parameter int W = 72, AW = 9)(input wire clk, input wire we, input wire [AW-1:0] wa, input wire [W-1:0] wd, input wire [AW-1:0] ra, output logic [W-1:0] q);
  (* ram_style = "block" *) logic [W-1:0] mem [0:(1<<AW)-1]; logic [W-1:0] r;
  always_ff @(posedge clk) begin if (we) mem[wa] <= wd; r <= mem[ra]; q <= r; end
endmodule

// Frame buffer of one bank: {weak, error, x} per position.
module e10_fbuf #(parameter int ZF = 64, AW = 5)(input wire clk, input wire we, input wire [AW-1:0] wa, input wire [ZF*3-1:0] wd, input wire [AW-1:0] ra, output logic [ZF*3-1:0] q);
  (* ram_style = "distributed" *) logic [ZF*3-1:0] mem [0:(1<<AW)-1]; always_ff @(posedge clk) begin if (we) mem[wa] <= wd; q <= mem[ra]; end
endmodule

module e10_dec #(parameter int FAULT = 1)(input wire clk, input wire rst, input wire start, input wire [46:0] f0, input wire [4:0] lstrong, input wire [4:0] lweak, input wire [7:0] max_it,
   input wire [15:0] inj, // self-test: [0] flip the reference bit of bank 0 position 0 in frames with index[7:0] == inj[15:8]; [1] sign of lane 3, slice 5 stuck at 1
   output wire [BB+2+LF-1:0] fb_ra, input wire [NL*ZF*3-1:0] fb_q, output logic [BB:0] rcount, output logic [BB:0] lptr, input wire avail, input wire [15:0] w_in, input wire hold,
   output logic r_v, output logic r_ok, output logic [46:0] r_fr, output logic [15:0] r_slots, output logic [15:0] r_res, output logic [15:0] r_w, output wire idle);
  localparam int QP = 6, QM = 4, LC = CX > 1 ? $clog2(CX) : 1, LS = $clog2(NS), HW = $clog2(ZF), AW = 2 + LC + (FO > 1 ? LF : 0);
  localparam int S4 = 4+PX, S7 = S4+3, S8 = S4+4, S11 = S8+3, PER = CX*FO; // pipeline positions; see PROGRESS/REPORT for the timing diagram
  if (S11 + FO > PER-1) $error("result of a slot must be known before the next slot of the same frame is issued");
  if (S8 < FO) $error("a layer must be read completely before it is written");
  localparam int TW = 2 + LC + LF + LS + 1 + 2 + BB + 1; // run, load, frame slot, fold, layer, first, load group, buffer, injected
  // ---- frame slots
  logic [CX-1:0] st_run, st_ld, first, ninj; logic [LS-1:0] sl [0:CX-1]; logic [1:0] lg [0:CX-1]; logic [BB:0] lb [0:CX-1]; logic [7:0] it [0:CX-1]; logic [46:0] fr [0:CX-1]; logic [15:0] wt [0:CX-1];
  logic [LC-1:0] nc; logic [LF-1:0] nf; logic [46:0] nxt; // nc/nf: frame slot and fold issued in this cycle
  wire f0c = (nf == 0); wire claim = f0c & ~st_run[nc] & ~st_ld[nc] & avail & ~hold; wire inj_n = FAULT != 0 && inj[0] && nxt[7:0] == inj[15:8];
  wire [TW-1:0] tn = f0c ? {st_run[nc], st_ld[nc] | claim, nc, nf, sl[nc], first[nc], claim ? 2'd0 : lg[nc], claim ? lptr[BB-1:0] : lb[nc][BB-1:0], claim ? inj_n : ninj[nc]} : {tg[0][TW-1 -: 2+LC], nf, tg[0][TW-3-LC-LF : 0]};
  logic [TW-1:0] tg [0:S11]; assign idle = ~(|st_run) & ~(|st_ld) & ~(|busy);
  logic [S11:0] busy; always_comb for (int i = 0; i <= S11; i++) busy[i] = |tg[i][TW-1 -: 2];
  wire lfn = (32'(nf) == FO-1);
  // field extraction
  function automatic logic t_run(input logic [TW-1:0] t); t_run = t[TW-1]; endfunction
  function automatic logic t_ld(input logic [TW-1:0] t); t_ld = t[TW-2]; endfunction
  function automatic logic [LC-1:0] t_c(input logic [TW-1:0] t); t_c = t[TW-3 -: LC]; endfunction
  function automatic logic [LF-1:0] t_f(input logic [TW-1:0] t); t_f = t[TW-3-LC -: LF]; endfunction
  function automatic logic [LS-1:0] t_s(input logic [TW-1:0] t); t_s = t[TW-3-LC-LF -: LS]; endfunction
  function automatic logic t_first(input logic [TW-1:0] t); t_first = t[3+BB]; endfunction
  function automatic logic [1:0] t_g(input logic [TW-1:0] t); t_g = t[2+BB -: 2]; endfunction
  function automatic logic [BB-1:0] t_b(input logic [TW-1:0] t); t_b = t[BB:1]; endfunction
  function automatic logic [AW-1:0] bad(input logic [1:0] ci, input logic [LC-1:0] c, input logic [LF-1:0] f); bad = AW'((32'(ci)*CX + 32'(c))*FO + 32'(f)); endfunction
  // ---- result of a layer (cycle S11 of its last fold)
  wire [TW-1:0] te = tg[S11]; wire [LC-1:0] ec = t_c(te); wire elast = (32'(t_f(te)) == FO-1), erun = t_run(te); logic [12:0] etot; logic eclean, aclean; logic [15:0] aerr;
  logic [LS:0] rcl [0:CX-1]; logic [15:0] racc [0:CX-1], iacc [0:CX-1];
  wire sc = eclean & (aclean | (t_f(te) == 0)); wire [15:0] se = ((t_f(te) == 0) ? 16'd0 : aerr) + 16'(etot);
  wire [15:0] ni = ((t_s(te) == 0) ? 16'd0 : iacc[ec]) + se, nr = ((rcl[ec] == 0) ? 16'd0 : racc[ec]) + se;
  wire fok = sc & (32'(rcl[ec]) == NS-1), fbad = ~fok & (32'(t_s(te)) == NS-1) & (it[ec] == max_it), fin = erun & elast & (fok | fbad);
  // slots executed when frame c finishes: (it-1)*NS + slot + 1
  always_ff @(posedge clk) if (rst | start) begin st_run <= '0; st_ld <= '0; nc <= '0; nf <= '0; lptr <= '0; nxt <= f0; r_v <= 0; first <= '0; ninj <= '0; end
    else begin
      nf <= lfn ? '0 : nf + 1'b1; if (lfn) nc <= (32'(nc) == CX-1) ? '0 : nc + 1'b1;
      if (claim) begin st_ld[nc] <= 1; lg[nc] <= 2'd0; lb[nc] <= lptr; lptr <= lptr + 1'b1; fr[nc] <= nxt; nxt <= nxt + 1; wt[nc] <= w_in; ninj[nc] <= inj_n; end
      if (lfn & (st_ld[nc] | (FO == 1 & claim))) begin // end of a load slot
        lg[nc] <= (FO == 1 & claim) ? 2'd1 : lg[nc] + 1;
        if (!(FO == 1 & claim) && lg[nc] == 2'd3) begin st_ld[nc] <= 0; st_run[nc] <= 1; sl[nc] <= '0; first[nc] <= 1; it[nc] <= 8'd1; rcl[nc] <= '0; end end
      if (erun) begin aclean <= sc; aerr <= se; end
      if (erun & elast) begin
        rcl[ec] <= sc ? rcl[ec] + 1'b1 : '0; racc[ec] <= nr; iacc[ec] <= ni;
        if (fin) st_run[ec] <= 0;
        else if (32'(t_s(te)) == NS-1) begin sl[ec] <= '0; first[ec] <= 0; it[ec] <= it[ec] + 1; end else sl[ec] <= t_s(te) + 1'b1; end
      r_v <= fin; r_ok <= fok; r_fr <= fr[ec]; r_slots <= 16'((32'(it[ec])-1)*NS + 32'(t_s(te)) + 1); r_res <= fok ? nr : ni; r_w <= wt[ec];
    end
  always_ff @(posedge clk) if (rst | start) for (int i = 0; i <= S11; i++) tg[i] <= '0; else begin tg[0] <= tn; for (int i = 1; i <= S11; i++) tg[i] <= tg[i-1]; end
  // ---- frame buffer read: data valid in cycle S7 of the load slot (address registered at S6 by the RAM's output register)
  assign fb_ra = {t_b(tg[S7-1]), t_g(tg[S7-1]), t_f(tg[S7-1])};
  always_ff @(posedge clk) if (rst | start) rcount <= '0; else if (t_ld(tg[S7]) && t_g(tg[S7]) == 2'd3 && 32'(t_f(tg[S7])) == FO-1) rcount <= rcount + 1'b1;
  // ---- lanes
  wire [NL-1:0] u4, u7; logic [NL-1:0] la8; wire [NL*ZF*7-1:0] pl; wire [NL*ZF*QP-1:0] wl; logic [NL*ZF-1:0] x5, x6, x7a, x7;
  // cnu pipeline: S4 subtract | S5 trees | S6 index of min1 | S7 add | S8 written
  localparam int DX = 3; // x bit delay from S4 to S7
  logic [NL*ZF-1:0] xs, xd [0:DX-1], sg8, x8;
  always_ff @(posedge clk) begin xd[0] <= xs; for (int i = 1; i < DX; i++) xd[i] <= xd[i-1]; end
  for (genvar k = 0; k < NL; k++) begin : g_l
    localparam logic [NS-1:0] LU = T_USED[k*NS +: NS], LL = T_LAST[k*NS +: NS]; localparam logic [NS*2-1:0] LI = T_CI[k*NS*2 +: NS*2]; localparam logic [NS*8-1:0] L1 = T_S1[k*NS*8 +: NS*8], LN = T_SN[k*NS*8 +: NS*8];
    localparam logic [3:0] LV = T_VALID[k*4 +: 4];
    // S0 -> S1: address of the old rotation: position (i*FO + f + shift) mod Z = (i + hi)*FO + lo
    wire [LS-1:0] s0 = t_s(tg[0]); wire [7:0] tot = (t_first(tg[0]) ? L1[s0*8 +: 8] : LN[s0*8 +: 8]) + 8'(t_f(tg[0])); logic [AW-1:0] ra, wa; logic [HW-1:0] hi; logic we;
    always_ff @(posedge clk) begin ra <= bad(LI[s0*2 +: 2], t_c(tg[0]), FO > 1 ? LF'(tot) : LF'(0)); hi <= tot[7 -: HW]; end
    logic u4r, u7r; always_ff @(posedge clk) begin u4r <= LU[t_s(tg[S4-1])]; u7r <= LU[t_s(tg[S7-1])]; la8[k] <= LL[t_s(tg[S7])] & t_run(tg[S7]); end assign u4[k] = u4r; assign u7[k] = u7r;
    wire ld7 = t_ld(tg[S7]);
    always_ff @(posedge clk) begin we <= (t_run(tg[S7]) & LU[t_s(tg[S7])]) | (ld7 & LV[t_g(tg[S7])]); wa <= bad(ld7 ? t_g(tg[S7]) : LI[t_s(tg[S7])*2 +: 2], t_c(tg[S7]), t_f(tg[S7])); end
    logic [ZF*7-1:0] wd;
    for (genvar z = 0; z < ZF; z++) begin : b
      wire [2:0] fq = {fb_q[k*ZF*3+2*ZF+z], fb_q[k*ZF*3+ZF+z], fb_q[k*ZF*3+z]}; /* weak, error, x */ wire [5:0] dl = wl[(k*ZF+z)*QP +: QP]; wire fr_i = (k == 0 && z == 0) ? (t_g(tg[S7]) == 0 && t_f(tg[S7]) == 0 && tg[S7][0]) : 1'b0;
      wire ssa = (FAULT != 0 && k == 3 && z == 5) ? inj[1] : 1'b0;
      always_ff @(posedge clk) wd[z*7 +: 7] <= ld7 ? {fq[0] ^ fr_i, fq[0] ^ fq[1], fq[2] ? lweak : lstrong} : {xd[DX-1][k*ZF+z], dl[5] | ssa, dl[4:0]};
      assign x8[k*ZF+z] = wd[z*7+6]; assign sg8[k*ZF+z] = wd[z*7+5]; assign xs[k*ZF+z] = pl[(k*ZF+z)*7+6];
    end
    e10_lane #(.ZF(ZF), .BW(7), .AW(AW), .PX(PX)) u(.clk(clk), .ra(ra), .hi(hi), .we(we), .wa(wa), .wd(wd), .q(pl[k*ZF*7 +: ZF*7]));
  end
  // ---- C2V memory and check nodes
  localparam int RW = NL + 2*(QM-1) + $clog2(NL), CA = LC + LS + (FO > 1 ? LF : 0);
  function automatic logic [CA-1:0] cad(input logic [TW-1:0] t); cad = FO > 1 ? CA'({t_c(t), t_s(t), t_f(t)}) : CA'({t_c(t), t_s(t)}); endfunction
  logic [CA-1:0] c_ra, c_wa; logic c_we; wire [ZF*RW-1:0] c_q, c_d; logic [ZF*RW-1:0] c_d8; wire [ZF-1:0] cln; logic [ZF-1:0] cl8;
  assign c_ra = cad(tg[S4-2]); always_ff @(posedge clk) begin c_we <= t_run(tg[S7]); c_wa <= cad(tg[S7]); c_d8 <= c_d; cl8 <= cln; end
  e10_bram #(.W(ZF*RW), .AW(CA)) u_c(.clk(clk), .we(c_we), .wa(c_wa), .wd(c_d8), .ra(c_ra), .q(c_q));
  logic [ZF*6-1:0] n9; logic [ZF/8*9-1:0] n10; logic c9, c10;
  for (genvar z = 0; z < ZF; z++) begin : g_c
    wire [NL*QP-1:0] cp, cl; for (genvar k = 0; k < NL; k++) begin : w assign cp[k*QP +: QP] = pl[(k*ZF+z)*7 +: QP]; assign wl[(k*ZF+z)*QP +: QP] = cl[k*QP +: QP]; end
    ms_cnu #(.W(NL), .QM(QM), .QP(QP), .NUM(0), .SM(1), .PIPE_Q(1), .PIPE_M(1), .HOLE(1), .NT(7), .RB(4), .PTREE(1), .TREE(1), .PIPE_T(1), .THR({5'd0, 5'd11, 5'd7, 5'd6, 5'd5, 5'd4, 5'd3, 5'd1}), .REC(32'h85433210))
      u(.clk(clk), .v2(1'b1), .first2(t_first(tg[S4])), .rd(c_q[z*RW +: RW]), .used(u4), .p(cp), .v3(1'b1), .used4(u7), .v4(1'b1), .ds('0), .wr(c_d[z*RW +: RW]), .l(cl), .clean(cln[z]));
    logic [5:0] n; always_comb begin n = '0; for (int k = 0; k < NL; k++) n += 6'(la8[k] & (sg8[k*ZF+z] ^ x8[k*ZF+z])); end
    always_ff @(posedge clk) n9[z*6 +: 6] <= n;
  end
  for (genvar g = 0; g < ZF/8; g++) begin : g_n logic [8:0] m; always_comb begin m = '0; for (int i = 0; i < 8; i++) m += 9'(n9[(g*8+i)*6 +: 6]); end always_ff @(posedge clk) n10[g*9 +: 9] <= m; end
  logic [12:0] m2; always_comb begin m2 = '0; for (int g = 0; g < ZF/8; g++) m2 += 13'(n10[g*9 +: 9]); end
  always_ff @(posedge clk) begin c9 <= &cl8; c10 <= c9; eclean <= c10; etot <= m2; end
endmodule
`default_nettype wire
