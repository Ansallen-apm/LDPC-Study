// CL2: two-bit column-layered bit flipping, PC block columns per cycle, syndrome update visible 3 groups later (LAT=2 in the reference model).
// 2026-12-30: rst clears every pipeline valid, so one reset cycle is enough even if clr and the first load beat follow at once (before: two cycles);
// read-out port. E13 version of the E9b top, with the options of bp8 fixed (LATCH, DMX, ISO, OM = 1, WP = 2). Same decoding behaviour; changed for timing:
//  - every control signal that leaves for a macro is a register output, look-ups use one-hot indices;
//  - the LUT of the iteration is captured in each slice; flip-any is registered in each slice (af);
//  - stop: "syndrome zero and no flip pending" is evaluated one cycle later (3 instead of 2 cycles after the read of the first group that saw the zero
//    syndrome). Groups read meanwhile see u = 0 everywhere; the LUT entries for u = 0 must not flip (true for lut rows 1,2,3,5; the bench checks it).
//    Row 4 (weight <= thr[2] = 0) would flip, so a zero syndrome found in the weight cycles ends decoding before the next iteration (saves cycles).
// Pipeline: [syndrome select+shift, strength read] [count, LUT, state write] [shift back, syndrome XOR]. Original work.
`default_nettype none
module bf_top #(
`include "bf_tab.svh"
  parameter int NLUT = 5, NT = 3, WLAT = 3, CH = 32, MIS = 1, ISO = 1, LATCH = 1, WP = 2, DMX = 1, ORD = 2, OM = 1)
  (input wire clk, input wire rst, input wire [NLUT*40-1:0] lut, input wire [NT*$clog2(MB*Z+1)-1:0] thr, input wire [7:0] kick, input wire [7:0] kper,
   input wire clr, input wire ld, input wire [7:0] ld_g, input wire [PC*Z-1:0] ld_d, input wire start, input wire [7:0] max_it,
   output logic busy, output logic ok, output logic [7:0] iter, output logic [15:0] groups,
   input wire rd_v, input wire [7:0] rd_g, input wire rd_raw, output wire [PC*Z-1:0] rd_d // read-out: rd_d is valid two cycles after rd_v
`ifdef OBS
   , output wire [PC*G*Z-1:0] hd, output wire [MB*Z-1:0] syn_o, input wire dump
`endif
   );
  localparam int SW = $clog2(Z), CW = $clog2(MB*Z+1), SB = $clog2(PC);
  function automatic integer lidx(input integer e, input integer r); integer n; begin lidx = 0; for (n = CN-1; n >= 0; n = n-1) if (n < BF_LANE_N[e*8 +: 8] && BF_LANE_L[(e*CN+n)*16 +: 16] == r) lidx = n; end endfunction
  function automatic [31:0] nosel(input integer r); integer n; begin nosel = 0; for (n = 0; n < CN; n = n+1) if (n < BF_LAYR_N[r*8 +: 8]) nosel = nosel | ({31'd0, ~BF_FIX[BF_LAYR_L[(r*CN+n)*16 +: 16]]} << n); end endfunction
  function automatic [63:0] gslot(input integer r); integer n; begin gslot = 0; for (n = 0; n < CN; n = n+1) if (n < BF_LAYR_N[r*8 +: 8]) gslot = gslot | ({56'd0, BF_SLOT[BF_LAYR_L[(r*CN+n)*16 +: 16]*8 +: 8]} << (SB*n)); end endfunction
  function automatic [G-1:0] gmask(input integer e, input integer r); integer g; begin for (g = 0; g < G; g = g+1) gmask[g] = BF_LAY[(g*NE+e)*16 +: 16] == r; end endfunction // groups in which lane e serves layer r
  function automatic [G*SW-1:0] shmask(input integer e, input integer inv); integer g; begin for (g = 0; g < G; g = g+1) shmask[g*SW +: SW] = inv != 0 ? (Z - BF_SH[(g*NE+e)*16 +: 16]) % Z : BF_SH[(g*NE+e)*16 +: 16]; end endfunction
  // ---- control. cnt counts the cycles of one iteration: G issue cycles, 2 drain cycles, WLAT weight cycles if needed
  localparam logic [7:0] C_D = G+1, C_W = G+1+WLAT;
  logic [7:0] cnt, kc; logic run, kicked, v1, v2, v3, g0_2, g0_3; wire [NE*SW-1:0] sh_n, sh_2;
  wire [7:0] itn = iter + 8'd1; wire last_it = iter >= max_it; wire kick_n = (kick != 0) & (itn >= kick) & (kc == 0), need_w = ~kick_n | last_it;
  logic ld2; wire at_d = run & (cnt == C_D), at_w = run & (cnt == C_W); wire done; logic z0; wire stop_w = at_w & (z0 | last_it); // z0: syndrome zero, registered
  always_ff @(posedge clk) if (rst) begin run <= 0; cnt <= 0; iter <= 0; kc <= 0; kicked <= 0; ok <= 0; end
    else if (start) begin run <= 1; cnt <= C_D+8'd1; iter <= 0; kc <= 0; kicked <= 0; ok <= 0; end
    else if (run) begin
      if (done) begin run <= 0; ok <= 1; if (g0_3) iter <= iter - 8'd1; end // zero already when the first group was read: solved by the previous iteration
      else if (at_d & ~need_w) begin cnt <= 0; iter <= itn; kicked <= 1; kc <= kper - 8'd1; end
      else if (at_w) begin if (stop_w) begin run <= 0; ok <= z0; end else begin cnt <= 0; iter <= itn; kicked <= kick_n; kc <= kick_n ? kper - 8'd1 : kc - {7'd0, kc != 0}; end end
      else cnt <= cnt + 8'd1;
    end
  assign busy = run;
  // E14: the isolation of the syndrome outputs opens in the cycle after the last load beat, at least one cycle before the first read (E13 used run, which
  // rises in the same cycle in which the weight unit captures the syndrome: a single-cycle path through 5120 gates that its timing model did not contain)
  logic iso; always_ff @(posedge clk) if (rst | clr) iso <= 0; else if (start | (ld2 & ~ld)) iso <= 1; else if (run & (done | stop_w)) iso <= 0;
  wire first_n = (at_d & ~need_w) | (at_w & ~stop_w), iss_n = run & ~done & (first_n | (cnt < G-1)); // issue in the next cycle
  wire [7:0] nxt = first_n ? 8'd0 : cnt + 8'd1; wire [G-1:0] nh; for (genvar g = 0; g < G; g++) begin : g_nh assign nh[g] = nxt == g; end
  logic [NE*CN-1:0] sel; logic [NE*SW-1:0] shr, shf3; logic [G-1:0] rsel, wsel; logic acte;
  always_ff @(posedge clk) begin v1 <= iss_n & ~rst & ~start; acte <= iss_n & first_n; if (iss_n) begin rsel <= nh; shr <= sh_n; end if (rst | start) groups <= 0; else if (v1) groups <= groups + 16'd1; end
  always_ff @(posedge clk) begin v2 <= v1 & ~rst; v3 <= (v2 | ld2) & ~rst; g0_2 <= rsel[0]; g0_3 <= g0_2; end
  // loading uses the flip path: hard bits are written as "flips" into a cleared syndrome (one group per cycle)
  wire [PC*Z-1:0] ldd2; always_ff @(posedge clk) ld2 <= ld & ~rst; regbank #(.W(PC*Z)) u_ldd(.clk(clk), .en(ld), .d(ld_d), .q(ldd2)); // E14: clock-gated, idle while decoding
  for (genvar g = 0; g < G; g++) begin : g_ws always_ff @(posedge clk) if (v1 | ld) wsel[g] <= ld ? ld_g == g : rsel[g]; end // group in stage 2
  // ---- read-out: group g may be read in the cycle in which beat g of the next frame is loaded, or earlier
  logic [G-1:0] osel; logic oraw, ov; wire [PC*Z-1:0] od; always_ff @(posedge clk) begin ov <= rd_v & ~rst; oraw <= rd_raw; end
  for (genvar g = 0; g < G; g++) begin : g_os always_ff @(posedge clk) osel[g] <= rd_v & ~rst & (rd_g == g); end
  regbank #(.W(PC*Z)) u_od(.clk(clk), .en(ov), .d(od), .q(rd_d));
  // ---- datapath
  wire [39:0] act_d; wire [MB*Z-1:0] syn; wire [MB-1:0] nz; wire [NE*Z-1:0] sl; wire [PC*Z-1:0] flip; wire [PC-1:0] anyf; wire [PC*(Z/CH)-1:0] af_c; wire [NE*CN*Z-1:0] fd;
  for (genvar e = 0; e < NE; e++) begin : g_e
    localparam int N = BF_LANE_N[e*8 +: 8], P = BF_SLOT[e*8 +: 8], FS = BF_FSH[e*16 +: 16]; localparam bit FIX = BF_FIX[e]; wire [N*Z-1:0] di; wire [SW-1:0] s3 = shf3[e*SW +: SW];
    rom1h #(.N(G), .W(SW), .T(shmask(e, 1))) u_rr(.h(nh), .q(sh_n[e*SW +: SW])); rom1h #(.N(G), .W(SW), .T(shmask(e, 0))) u_rf(.h(wsel), .q(sh_2[e*SW +: SW]));
    if (!FIX) begin : g_sf always_ff @(posedge clk) if (v2 | ld2) shf3[e*SW +: SW] <= sh_2[e*SW +: SW]; end
    logic [N-1:0] ds; // destination layer of this lane in stage 3, zero in idle cycles
    for (genvar n = 0; n < N; n++) begin : i localparam int R = BF_LANE_L[(e*CN+n)*16 +: 16]; localparam logic [G-1:0] K = gmask(e, R); assign di[n*Z +: Z] = syn[R*Z +: Z];
      always_ff @(posedge clk) begin if (iss_n) sel[e*CN+n] <= |(nh & K); if (!FIX) ds[n] <= (v2 | ld2) & ~rst & (|(wsel & K)); end end
    if (FIX) begin : g_fix
      wire [N*Z-1:0] dr; for (genvar n = 0; n < N; n++) for (genvar z = 0; z < Z; z++) begin : z assign dr[n*Z+z] = di[n*Z+(z+Z-FS)%Z]; end
      sellane #(.Z(Z), .N(N)) u_rd(.clk(clk), .en(v1), .d(dr), .sel(sel[e*CN +: N]), .q(sl[e*Z +: Z]));
      for (genvar n = 0; n < N; n++) for (genvar z = 0; z < Z; z++) begin : o assign fd[(e*CN+n)*Z+z] = flip[P*Z+(z+FS)%Z]; end
    end else begin : g_rot
      rdlane #(.Z(Z), .B(1), .N(N), .REG(1), .ORD(ORD)) u_rd(.clk(clk), .en(v1), .d(di), .sel(sel[e*CN +: N]), .sh(shr[e*SW +: SW]), .q(sl[e*Z +: Z]));
      wire v3c; dffone u_v3(.CK(clk), .D((v2 | ld2) & ~rst), .Q(v3c)); // own copy: the latch enable has only half a cycle
      // E14: latch and destination selection stay closed when no bit of this column flipped (af: registered in the slices, valid in the cycle of v3)
      wire fen; wire [N-1:0] dsg; wire [SW-1:0] s3g; assign s3g[SW-1:4] = s3[SW-1:4]; anygate #(.N(N)) u_ag(.af(af_c[P*(Z/CH) +: Z/CH]), .v(v3c), .s(ds), .sh(s3[3:0]), .en(fen), .so(dsg), .sho(s3g[3:0])); // needs Z/CH = 8
      bf_flane #(.Z(Z), .N(N), .DMX(1), .ORD(ORD)) u_fl(.clk(clk), .en(fen), .d(flip[P*Z +: Z]), .sh(s3g), .sel(dsg), .q(fd[e*CN*Z +: N*Z]));
    end
  end
  for (genvar p = 0; p < PC; p++) begin : g_p
    localparam int DV = BF_DV[p*8 +: 8], E0 = BF_E0[p*8 +: 8]; wire [Z/CH-1:0] af; assign anyf[p] = |af; assign af_c[p*(Z/CH) +: Z/CH] = af;
    for (genvar c = 0; c < Z/CH; c++) begin : g_c
      wire [DV*CH-1:0] si; wire [G*CH-1:0] y, m;
      for (genvar k = 0; k < DV; k++) begin : k assign si[k*CH +: CH] = sl[(E0+k)*Z + c*CH +: CH]; end
      bf_slice #(.DEPTH(G), .W(CH), .DV(DV), .MIS(MIS)) u(.clk(clk), .en1(v1), .rsel(rsel), .en2(v2), .wsel(wsel), .ld(ld2), .ld_d(ldd2[p*Z + c*CH +: CH]),
        .s(si), .acte(acte), .act_d(act_d), .flip(flip[p*Z + c*CH +: CH]), .y(y), .m(m), .af(af[c]), .osel(osel), .oraw(oraw), .o(od[p*Z + c*CH +: CH]));
`ifdef OBS
      for (genvar g = 0; g < G; g++) begin : o assign hd[(g*PC+p)*Z + c*CH +: CH] = y[g*CH +: CH] ^ m[g*CH +: CH]; end
`endif
    end
  end
  for (genvar r = 0; r < MB; r++) begin : g_s
    localparam int N = BF_LAYR_N[r*8 +: 8]; wire [N*Z-1:0] f; logic [N-1:0] s; wire [N-1:0] act_l; // s: lanes that address this layer in stage 3
    for (genvar n = 0; n < N; n++) begin : i localparam int E = BF_LAYR_L[(r*CN+n)*16 +: 16], P = BF_SLOT[E*8 +: 8], Q = lidx(E, r); localparam logic [G-1:0] K = gmask(E, r);
      assign f[n*Z +: Z] = fd[(E*CN+Q)*Z +: Z]; assign act_l[n] = anyf[P]; always_ff @(posedge clk) s[n] <= (v2 | ld2) & ~rst & (|(wsel & K)); end
    wire [N-1:0] sg; assign sg = s & act_l; wire sen = |sg; // columns without flips send zeros
    bf_synd #(.Z(Z), .N(N), .ISO(ISO), .NOSEL(nosel(r)), .OM(OM), .NP(PC), .GS(gslot(r))) u(.clk(clk), .clr(clr), .en(sen), .iso(iso), .sel(sg), .f(f), .q(syn[r*Z +: Z]), .nz(nz[r]));
  end
  wire ph_1 = run & (cnt == G+2) & ~last_it, ph_2 = run & (cnt == G+3) & ~last_it, ph_3 = run & (cnt == G+4) & ~last_it, ph_p = start | (at_d & need_w & ~last_it);
  bf_phase #(.M(MB*Z), .NT(NT), .NLUT(NLUT)) u_w(.clk(clk), .enp(ph_p), .en1(ph_1), .s(syn), .en2(ph_2), .en2b(ph_3), .kicked(kicked), .thr(thr), .lut(lut), .act_d(act_d));
  // ---- stop. In cycle t+2: z2 = group t read a zero syndrome; f1, f2 = flips of groups t-1, t-2 that were not in it yet
  logic z1, z2, f1, f2; assign done = z2 & ~f1 & ~f2;
  always_ff @(posedge clk) begin z0 <= ~(|nz); if (rst | start) begin z1 <= 0; z2 <= 0; f1 <= 0; f2 <= 0; end else begin z1 <= v1 & ~(|nz); z2 <= z1; f1 <= v3 & (|anyf); f2 <= f1; end end
`ifdef OBS
  assign syn_o = syn;
`endif
endmodule
`default_nettype wire
