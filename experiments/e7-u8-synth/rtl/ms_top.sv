// Row-layered normalised min-sum decoder, one block row per issue slot, exact layered schedule (static gaps). Original work.
// Pipeline: [select+shift] P [C2V read, subtract] Q [min tree] M [normalise, add] posterior. D = 1+PIPE_P+PIPE_Q+PIPE_M must
// equal MSD in the table file. Early stop: MB consecutive slots whose checks were satisfied and that changed no sign.
`default_nettype none
`include "code_pkg.svh"
// defaults can be replaced as a whole: verilator --hierarchical cannot take -G for a design with parametrised sub-blocks
`ifndef MS_PARAMS
 `define MS_PARAMS QM = 4, QP = 6, NUM = 0, SM = 1, PIPE_P = 1, PIPE_Q = 1, PIPE_M = 1, NT = 7, RB = 4, PTREE = 0, TREE = 0, PIPE_X = 0, parameter [39:0] THR = 40'h2ce629061, parameter [31:0] REC = 32'h85433210
`endif
module ms_top #(parameter int `MS_PARAMS)
  (input wire clk, input wire rst, input wire ld, input wire [7:0] ld_g, input wire [PC*Z*QP-1:0] ld_d,
   input wire start, input wire et_en, input wire [15:0] max_slots,
   output logic busy, output logic [15:0] slots, output logic ok, output wire [NB*Z*QP-1:0] app, input wire dump);
  localparam int SW = $clog2(Z), D = 1 + PIPE_P + PIPE_Q + PIPE_X + PIPE_M, LW = $clog2(MB);
  // connectivity tables: lane k reads columns MS_LANE_L[8k..], column c is written by lanes MS_COLU_L[8c..]
  if (D != MSD) $error("pipeline depth does not match the schedule table");
  // ---- issue control
  wire pend; logic [LW-1:0] slot, slot_q; logic [7:0] wait_c; logic v1, first1, first_n; logic [15:0] issued; wire stop;
  wire go = busy & ~stop & (wait_c == 0) & (issued < max_slots);
  logic [5*LW-1:0] slp; logic [4:0] vv, ff; logic [4:1] vq, fq; logic [4*LW-1:0] sq;
  always_ff @(posedge clk) if (rst) begin busy <= 0; v1 <= 0; slot <= 0; wait_c <= 0; issued <= 0; first_n <= 1; end
    else if (start) begin busy <= 1; v1 <= 0; slot <= 0; wait_c <= 0; issued <= 0; first_n <= 1; end
    else begin
      v1 <= go; if (wait_c != 0) wait_c <= wait_c - 1;
      if (go) begin slot_q <= slot; first1 <= first_n; wait_c <= MS_GAP[slot*8 +: 8] - 8'd1; issued <= issued + 1;
        slot <= (int'(slot) == MB-1) ? '0 : slot + 1; if (int'(slot) == MB-1) first_n <= 0; end
      if (busy & ~go & (wait_c == 0) & ~pend) busy <= 0;
    end
  // registered one-hot selects and shift amounts (held in bubbles)
  logic [W*8-1:0] sel; logic [W*SW-1:0] sh;
  always_ff @(posedge clk) if (go) for (int k = 0; k < W; k++) begin
    sh[k*SW +: SW] <= first_n ? MS_SH1[(slot*W+k)*16 +: SW] : MS_SHN[(slot*W+k)*16 +: SW];
  end
  for (genvar k = 0; k < W; k++) for (genvar n = 0; n < 8; n++) begin : g_sel
    localparam int C = n < int'(MS_LANE_N[k*8 +: 8]) ? int'(MS_LANE_L[(k*8+n)*16 +: 16]) : -2;
    always_ff @(posedge clk) if (go) sel[k*8+n] <= int'(MS_COL[(slot*W+k)*16 +: 16]) == C;
  end
  // delay line: index = pipeline registers passed
  assign vv = {vq, v1}; assign ff = {fq, first1}; assign slp = {sq, slot_q};
  always_ff @(posedge clk) for (int i = 1; i < 5; i++) begin vq[i] <= vv[i-1] & ~rst & ~start; if (vv[i-1]) begin sq[(i-1)*LW +: LW] <= slp[(i-1)*LW +: LW]; fq[i] <= ff[i-1]; end end
  localparam int S2 = PIPE_P, S3 = PIPE_P+PIPE_Q, S4 = D-1;
  assign pend = |vv[D-1:0]; wire [LW-1:0] sl2 = slp[S2*LW +: LW], sl4 = slp[S4*LW +: LW];
  logic [MB-1:0] rsel, wsel; logic [W-1:0] used2, used4;
  always_comb for (int r = 0; r < MB; r++) begin rsel[r] = int'(sl2) == r; wsel[r] = int'(sl4) == r; end
  always_comb for (int k = 0; k < W; k++) begin used2[k] = MS_COL[(sl2*W+k)*16 +: 16] != 16'hffff; used4[k] = MS_COL[(sl4*W+k)*16 +: 16] != 16'hffff; end
  // ---- lanes, check slices, posterior columns
  wire [W*Z*QP-1:0] lane, wlane; wire [Z-1:0] clean;
  for (genvar k = 0; k < W; k++) begin : g_lane
    localparam int N = int'(MS_LANE_N[k*8 +: 8]); wire [N*Z*QP-1:0] di;
    for (genvar n = 0; n < N; n++) begin : i localparam int C = int'(MS_LANE_L[(k*8+n)*16 +: 16]); assign di[n*Z*QP +: Z*QP] = app[C*Z*QP +: Z*QP]; end
    rdlane #(.Z(Z), .B(QP), .N(N), .REG(PIPE_P)) u(.clk(clk), .en(v1), .d(di), .sel(sel[k*8 +: N]), .sh(sh[k*SW +: SW]), .q(lane[k*Z*QP +: Z*QP]));
  end
  wire [Z*W*QP-1:0] cp, cl;
  for (genvar z = 0; z < Z; z++) begin : g_cnu
    for (genvar k = 0; k < W; k++) begin : p
      assign cp[(z*W+k)*QP +: QP] = lane[(k*Z+z)*QP +: QP]; assign wlane[(k*Z+z)*QP +: QP] = cl[(z*W+k)*QP +: QP];
    end
    localparam int RW = W + 2*(QM-1) + $clog2(W); wire [RW-1:0] rd, wr;
    ms_cmem #(.MB(MB), .RW(RW)) u_m(.clk(clk), .we(vv[S4]), .wsel(wsel), .wd(wr), .rsel(rsel), .rd(rd));
    ms_cnu #(.W(W), .QM(QM), .QP(QP), .NUM(NUM), .SM(SM), .PIPE_Q(PIPE_Q), .PIPE_M(PIPE_M), .HOLE(MS_HOLE), .NT(NT), .RB(RB), .PTREE(PTREE), .TREE(TREE), .PIPE_X(PIPE_X), .THR(THR), .REC(REC)) u(.clk(clk), .v2(vv[S2]), .first2(ff[S2]), .rd(rd),
      .used(used2), .p(cp[z*W*QP +: W*QP]), .v3(vv[S3]), .used4(used4), .wr(wr), .l(cl[z*W*QP +: W*QP]), .clean(clean[z]));
  end
  for (genvar c = 0; c < NB; c++) begin : g_col
    localparam int N = int'(MS_COLU_N[c*8 +: 8]); wire [N-1:0] we; wire [N*Z*QP-1:0] wd;
    for (genvar n = 0; n < N; n++) begin : o localparam int K = int'(MS_COLU_L[(c*8+n)*16 +: 16]);
      assign we[n] = vv[S4] & (int'(MS_COL[(sl4*W+K)*16 +: 16]) == c); assign wd[n*Z*QP +: Z*QP] = wlane[K*Z*QP +: Z*QP]; end
    wire cl_ld = ld & (int'(ld_g) == c/PC); wire [Z*QP-1:0] cl_d = ld_d[(c%PC)*Z*QP +: Z*QP];
    ms_appcol #(.Z(Z), .QP(QP), .N(N)) u(.clk(clk), .ld(cl_ld), .ld_d(cl_d), .we(we), .wd(wd), .q(app[c*Z*QP +: Z*QP]));
  end
  // ---- early stop
  logic [LW:0] cnt; wire allc = &clean;
  assign stop = ok;
  always_ff @(posedge clk) if (rst | start) begin cnt <= 0; ok <= 0; slots <= 0; end
    else if (vv[S4]) begin slots <= slots + 1; cnt <= allc ? cnt + (LW+1)'(int'(cnt) < MB) : '0; if (et_en & allc & (int'(cnt) >= MB-1)) ok <= 1; end
`ifdef DUMP
  `include "ms_dump.svh"
`endif
endmodule
`default_nettype wire
