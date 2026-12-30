// Row-layered normalised min-sum decoder with exact layered schedule: the selected configuration of E9b/E11 (one frame, one layer per FO cycles, column
// select at the column, registered check-node output), finished for timing in E13. Original work.
// Stage (vv index of the valid bit): S1 (0) column select, rotate, lane register; C2V read into its register | S2 (1) subtract | S3 (2) min tree |
// S4 (3) add; C2V write | S5 (4) wires to the columns, posterior write. Early stop: clean flags are registered in the check nodes (S5), ANDed (S6) and
// counted (S7), i.e. the stop takes effect 2 cycles later than in E11. All control signals that leave for a macro are register outputs.
// Load: see ms_colsel; ld_s/ld_m/ld_w/ld_g/ld_d are registered once at the top, so the columns are written one cycle later than in E11.
// Early stop: NS consecutive slots whose checks were satisfied and that changed no sign.
`default_nettype none
module ms_top #(
`include "ms_tab.svh"
  parameter int QM = 4, QP = 6, NT = 6, RB = 4, ORD = 2, parameter logic [39:0] THR = 40'h16731061, parameter logic [31:0] REC = 32'h88543210)
  (input wire clk, input wire rst, input wire ld_s, input wire ld_m, input wire [7:0] ld_g, input wire ld_w, input wire [PC*Z-1:0] ld_d,
   input wire start, input wire et_en, input wire [15:0] max_slots, output wire busy, output logic [15:0] slots, output logic ok,
   input wire rd_v, input wire [7:0] rd_g, output wire [PC*Z-1:0] rd_d // hard decisions of 4 block columns, valid 3 cycles after rd_v; only while busy = 0 and with max_slots >= NS
`ifdef OBS
   , output wire [NB*Z*QP-1:0] app, input wire dump
`endif
   );
  localparam int SW = $clog2(Z), LF = $clog2(FO), ZF = Z/FO, HW = $clog2(ZF), WC = NS*FO, NG = (NB+PC-1)/PC, RW = W + 2*(QM-1) + $clog2(W), CWD = $clog2(NS+1);
  if (MSD != 5 || CX != 1 || NP != 1 || MS_HOLE != 0) $error("this top needs a D = 5, C = P = 1 schedule without holes");
  function automatic [NS-1:0] cmask(input integer k, input integer c); integer s; begin for (s = 0; s < NS; s = s+1) cmask[s] = MS_COL[(s*W+k)*16 +: 16] == c; end endfunction // slots in which lane k reads column c
  function automatic [NS*SW-1:0] shmask(input integer k, input integer fi); integer s; begin for (s = 0; s < NS; s = s+1) shmask[s*SW +: SW] = fi != 0 ? MS_SH1[(s*W+k)*16 +: 16] : MS_SHN[(s*W+k)*16 +: 16]; end endfunction
  function automatic integer pos(input integer k, input integer c); integer n; begin pos = 0; for (n = CN-1; n >= 0; n = n-1) if (n < MS_LANE_N[k*8 +: 8] && MS_LANE_L[(k*CN+n)*16 +: 16] == c) pos = n; end endfunction
  // ---- issue control: one-hot slot and fold of the slot that is issued next or running
  logic act, first_n; logic [NS-1:0] sl; logic [FO-1:0] fo; logic [15:0] issued; logic [7:0] wait_c; logic more; // more: issued < max_slots
  wire can = act & ~ok & more & (wait_c == 0), go = fo[0] ? can : 1'b1, last = fo[FO-1]; wire [7:0] gap; rom1h #(.N(NS), .W(8), .T(MS_GAP)) u_gap(.h(sl), .q(gap));
  logic [4:0] vv; logic [5:0] vx; wire infl = |vx; // vx: anything between issue and the end of the stop evaluation
  always_ff @(posedge clk) if (rst) begin act <= 0; fo <= {{(FO-1){1'b0}}, 1'b1}; wait_c <= 0; sl <= {{(NS-1){1'b0}}, 1'b1}; first_n <= 1; issued <= 0; more <= 0; end
    else if (start) begin act <= 1; fo <= {{(FO-1){1'b0}}, 1'b1}; wait_c <= 0; sl <= {{(NS-1){1'b0}}, 1'b1}; first_n <= 1; issued <= 0; more <= max_slots != 0; end
    else begin
      if (go & fo[0]) begin wait_c <= gap - 8'd1; issued <= issued + 16'd1; end else if (wait_c != 0) wait_c <= wait_c - 8'd1;
      more <= issued < max_slots; // issued changes at the first fold, the next slot starts at least FO >= 2 cycles later
      if (go) begin fo <= {fo[FO-2:0], fo[FO-1]}; if (last) begin sl <= {sl[NS-2:0], sl[NS-1]}; if (sl[NS-1]) first_n <= 0; end end
      if (act & ~infl & fo[0] & (ok | ~more) & ~go) act <= 0;
    end
  assign busy = act;
  // ---- pipeline tags: one-hot slot and fold (= C2V word), valid bits
  logic [4*NS-1:0] ts; logic [4*FO-1:0] tf; logic [1:0] ff; // index = stage - 1
  always_ff @(posedge clk) begin vv <= {vv[3:0], go} & {5{~rst & ~start}}; vx <= {vx[4:0], go} & {6{~rst & ~start}}; if (go) begin ts[0 +: NS] <= sl; tf[0 +: FO] <= fo; ff[0] <= first_n; end
    for (int i = 1; i < 4; i++) if (vv[i-1]) begin ts[i*NS +: NS] <= ts[(i-1)*NS +: NS]; tf[i*FO +: FO] <= tf[(i-1)*FO +: FO]; end if (vv[0]) ff[1] <= ff[0]; end
  // ---- S1 controls: read position of check i*FO+f in the old rotation: (i*FO + f + shift) mod Z = (i + hi)*FO + lo; lo selects the column fold, hi the rotation
  logic [W*CN*FO-1:0] sel; logic [W*HW-1:0] sh; logic [WC-1:0] rsel, wsel; wire [LF-1:0] fb; for (genvar b = 0; b < LF; b++) begin : g_fb wire [FO-1:0] t; for (genvar f = 0; f < FO; f++) begin : k assign t[f] = fo[f] & ((f >> b) & 1); end assign fb[b] = |t; end
  for (genvar s = 0; s < NS; s++) for (genvar f = 0; f < FO; f++) begin : g_a always_ff @(posedge clk) begin if (go) rsel[s*FO+f] <= sl[s] & fo[f]; if (vv[2]) wsel[s*FO+f] <= ts[2*NS+s] & tf[2*FO+f]; end end
  logic [W*CN*FO-1:0] wem; // S5: column write enables
  for (genvar k = 0; k < W; k++) begin : g_sel
    wire [SW-1:0] a1, an; rom1h #(.N(NS), .W(SW), .T(shmask(k, 1))) u_1(.h(sl), .q(a1)); rom1h #(.N(NS), .W(SW), .T(shmask(k, 0))) u_n(.h(sl), .q(an));
    wire [SW-1:0] t = (first_n ? a1 : an) + {{(SW-LF){1'b0}}, fb}; always_ff @(posedge clk) if (go) sh[k*HW +: HW] <= t[SW-1 -: HW];
    for (genvar n = 0; n < CN; n++) if (n < MS_LANE_N[k*8 +: 8]) begin : c localparam int C = MS_LANE_L[(k*CN+n)*16 +: 16]; localparam logic [NS-1:0] K = cmask(k, C); wire hr = |(sl & K), hw = vv[3] & (|(ts[3*NS +: NS] & K));
      for (genvar f = 0; f < FO; f++) begin : s always_ff @(posedge clk) begin if (go) sel[(k*CN+n)*FO+f] <= hr & (t[LF-1:0] == f); wem[(k*CN+n)*FO+f] <= hw & tf[3*FO+f]; end end end
  end
  // ---- load registers
  logic [NG-1:0] lds, ldm, ldw; logic [PC*Z-1:0] ldd; always_ff @(posedge clk) if (ld_s | ld_m) ldd <= ld_d;
  for (genvar g = 0; g < NG; g++) begin : g_ld always_ff @(posedge clk) begin lds[g] <= ld_s & ~rst & (ld_g == g); ldm[g] <= ld_m & ~rst & (ld_g == g); ldw[g] <= ld_m & ld_w & ~rst & (ld_g == g); end end
  // ---- lanes, check slices, posterior columns
  wire [W*CN*ZF*QP-1:0] cs; wire [W*ZF*QP-1:0] lane, wlane; wire [ZF-1:0] clean;
  for (genvar k = 0; k < W; k++) begin : g_lane localparam int N = MS_LANE_N[k*8 +: 8];
    orlane #(.Z(ZF), .B(QP), .N(N), .ORD(ORD)) u(.clk(clk), .en(vv[0]), .d(cs[k*CN*ZF*QP +: N*ZF*QP]), .sh(sh[k*HW +: HW]), .q(lane[k*ZF*QP +: ZF*QP])); end
  for (genvar z = 0; z < ZF; z++) begin : g_cnu
    wire [W*QP-1:0] cp, cl; wire [RW-1:0] rd, wr; for (genvar k = 0; k < W; k++) begin : c assign cp[k*QP +: QP] = lane[(k*ZF+z)*QP +: QP]; assign wlane[(k*ZF+z)*QP +: QP] = cl[k*QP +: QP]; end
    ms_cmem #(.MB(WC), .RW(RW), .RR(1)) u_m(.clk(clk), .we(vv[3]), .wsel(wsel), .wd(wr), .re(vv[0]), .rsel(rsel), .rd(rd));
    ms_cnu #(.W(W), .QM(QM), .QP(QP), .NUM(0), .SM(1), .PIPE_Q(1), .PIPE_M(1), .PIPE_L(1), .HOLE(0), .NT(NT), .RB(RB), .PTREE(1), .TREE(1), .LATCH(1), .DMX(0), .INV(1), .TE(W), .LN({W{4'd1}}), .THR(THR), .REC(REC)) u(.clk(clk), .v2(vv[1]), .first2(ff[1]), .rd(rd),
      .used({W{1'b1}}), .p(cp), .v3(vv[2]), .used4({W{1'b1}}), .v4(vv[3]), .ds({W{1'b0}}), .wr(wr), .l(cl), .clean(clean[z]));
  end
  for (genvar c = 0; c < NB; c++) begin : g_col
    localparam int N = MS_COLU_N[c*8 +: 8]; wire [N*FO-1:0] we, sm; wire [N*ZF*QP-1:0] wd, qq; wire [Z-1:0] d1;
    for (genvar f = 0; f < FO; f++) for (genvar i = 0; i < ZF; i++) begin : m assign d1[f*ZF+i] = ldd[(c%PC)*Z + i*FO+f]; end
    for (genvar n = 0; n < N; n++) begin : o localparam int K = MS_COLU_L[(c*CN+n)*16 +: 16], Q = pos(K, c); assign we[n*FO +: FO] = wem[(K*CN+Q)*FO +: FO]; assign sm[n*FO +: FO] = sel[(K*CN+Q)*FO +: FO];
      assign wd[n*ZF*QP +: ZF*QP] = wlane[K*ZF*QP +: ZF*QP]; assign cs[(K*CN+Q)*ZF*QP +: ZF*QP] = qq[n*ZF*QP +: ZF*QP]; end
`ifdef OBS
    wire [Z*QP-1:0] obs; assign app[c*Z*QP +: Z*QP] = obs; // raw storage, index [column][fold][position], magnitudes complemented
`endif
    ms_colsel #(.ZF(ZF), .QP(QP), .N(N), .FO(FO)) u(.clk(clk), .ld_s(lds[c/PC]), .ld_m(ldm[c/PC]), .ld_w(ldw[c/PC]), .ld_d(d1), .we(we), .wd(wd), .sel(sm), .osel(osg[c/PC]), .o(oc[c*Z +: Z]),
`ifdef OBS
      .obs(obs),
`endif
      .q(qq));
  end
  // ---- read-out. A column is stored in the rotation of the layer that wrote it last, which depends on the slot in which decoding stopped (MS_ORT):
  // [group select] [signs of 4 columns, shift look-up] [rotate back]
  logic [4:0] lsl; // layer of the last completed slot
  wire [NB*Z-1:0] oc; logic [NG-1:0] osg; logic [NS-1:0] lh; logic o1, o2; logic [PC*SW-1:0] osh; wire [PC*Z-1:0] od, od_n, orr;
  always_ff @(posedge clk) begin o1 <= rd_v & ~rst; o2 <= o1 & ~rst; for (int s = 0; s < NS; s++) lh[s] <= lsl == 5'(s); end
  for (genvar g = 0; g < NG; g++) begin : g_osg always_ff @(posedge clk) osg[g] <= rd_v & ~rst & (rd_g == g); end
  for (genvar p = 0; p < PC; p++) begin : g_ord logic [SW-1:0] t, tc; logic [Z-1:0] m, mm;
    always_comb begin t = '0; mm = '0; for (int g = 0; g < NG; g++) if (g*PC+p < NB) begin tc = '0; for (int s = 0; s < NS; s++) tc |= MS_ORT[((g*PC+p)*NS+s)*8 +: SW] & {SW{lh[s]}}; t |= tc & {SW{osg[g]}}; mm |= oc[(g*PC+p)*Z +: Z]; end
      for (int f = 0; f < FO; f++) for (int i = 0; i < ZF; i++) m[i*FO+f] = mm[f*ZF+i]; end
    assign od_n[p*Z +: Z] = m; always_ff @(posedge clk) if (o1) osh[p*SW +: SW] <= t;
    rot #(.Z(Z), .B(1), .ORD(ORD)) u_rot(.d(od[p*Z +: Z]), .sh(osh[p*SW +: SW]), .q(orr[p*Z +: Z]));
  end
  regbank #(.W(PC*Z)) u_od(.clk(clk), .en(o1), .d(od_n), .q(od)); regbank #(.W(PC*Z)) u_oq(.clk(clk), .en(o2), .d(orr), .q(rd_d));
  // ---- early stop. S5: clean flags at the check nodes; S6: one register per flag placed near its check node (E14), then allc; first/last fold of the slot; S7: consecutive clean slots
  logic [ZF-1:0] clq; wire allc = &clq; logic v6, f6, l6, f5, l5, cacc; logic [CWD-1:0] cnt; wire sc = allc & (cacc | f6);
  always_ff @(posedge clk) begin f5 <= tf[3*FO]; l5 <= tf[3*FO+FO-1]; f6 <= f5; l6 <= l5; v6 <= vv[4] & ~rst & ~start; clq <= clean;
    if (rst | start) begin cnt <= 0; ok <= 0; slots <= 0; lsl <= 5'(NS-1); end
    else if (v6) begin cacc <= sc; if (l6) begin slots <= slots + 16'd1; lsl <= (lsl == 5'(NS-1)) ? 5'd0 : lsl + 5'd1; cnt <= sc ? cnt + {{(CWD-1){1'b0}}, cnt != NS} : 0; if (et_en & sc & (cnt >= NS-1)) ok <= 1; end end end
endmodule
`default_nettype wire
