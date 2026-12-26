// CL2: two-bit column-layered bit flipping, PC block columns per cycle, syndrome update visible 3 groups later
// (LAT=2 in the reference model). Pipeline: [syndrome select+shift, strength read] [count, LUT, state write] [shift back, syndrome XOR].
// Original work.
// E8 options (all 0 = E6 design): ISO syndrome outputs forced to 0 outside decoding; LATCH write lanes hold their value until the shifter
// has settled, and shift amount and lane selection stay quiet for slots without flips; WP pipelined syndrome weight; DMX layer selection at
// the write lane instead of the syndrome layer; ORD structure of the shifters (common.sv);
// WP=2 (E9b) one more weight stage. Any PC: connection tables are CN entries wide (E8: 8).
// OM cheaper merge in the syndrome layers. Lanes marked in BF_FIX (table file) have a constant shift and no rotator.
`default_nettype none
`include "code_pkg.svh"
`ifndef BF_PARAMS
 `define BF_PARAMS NLUT = 5, NT = 3, WLAT = 1, CH = 32, MIS = 1, ISO = 0, LATCH = 0, WP = 0, DMX = 0, ORD = 0, OM = 0
`endif
module bf_top #(parameter int `BF_PARAMS)
  (input wire clk, input wire rst, input wire [NLUT*40-1:0] lut, input wire [NT*$clog2(MB*Z+1)-1:0] thr, input wire [7:0] kick, input wire [7:0] kper,
   input wire clr, input wire ld, input wire [7:0] ld_g, input wire [PC*Z-1:0] ld_d, input wire start, input wire [7:0] max_it,
   output logic busy, output logic ok, output logic [7:0] iter, output logic [15:0] groups, output wire [PC*G*Z-1:0] hd, output wire [MB*Z-1:0] syn_o, input wire dump);
  localparam int SW = $clog2(Z), CW = $clog2(MB*Z+1), SB = $clog2(PC);
  function automatic int lidx(int e, int r); for (int n = 0; n < CN; n++) if (n < int'(BF_LANE_N[e*8 +: 8]) && int'(BF_LANE_L[(e*CN+n)*16 +: 16]) == r) return n; return 0; endfunction
  function automatic logic [31:0] nosel(int r); nosel = '0; for (int n = 0; n < int'(BF_LAYR_N[r*8 +: 8]); n++) nosel[n] = (DMX != 0) & ~BF_FIX[int'(BF_LAYR_L[(r*CN+n)*16 +: 16])]; endfunction
  function automatic logic [63:0] gslot(int r); gslot = 0; for (int n = 0; n < CN; n++) if (n < int'(BF_LAYR_N[r*8 +: 8])) gslot = gslot | (64'(BF_SLOT[int'(BF_LAYR_L[(r*CN+n)*16 +: 16])*8 +: 8]) << (SB*n)); endfunction
  if (WLAT != WP+1) $error("WLAT must be WP+1");
  // ---- control. cnt counts the cycles of one iteration: G issue cycles, 2 drain cycles, WLAT weight cycles if needed
  logic [7:0] cnt, kc; logic v1, v2, v3; logic [7:0] g1, g2, g3; logic kicked, kick1; logic run; logic [NT-1:0] le;
  wire [7:0] itn = iter + 8'd1; wire last_it = iter >= max_it;
  wire done; wire kick_n = (kick != 0) & (itn >= kick) & (kc == 0);
  wire need_w = ~kick_n | last_it;
  wire iss = run & ~done & (int'(cnt) < G);
  wire ph_en = run & (int'(cnt) == G+1+WLAT) & ~last_it;  // weight sampled after the drain, only when the LUT depends on it
  // state: cnt==G+2.. are weight cycles entered with a drained pipeline; the first iteration enters at G+1
  always_ff @(posedge clk) if (rst) begin run <= 0; cnt <= 0; iter <= 0; kc <= 0; kicked <= 0; groups <= 0; ok <= 0; end
    else if (start) begin run <= 1; cnt <= 8'(G+2); iter <= 0; kc <= 0; kicked <= 0; groups <= 0; ok <= 0; end
    else if (run) begin
      if (done) begin run <= 0; ok <= 1; if (g2 == 0) iter <= iter - 8'd1; end // solved at the end of the previous iteration
      if (iss) groups <= groups + 1;
      if (done) cnt <= cnt; else if (int'(cnt) == G+1) begin
        if (need_w) cnt <= cnt + 1; else begin cnt <= 0; iter <= itn; kicked <= 1; kc <= kper - 1; end
      end else if (int'(cnt) == G+1+WLAT) begin
        if (last_it) begin run <= 0; ok <= ~(|nz); end
        else begin cnt <= 0; iter <= itn; kicked <= kick_n; kc <= kick_n ? kper - 8'd1 : kc - 8'(kc != 0); end end
      else cnt <= cnt + 1;
    end
  assign busy = run;
  // selects are registered one cycle ahead: nxt = group that will be read in the next cycle
  wire iss_n = run & ~done & ((int'(cnt) < G-1) | ((int'(cnt) == G+1) & ~need_w) | ((int'(cnt) == G+1+WLAT) & ~last_it));
  wire [7:0] nxt = (int'(cnt) < G-1) ? cnt + 8'd1 : 8'd0;
  wire [15:0] ng = 16'(nxt);
  logic [NE*CN-1:0] sel; logic [NE*SW-1:0] shr, shf2, shf3; logic [G-1:0] rsel, wsel;
  for (genvar e = 0; e < NE; e++) for (genvar n = 0; n < CN; n++) begin : g_sel
    localparam int R = n < int'(BF_LANE_N[e*8 +: 8]) ? int'(BF_LANE_L[(e*CN+n)*16 +: 16]) : -2;
    always_ff @(posedge clk) if (iss_n) sel[e*CN+n] <= int'(BF_LAY[(ng*NE+e)*16 +: 16]) == R;
  end
  always_ff @(posedge clk) if (iss_n) for (int e = 0; e < NE; e++) shr[e*SW +: SW] <= SW'((Z - int'(BF_SH[(ng*NE+e)*16 +: 16])) % Z);
  always_ff @(posedge clk) if (iss_n) for (int g = 0; g < G; g++) rsel[g] <= int'(nxt) == g;
  assign v1 = iss; assign g1 = cnt;
  wire [7:0] gw = ld ? ld_g : g1;
  always_ff @(posedge clk) begin v2 <= v1 & ~rst; if (v1) g2 <= g1; v3 <= (v2 & ~done) | ld2; if (v2 | ld2) g3 <= g2_ld; end
  // loading uses the flip path: hard bits are written as "flips" into a cleared syndrome (one group per cycle)
  logic ld2; logic [7:0] lg2; logic [PC*Z-1:0] ldd2; wire [7:0] g2_ld = ld2 ? lg2 : g2;
  always_ff @(posedge clk) begin ld2 <= ld & ~rst; if (ld) begin lg2 <= ld_g; ldd2 <= ld_d; end end
  always_ff @(posedge clk) if (v1 | ld) for (int g = 0; g < G; g++) wsel[g] <= int'(gw) == g;
  // ---- active LUT (held during an iteration)
  logic [39:0] act; wire [2:0] nle = 3'(le[0]) + 3'(le[1]) + 3'(le[2]);
  wire act_en = v1 & (cnt == 0);
  if (WP == 0) begin : g_a always_ff @(posedge clk) if (act_en) act <= kicked ? lut[(NLUT-1)*40 +: 40] : lut[nle*40 +: 40]; end
  // ---- datapath
  wire [MB*Z-1:0] syn; wire [MB-1:0] nz; assign syn_o = syn; wire [NE*Z-1:0] sl, fl; wire [PC*Z-1:0] flip; logic [PC-1:0] anyf; wire [PC-1:0] anyn; wire [NE*CN*Z-1:0] fd;
  for (genvar e = 0; e < NE; e++) begin : g_e
    localparam int N = int'(BF_LANE_N[e*8 +: 8]), P = int'(BF_SLOT[e*8 +: 8]); wire [N*Z-1:0] di; wire [SW-1:0] s3 = shf3[e*SW +: SW];
    for (genvar n = 0; n < N; n++) begin : i localparam int R = int'(BF_LANE_L[(e*CN+n)*16 +: 16]); assign di[n*Z +: Z] = syn[R*Z +: Z]; end
    localparam bit FIX = BF_FIX[e]; localparam int FS = int'(BF_FSH[e*16 +: 16]);
    wire [N-1:0] ds; // destination layer of this lane, only with DMX
    if (FIX) begin : g_fix
      wire [N*Z-1:0] dr; for (genvar n = 0; n < N; n++) for (genvar z = 0; z < Z; z++) begin : z assign dr[n*Z+z] = di[n*Z+(z+Z-FS)%Z]; end
      sellane #(.Z(Z), .N(N)) u_rd(.clk(clk), .en(v1), .d(dr), .sel(sel[e*CN +: N]), .q(sl[e*Z +: Z]));
      for (genvar z = 0; z < Z; z++) begin : z assign fl[e*Z+z] = flip[P*Z+(z+FS)%Z]; end
      for (genvar n = 0; n < N; n++) begin : o assign fd[(e*CN+n)*Z +: Z] = fl[e*Z +: Z]; end
    end else begin : g_rot
      rdlane #(.Z(Z), .B(1), .N(N), .REG(1), .ORD(ORD)) u_rd(.clk(clk), .en(v1), .d(di), .sel(sel[e*CN +: N]), .sh(shr[e*SW +: SW]), .q(sl[e*Z +: Z]));
      if (LATCH) begin : g_l
        bf_flane #(.Z(Z), .N(DMX ? N : 1), .DMX(DMX), .ORD(ORD)) u_fl(.clk(clk), .en(v3 & anyf[P]), .d(flip[P*Z +: Z]), .sh(s3), .sel(ds[0 +: (DMX ? N : 1)] & {(DMX ? N : 1){v3 & anyf[P]}}), .q(fd[e*CN*Z +: (DMX ? N : 1)*Z]));
        if (!DMX) for (genvar n = 1; n < N; n++) begin : o assign fd[(e*CN+n)*Z +: Z] = fd[e*CN*Z +: Z]; end
      end else begin : g_n
        rot #(.Z(Z), .B(1), .ORD(ORD)) u_fl(.d(flip[P*Z +: Z]), .sh(s3), .q(fl[e*Z +: Z]));
        for (genvar n = 0; n < N; n++) begin : o assign fd[(e*CN+n)*Z +: Z] = fl[e*Z +: Z]; end
      end
    end
    for (genvar n = 0; n < N; n++) begin : s if (DMX) begin : d logic q; assign ds[n] = q; localparam int R = int'(BF_LANE_L[(e*CN+n)*16 +: 16]);
      always_ff @(posedge clk) if (v2 | ld2) q <= int'(BF_LAY[(g2_ld*NE+e)*16 +: 16]) == R; end else begin : nd assign ds[n] = 1'b0; end end
    always_ff @(posedge clk) if (LATCH ? ld2 | anyn[P] : v2 | ld2) shf3[e*SW +: SW] <= BF_SH[(g2_ld*NE+e)*16 +: SW];
  end
  // a column of low degree leaves its highest lane without a layer: sel is all zero, so the lane reads 0
  for (genvar p = 0; p < PC; p++) begin : g_p
    localparam int DV = int'(BF_DV[p*8 +: 8]), E0 = int'(BF_E0[p*8 +: 8]);
    wire [Z/CH-1:0] an; assign anyn[p] = |an;
    for (genvar c = 0; c < Z/CH; c++) begin : g_c
      wire [DV*CH-1:0] si; wire [G*CH-1:0] y, m;
      for (genvar k = 0; k < DV; k++) begin : k assign si[k*CH +: CH] = sl[(E0+k)*Z + c*CH +: CH]; end
      bf_slice #(.DEPTH(G), .W(CH), .DV(DV), .MIS(MIS)) u(.clk(clk), .en1(v1), .rsel(rsel), .en2(v2 & ~done), .wsel(wsel), .ld(ld2), .ld_d(ldd2[p*Z + c*CH +: CH]),
        .s(si), .act(act), .flip(flip[p*Z + c*CH +: CH]), .y(y), .m(m), .anyn(an[c]));
      for (genvar g = 0; g < G; g++) begin : o assign hd[(g*PC+p)*Z + c*CH +: CH] = y[g*CH +: CH] ^ m[g*CH +: CH]; end
    end
    if (LATCH) begin : g_af logic q; assign anyf[p] = q; always_ff @(posedge clk) if ((v2 & ~done) | ld2) q <= ld2 | anyn[p]; end
    else begin : g_an assign anyf[p] = |flip[p*Z +: Z]; end
  end
  for (genvar r = 0; r < MB; r++) begin : g_s
    localparam int N = int'(BF_LAYR_N[r*8 +: 8]); wire [N*Z-1:0] f; logic [N-1:0] s; wire [N-1:0] act_l;
    for (genvar n = 0; n < N; n++) begin : i localparam int E = int'(BF_LAYR_L[(r*CN+n)*16 +: 16]), P = int'(BF_SLOT[E*8 +: 8]);
      localparam int Q = lidx(E, r); assign f[n*Z +: Z] = fd[(E*CN+Q)*Z +: Z]; assign act_l[n] = anyf[P];
      always_ff @(posedge clk) if (v2 | ld2) s[n] <= int'(BF_LAY[(g2_ld*NE+E)*16 +: 16]) == r;
    end
    wire sen = v3 & (|(s & act_l));
    bf_synd #(.Z(Z), .N(N), .ISO(ISO), .NOSEL(nosel(r)), .OM(OM), .NP(PC), .GS(gslot(r))) u(.clk(clk), .clr(clr), .en(sen), .iso(run), .sel(LATCH ? s & act_l & {N{(OM == 0) | v3}} : s), .f(f), .q(syn[r*Z +: Z]), .nz(nz[r]));
  end
  wire ph_1 = run & (int'(cnt) == G+2) & ~last_it, ph_2 = run & (int'(cnt) == G+3) & ~last_it, ph_3 = run & (WP == 2) & (int'(cnt) == G+4) & ~last_it,
    ph_p = start | (run & (int'(cnt) == G+1) & need_w & ~last_it);
  if (WP == 0) begin : g_w bf_weight #(.M(MB*Z), .NT(NT)) u_w(.clk(clk), .en(ph_en), .s(syn), .thr(thr), .le(le)); end
  else begin : g_wp assign le = '0; bf_phase #(.M(MB*Z), .NT(NT), .NLUT(NLUT), .ST(WP+2)) u_w(.clk(clk), .enp(ph_p), .en1(ph_1), .s(syn), .en2(ph_2), .en2b(ph_3), .en3(act_en), .kicked(kicked), .thr(thr), .lut(lut), .act(act)); end
  // ---- stop: syndrome zero as seen by the group read one cycle ago, and no flips from the two groups before it
  logic z1, f1;
  always_ff @(posedge clk) if (rst | start) begin z1 <= 0; f1 <= 0; end else begin z1 <= v1 & ~(|nz); f1 <= v3 & (|anyf); end
  assign done = z1 & ~f1 & ~(v3 & (|anyf));
`ifdef DUMP
  `include "bf_dump.svh"
`endif
endmodule
`default_nettype wire
