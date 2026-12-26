// Row-layered normalised min-sum decoder with exact layered schedule. Original work. E9b version of the E6/E7 top:
//  FO  cycles per layer: each cycle handles the Z/FO checks z = i*FO+f of fold f; needs FO <= D (all reads of a layer precede its first write)
//  CX  interleaved frames (barrel: every frame starts one slot per CX*FO cycles); storage is replicated, the data path is shared
//  NP  layers per slot (disjoint layers, own lanes and check nodes)
//  RDR registered C2V read (address one cycle earlier), LATCH/DMX/INV/ORD see ms_units.sv and common.sv
// Pipeline: [select+shift] P [C2V read, subtract] Q [min tree] M [add] posterior. D = 1+PIPE_P+PIPE_Q+PIPE_X+PIPE_M must equal MSD.
// Early stop of a frame: NS consecutive slots whose checks were satisfied and that changed no sign.
`default_nettype none
`include "code_pkg.svh"
`ifndef MS_PARAMS
 `define MS_PARAMS QM = 4, QP = 6, NUM = 0, SM = 1, PIPE_P = 1, PIPE_Q = 1, PIPE_M = 1, NT = 6, RB = 4, PTREE = 1, TREE = 1, PIPE_X = 0, RDR = 0, LATCH = 0, DMX = 0, INV = 0, ORD = 0, CSEL = 0, PIPE_L = 0, parameter [39:0] THR = 0, parameter [31:0] REC = 0
`endif
module ms_top #(parameter int `MS_PARAMS)
  (input wire clk, input wire rst, input wire ld, input wire [7:0] ld_c, input wire [7:0] ld_g, input wire [PC*Z*QP-1:0] ld_d,
   input wire start, input wire et_en, input wire [15:0] max_slots,
   output wire busy, output logic [CX*16-1:0] slots, output logic [CX-1:0] ok, output logic [CX*16-1:0] tend, output wire [CX*NB*Z*QP-1:0] app, input wire dump);
  localparam int SW = $clog2(Z), LF = $clog2(FO), ZF = Z/FO, HW = $clog2(ZF), D = 1 + PIPE_P + PIPE_Q + PIPE_X + PIPE_M + PIPE_L, LW = $clog2(NS), WT = W*NP, WC = CX*NS*FO;
  localparam logic [Z*QP-1:0] MI = INV != 0 ? {Z{1'b0, {(QP-1){1'b1}}}} : '0;
  if (PIPE_L != 0 && (DMX != 0 || CX != 1)) $error("PIPE_L needs DMX = 0, CX = 1");
  if (D != MSD) $error("pipeline depth does not match the schedule table");
  // ---- issue control. cur/fc: frame and fold of this cycle; a slot starts at fc = 0 and then always runs to its last fold
  logic [CX-1:0] act, first_n; logic [CX*LW-1:0] slot; logic [CX*16-1:0] issued; logic [7:0] cur, fc, wait_c; logic run_s; logic [LW-1:0] slh; logic fh;
  wire [LW-1:0] sc = slot[cur*LW +: LW]; wire can = act[cur] & ~ok[cur] & (issued[cur*16 +: 16] < max_slots) & (CX > 1 || wait_c == 0);
  wire go0 = (fc == 0) & can, go = (fc == 0) ? can : run_s; wire [LW-1:0] sg = (fc == 0) ? sc : slh; wire fg = (fc == 0) ? first_n[cur] : fh;
  // stage 1 (registered issue) and the delay line: index = pipeline registers passed
  localparam int TW = LW + 8 + 8 + 2; // slot, frame, fold, last fold, first iteration
  logic [4:0] vv; logic [5*TW-1:0] tg; wire pend = |vv[D-1:0]; assign busy = |act; logic [15:0] now;
  always_ff @(posedge clk) if (rst) begin act <= '0; cur <= 0; fc <= 0; wait_c <= 0; run_s <= 0; end
    else if (start) begin act <= '1; slot <= '0; issued <= '0; first_n <= '1; cur <= 0; fc <= 0; wait_c <= 0; run_s <= 0; now <= 0; end
    else begin
      now <= now + 1; if (wait_c != 0) wait_c <= wait_c - 1;
      if (go0) begin
        wait_c <= MS_GAP[sc*8 +: 8] - 8'd1; issued[cur*16 +: 16] <= issued[cur*16 +: 16] + 1; slh <= sc; fh <= first_n[cur];
        slot[cur*LW +: LW] <= (int'(sc) == NS-1) ? '0 : sc + 1; if (int'(sc) == NS-1) first_n[cur] <= 0; end
      if (fc == 0) run_s <= can;
      if (CX > 1 || go || fc != 0) begin fc <= (int'(fc) == FO-1) ? 8'd0 : fc + 1; if (int'(fc) == FO-1) cur <= (int'(cur) == CX-1) ? 8'd0 : cur + 1; end
      for (int c = 0; c < CX; c++) if (act[c] & ~infl[c] & (ok[c] | (issued[c*16 +: 16] >= max_slots)) & ~(go0 & (int'(cur) == c)) & ~(go & (int'(cur) == c))) begin act[c] <= 0; tend[c*16 +: 16] <= now; end
    end
  logic [CX-1:0] infl; always_comb begin infl = '0; for (int i = 0; i < D; i++) for (int c = 0; c < CX; c++) if (vv[i] & (int'(tg[i*TW+LW +: 8]) == c)) infl[c] = 1; end
  always_ff @(posedge clk) begin vv <= {vv[3:0], go} & {5{~rst & ~start}}; if (go) tg[0 +: TW] <= {fg, int'(fc) == FO-1, fc, cur, sg}; for (int i = 1; i < 5; i++) if (vv[i-1]) tg[i*TW +: TW] <= tg[(i-1)*TW +: TW]; end
  wire v1 = vv[0];
  // registered one-hot selects and shift amounts (held in bubbles). Read position of check i*FO+f in the old rotation: (i*FO + f + shift) mod Z
  // = (i + hi)*FO + lo: lo selects one of FO column folds, hi drives the rotator of width Z/FO
  logic [WT*CN*FO-1:0] sel; logic [WT*HW-1:0] sh; logic [CX*NB-1:0] crs;
  function automatic logic [SW-1:0] tot(input logic [LW-1:0] s, input int k, input logic fi, input logic [7:0] f); return SW'((fi ? int'(MS_SH1[(s*WT+k)*16 +: 16]) : int'(MS_SHN[(s*WT+k)*16 +: 16])) + int'(f)); endfunction
  for (genvar k = 0; k < WT; k++) begin : g_sel
    wire [SW-1:0] t = tot(sg, k, fg, fc);
    always_ff @(posedge clk) if (go) sh[k*HW +: HW] <= t[SW-1 -: HW];
    for (genvar n = 0; n < CN; n++) for (genvar f = 0; f < FO; f++) begin : s
      localparam int C = n < int'(MS_LANE_N[k*8 +: 8]) ? int'(MS_LANE_L[(k*CN+n)*16 +: 16]) : -2;
      always_ff @(posedge clk) if (go) sel[(k*CN+n)*FO+f] <= (int'(MS_COL[(sg*WT+k)*16 +: 16]) == C) & (int'(t) % FO == f);
    end
  end
  for (genvar c = 0; c < NB; c++) for (genvar x = 0; x < CX; x++) begin : g_crs always_ff @(posedge clk) if (go) crs[c*CX+x] <= (int'(cur) == x) & MS_COLC[c*32 + sg]; end
  localparam int S2 = PIPE_P, S3 = PIPE_P+PIPE_Q, S4 = D-1-PIPE_L, S5 = D-1, SR = RDR != 0 ? S2-1 : S2; // SR: stage that drives the C2V read address
  function automatic int adr(input logic [TW-1:0] t); return (int'(t[LW +: 8])*NS + int'(t[0 +: LW]))*FO + int'(t[LW+8 +: 8]); endfunction
  wire [TW-1:0] t2 = tg[S2*TW +: TW], tr = tg[SR*TW +: TW], t4 = tg[S4*TW +: TW], t5 = tg[S5*TW +: TW]; wire [LW-1:0] sl2 = t2[0 +: LW], sl4 = t4[0 +: LW], sl5 = t5[0 +: LW]; // S5: posterior write (= S4 without PIPE_L)
  logic [WC-1:0] rsel, wsel; logic [WT-1:0] used2, used4; logic [CX-1:0] wc;
  always_comb begin for (int r = 0; r < WC; r++) begin rsel[r] = adr(tr) == r; wsel[r] = adr(t4) == r; end for (int c = 0; c < CX; c++) wc[c] = int'(t4[LW +: 8]) == c; end
  always_comb for (int k = 0; k < WT; k++) begin used2[k] = MS_COL[(sl2*WT+k)*16 +: 16] != 16'hffff; used4[k] = MS_COL[(sl4*WT+k)*16 +: 16] != 16'hffff; end
  function automatic logic [4*W-1:0] mkln(int q); for (int k = 0; k < W; k++) mkln[4*k +: 4] = DMX != 0 ? MS_LANE_N[(q*W+k)*8 +: 4] : 4'd1; endfunction
  function automatic int mkte(int q); mkte = 0; for (int k = 0; k < W; k++) mkte += DMX != 0 ? int'(MS_LANE_N[(q*W+k)*8 +: 8]) : 1; endfunction
  function automatic int off(int q, int k); off = 0; for (int i = 0; i < k; i++) off += DMX != 0 ? int'(MS_LANE_N[(q*W+i)*8 +: 8]) : 1; endfunction
  function automatic int pos(int k, int c); for (int n = 0; n < CN; n++) if (n < int'(MS_LANE_N[k*8 +: 8]) && int'(MS_LANE_L[(k*CN+n)*16 +: 16]) == c) return n; return 0; endfunction
  // ---- lanes, check slices, posterior columns
  wire [FO*NB*ZF*QP-1:0] cq; // column outputs, one word per fold
  wire [WT*CN*ZF*QP-1:0] cs; // CSEL: gated column outputs, one word per connection
  wire [WT*ZF*QP-1:0] lane; wire [WT*CN*ZF*QP-1:0] wlane; wire [NP*ZF-1:0] clean; wire [WT*CN-1:0] dsel;
  for (genvar k = 0; k < WT; k++) begin : g_lane
    localparam int N = int'(MS_LANE_N[k*8 +: 8]); wire [N*FO*ZF*QP-1:0] di;
    for (genvar n = 0; n < N; n++) begin : i localparam int C = int'(MS_LANE_L[(k*CN+n)*16 +: 16]);
      for (genvar f = 0; f < FO; f++) begin : j assign di[(n*FO+f)*ZF*QP +: ZF*QP] = cq[(C*FO+f)*ZF*QP +: ZF*QP]; end
      assign dsel[k*CN+n] = vv[S5] & (int'(MS_COL[(sl5*WT+k)*16 +: 16]) == C); end
    if (CSEL != 0) begin : g_or orlane #(.Z(ZF), .B(QP), .N(N), .ORD(ORD)) u(.clk(clk), .en(v1), .d(cs[k*CN*ZF*QP +: N*ZF*QP]), .sh(sh[k*HW +: HW]), .q(lane[k*ZF*QP +: ZF*QP])); end
    else begin : g_sl rdlane #(.Z(ZF), .B(QP), .N(N*FO), .REG(PIPE_P), .ORD(ORD)) u(.clk(clk), .en(v1), .d(di), .sel(sel[k*CN*FO +: N*FO]), .sh(sh[k*HW +: HW]), .q(lane[k*ZF*QP +: ZF*QP])); end
  end
  for (genvar p = 0; p < NP; p++) begin : g_np
    localparam logic [4*W-1:0] LN = mkln(p); localparam int TE = mkte(p); wire [TE-1:0] ds;
    for (genvar k = 0; k < W; k++) begin : d localparam int O = off(p, k), N = int'(MS_LANE_N[(p*W+k)*8 +: 8]); if (DMX != 0) begin : y assign ds[O +: N] = dsel[(p*W+k)*CN +: N]; end else begin : n assign ds[O] = 1'b0; end end
    for (genvar z = 0; z < ZF; z++) begin : g_cnu
      wire [W*QP-1:0] cp; wire [TE*QP-1:0] cl;
      for (genvar k = 0; k < W; k++) begin : c
        localparam int O = off(p, k), N = int'(MS_LANE_N[(p*W+k)*8 +: 8]);
        assign cp[k*QP +: QP] = lane[((p*W+k)*ZF+z)*QP +: QP];
        for (genvar n = 0; n < N; n++) begin : o assign wlane[(((p*W+k)*CN+n)*ZF+z)*QP +: QP] = cl[(O + (DMX != 0 ? n : 0))*QP +: QP]; end
      end
      localparam int RW = W + 2*(QM-1) + $clog2(W); wire [RW-1:0] rd, wr;
      ms_cmem #(.MB(WC), .RW(RW), .RR(RDR)) u_m(.clk(clk), .we(vv[S4]), .wsel(wsel), .wd(wr), .re(vv[SR]), .rsel(rsel), .rd(rd));
      ms_cnu #(.W(W), .QM(QM), .QP(QP), .NUM(NUM), .SM(SM), .PIPE_Q(PIPE_Q), .PIPE_M(PIPE_M), .HOLE(MS_HOLE), .NT(NT), .RB(RB), .PTREE(PTREE), .TREE(TREE), .PIPE_X(PIPE_X), .PIPE_L(PIPE_L), .LATCH(LATCH), .DMX(DMX), .INV(INV), .TE(TE), .LN(LN), .THR(THR), .REC(REC)) u(.clk(clk), .v2(vv[S2]), .first2(t2[TW-1]), .rd(rd),
        .used(used2[p*W +: W]), .p(cp), .v3(vv[S3]), .used4(used4[p*W +: W]), .v4(vv[S4]), .ds(ds), .wr(wr), .l(cl), .clean(clean[p*ZF+z]));
    end
  end
  for (genvar c = 0; c < NB; c++) begin : g_col
    localparam int N = int'(MS_COLU_N[c*8 +: 8]); wire [N-1:0] we; wire [N*ZF*QP-1:0] wd;
    for (genvar n = 0; n < N; n++) begin : o localparam int K = int'(MS_COLU_L[(c*CN+n)*16 +: 16]), Q = pos(K, c);
      assign we[n] = dsel[K*CN+Q]; assign wd[n*ZF*QP +: ZF*QP] = wlane[(K*CN+Q)*ZF*QP +: ZF*QP]; end
    wire [CX-1:0] ldc; for (genvar x = 0; x < CX; x++) begin : l assign ldc[x] = ld & (int'(ld_g) == c/PC) & (int'(ld_c) == x); end
    wire [Z*QP-1:0] cl_d = ld_d[(c%PC)*Z*QP +: Z*QP] ^ MI;
    if (CSEL != 0) begin : g_cs // needs FO > 1 or FO = 1, CX = 1, DMX = 0
      wire [FO*ZF*QP-1:0] ldm, obs; wire [N*FO-1:0] wem, sem; wire [N*ZF*QP-1:0] qq;
      for (genvar f = 0; f < FO; f++) for (genvar i = 0; i < ZF; i++) begin : m assign ldm[(f*ZF+i)*QP +: QP] = cl_d[(i*FO+f)*QP +: QP]; end
      for (genvar n = 0; n < N; n++) begin : o localparam int K = int'(MS_COLU_L[(c*CN+n)*16 +: 16]), Q = pos(K, c); assign sem[n*FO +: FO] = sel[(K*CN+Q)*FO +: FO]; assign cs[(K*CN+Q)*ZF*QP +: ZF*QP] = qq[n*ZF*QP +: ZF*QP];
        for (genvar f = 0; f < FO; f++) begin : g assign wem[n*FO+f] = we[n] & (int'(t5[LW+8 +: 8]) == f); end end
      ms_colsel #(.ZF(ZF), .QP(QP), .N(N), .FO(FO)) u(.clk(clk), .ld(ldc[0]), .ld_d(ldm), .we(wem), .wd(wd), .sel(sem), .obs(obs), .q(qq)); assign app[c*Z*QP +: Z*QP] = obs;
    end else
    for (genvar f = 0; f < FO; f++) begin : g_f
      wire [ZF*QP-1:0] ldf; if (FO == 1) begin : m1 assign ldf = cl_d; end else for (genvar i = 0; i < ZF; i++) begin : m assign ldf[i*QP +: QP] = cl_d[(i*FO+f)*QP +: QP]; end
      wire [N-1:0] wef = we & {N{int'(t5[LW+8 +: 8]) == f}};
      wire [CX*ZF*QP-1:0] obs; // app: raw storage, index [frame][column][fold][position], magnitudes complemented if INV
      ms_appcol #(.Z(ZF), .QP(QP), .N(N), .C(CX), .GATED(DMX)) u(.clk(clk), .ld(ldc), .ld_d(ldf), .we(wef), .wc(wc), .wd(wd), .rsel(crs[c*CX +: CX]), .obs(obs), .q(cq[(c*FO+f)*ZF*QP +: ZF*QP]));
      for (genvar x = 0; x < CX; x++) begin : a assign app[((x*NB+c)*FO+f)*ZF*QP +: ZF*QP] = obs[x*ZF*QP +: ZF*QP]; end
    end
  end
  // ---- early stop, per frame; a slot is clean if all its folds are
  logic [CX*(LW+1)-1:0] cnt; logic cacc; wire allc = (&clean) & (cacc | (t4[LW+8 +: 8] == 0)); wire last4 = t4[LW+16];
  always_ff @(posedge clk) if (rst | start) begin cnt <= '0; ok <= '0; slots <= '0; end
    else if (vv[S4]) begin cacc <= allc;
      if (last4) for (int c = 0; c < CX; c++) if (wc[c]) begin slots[c*16 +: 16] <= slots[c*16 +: 16] + 1;
        cnt[c*(LW+1) +: LW+1] <= allc ? cnt[c*(LW+1) +: LW+1] + (LW+1)'(int'(cnt[c*(LW+1) +: LW+1]) < NS) : '0; if (et_en & allc & (int'(cnt[c*(LW+1) +: LW+1]) >= NS-1)) ok[c] <= 1; end end
`ifdef DUMP
  `include "ms_dump.svh"
`endif
endmodule
`default_nettype wire
