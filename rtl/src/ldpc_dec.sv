// LDPC decoder subsystem: N CL2 bit-flipping engines (first stage) and one shared min-sum decoder (fallback). NC input and NC output channels of 2048 bits;
// engine e belongs to channel e mod NC. A frame = 19 beats = 150 block columns of 256 bits in the P20z labelling, column 0 in the low bits of the first beat,
// the upper 512 bits of the last beat unused. Frames leave in order of completion on the channel they came in, identified by their tag.
// s_dir (first beat): skip CL2, for pages known to be bad. m_ok: decoded; m_src: 0 CL2, 1 min-sum; m_info: CL2 iterations or min-sum layers. A frame that fails
// (m_ok = 0) is delivered with the hard decisions of the min-sum decoder. ab_v/ab_tag: drop the frame with this tag; it works from the last input beat until
// the output starts, except while the frame moves to the min-sum decoder; ab_done two cycles later with ab_hit = 1 if dropped, 0 if it will still be delivered.
// Tags in flight must be unique for that. Configuration (change only while idle): see the case statement below. Single clock, reset: see rst_sync. Original work.
`default_nettype none
`ifndef LDPC_N
 `define LDPC_N 6
 `define LDPC_NC 2
`endif
module ldpc_dec #(parameter int N = `LDPC_N, NC = `LDPC_NC, TW = 8, DW = 2048)
  (input wire clk, input wire rst_n,
   input wire [NC-1:0] s_v, output wire [NC-1:0] s_r, input wire [NC*DW-1:0] s_d, input wire [NC*TW-1:0] s_tag, input wire [NC-1:0] s_dir,
   output wire [NC-1:0] m_v, input wire [NC-1:0] m_r, output wire [NC*DW-1:0] m_d, output wire [NC*TW-1:0] m_tag, output wire [NC-1:0] m_last, output wire [NC-1:0] m_ok, output wire [NC-1:0] m_src, output wire [NC*16-1:0] m_info,
   input wire ab_v, input wire [TW-1:0] ab_tag, output logic ab_done, output logic ab_hit,
   input wire cfg_we, input wire [5:0] cfg_a, input wire [31:0] cfg_d, output logic [31:0] cfg_q, output wire idle);
  localparam int NBT = 19, SD = TW+18, FD = 4; wire rst, up; rst_sync u_rst(.clk(clk), .rst_n(rst_n), .rst(rst), .up(up));
  // ---- configuration; reset values: CL2_P20_pc8.lut (E12), 20 iterations, 20 min-sum iterations
  logic [223:0] lut; logic [63:0] thr; logic [7:0] kick, kper, max_it; logic [15:0] max_slots; logic et; logic [31:0] c_in, c_cl2, c_esc, c_msok, c_msbad, c_ab;
`include "cl2_lut.svh"
  always_ff @(posedge clk) if (rst) begin lut <= {24'd0, LUT_DEF}; thr <= {25'd0, THR_DEF}; kick <= KICK_DEF; kper <= KPER_DEF; max_it <= 8'd20; max_slots <= 16'd400; et <= 1'b1; end
    else if (cfg_we) begin if (cfg_a < 6'd7) lut[cfg_a[2:0]*32 +: 32] <= cfg_d; // 0..6: LUT; 8, 9: weight thresholds
      case (cfg_a) 6'd8: thr[31:0] <= cfg_d; 6'd9: thr[63:32] <= cfg_d; 6'd10: {max_it, kper, kick} <= cfg_d[23:0]; 6'd11: begin max_slots <= cfg_d[15:0] < 16'd20 ? 16'd20 : cfg_d[15:0]; et <= cfg_d[16]; end default: ; endcase end
  always_ff @(posedge clk) begin cfg_q <= '0; if (cfg_a < 6'd7) cfg_q <= lut[cfg_a[2:0]*32 +: 32]; else case (cfg_a) 6'd8: cfg_q <= thr[31:0]; 6'd9: cfg_q <= thr[63:32]; 6'd10: cfg_q <= {8'd0, max_it, kper, kick}; 6'd11: cfg_q <= {15'd0, et, max_slots};
      6'd16: cfg_q <= c_in; 6'd17: cfg_q <= c_cl2; 6'd18: cfg_q <= c_esc; 6'd19: cfg_q <= c_msok; 6'd20: cfg_q <= c_msbad; 6'd21: cfg_q <= c_ab; default: ; endcase end // 16..21: frames in, solved by CL2, sent to the min-sum, solved there, failed, aborted
  // ---- engines
  wire [N-1:0] ev, er, en, dirs, ok, fail, go, adv, iss, lst, ehit, mgo, madv, ogo, oadv; wire [N*DW-1:0] ed, qd; wire [N*TW-1:0] et_i, etag; wire [N*8-1:0] eit; logic abv; logic [TW-1:0] abt;
  for (genvar e = 0; e < N; e++) begin : g_e
    cl2_eng #(.TW(TW)) u(.clk(clk), .rst(rst), .lut(lut[199:0]), .thr(thr[38:0]), .kick(kick), .kper(kper), .max_it(max_it), .ld_v(ev[e]), .ld_d(ed[e*DW +: DW]), .ld_tag(et_i[e*TW +: TW]), .ld_dir(dirs[e]), .ld_r(er[e]), .ld_new(en[e]),
      .rq_ok(ok[e]), .rq_fail(fail[e]), .tag(etag[e*TW +: TW]), .iter(eit[e*8 +: 8]), .rd_go(go[e]), .rd_raw(mgo[e]), .rd_adv(adv[e]), .rd_iss(iss[e]), .rd_last(lst[e]), .rd_d(qd[e*DW +: DW]), .ab_v(abv), .ab_tag(abt), .ab_hit(ehit[e]));
  end
  assign go = mgo | ogo; assign adv = madv | oadv;
  wire [NC-1:0] mrs, mrg; wire [TW-1:0] mtag; wire mok, h0, h1, ml, mhit, mra; wire [15:0] msl; wire [DW-1:0] md; wire [NC-1:0] mad;
  ms_eng #(.N(N), .NC(NC), .TW(TW)) u_ms(.clk(clk), .rst(rst), .et_en(et), .max_slots(max_slots), .rq(fail), .rq_tag(etag), .rq_go(mgo), .rq_adv(madv), .rq_iss(iss), .rq_d(qd),
    .rs(mrs), .tag(mtag), .ok(mok), .slots(msl), .rs_go(|mrg), .rs_adv(|mad), .rs_h0(h0), .rs_h1(h1), .rs_last(ml), .rs_d(md), .ab_v(abv), .ab_tag(abt), .ab_hit(mhit));
  always_ff @(posedge clk) begin abt <= ab_tag; abv <= ab_v & ~rst; ab_done <= abv & ~rst; ab_hit <= (|ehit) | mhit; end
  wire [NC-1:0] in1, busy_o, iv_o;
  for (genvar c = 0; c < NC; c++) begin : g_c
    localparam int M = (N-c+NC-1)/NC; // engines of this channel: c, c+NC, ...
    // ---- input: one register, then the engine chosen at the first beat of the frame (round robin among the free ones)
    logic iv, mid; logic [DW-1:0] id; logic [TW-1:0] itg; logic idr; logic [M-1:0] is, il; wire [M-1:0] r, fr; logic [M-1:0] pk; wire [M-1:0] sel = mid ? is : pk; logic [4:0] bc;
    wire take = iv & (|(sel & r)); assign s_r[c] = up & (~iv | take); assign in1[c] = take & ~mid; assign iv_o[c] = iv | mid;
    wire [2*M-1:0] fq = {fr, fr}; always_comb begin pk = '0; for (int i = M-1; i >= 0; i--) for (int k = 0; k < M; k++) if (il[k] && fq[k+1+i]) begin pk = '0; pk[(k+1+i)%M] = 1'b1; end end
    always_ff @(posedge clk) begin if (rst) begin iv <= 1'b0; mid <= 1'b0; bc <= '0; is <= '0; il <= M'(1); end
        else begin if (s_r[c]) iv <= s_v[c]; if (take) begin if (~mid) begin is <= pk; il <= pk; end mid <= bc != 5'(NBT-1); bc <= bc == 5'(NBT-1) ? 5'd0 : bc + 5'd1; end end
      if (s_v[c] & s_r[c]) begin id <= s_d[c*DW +: DW]; itg <= s_tag[c*TW +: TW]; idr <= s_dir[c]; end end
    // ---- output: one source at a time, credits for the FIFO of FD words; pp: word pipeline, a CL2 word enters at stage 1, a min-sum word at stage 0
    logic act, act_ms; logic [M-1:0] os, ol; logic [1:0] gap; logic [SD-1:0] sb; logic [2:0] cr; wire [M-1:0] rq, oi, lq; logic [M-1:0] ok_pk; wire pop, cl_i = |(oi & os) & act & ~act_ms, ms_i = act & act_ms & h1, adv_c = act & (cr < 3'(FD));
    wire can = ~act & (gap == 0), g_ms = can & mrs[c], g_ok = can & ~mrs[c] & (|rq);
    for (genvar k = 0; k < M; k++) begin : g_k localparam int E = c+k*NC; assign ev[E] = take & sel[k]; assign ed[E*DW +: DW] = id; assign et_i[E*TW +: TW] = itg; assign dirs[E] = idr; assign r[k] = er[E]; assign fr[k] = er[E] & en[E];
      assign rq[k] = ok[E]; assign ogo[E] = ok_pk[k] & g_ok; assign oadv[E] = act & ~act_ms & os[k] & (cr < 3'(FD)); assign oi[k] = iss[E]; assign lq[k] = lst[E]; end
    assign mrg[c] = g_ms; assign mad[c] = adv_c & act_ms; // the min-sum result goes first: it blocks the shared decoder
    wire [2*M-1:0] oq = {rq, rq}; always_comb begin ok_pk = '0; for (int i = M-1; i >= 0; i--) for (int k = 0; k < M; k++) if (ol[k] && oq[k+1+i]) begin ok_pk = '0; ok_pk[(k+1+i)%M] = 1'b1; end end
    logic [2:0] pv, pl; logic [2:0] pm; logic [M-1:0] ps [0:2]; logic [SD-1:0] pb [0:2]; wire end_i = cl_i ? |(lq & os) : ml; wire h0c = act & act_ms & h0;
    always_ff @(posedge clk) begin
      if (rst) begin act <= 1'b0; act_ms <= 1'b0; os <= '0; ol <= M'(1); gap <= '0; cr <= '0; pv <= '0; end
      else begin
        if (g_ms) begin act <= 1'b1; act_ms <= 1'b1; end else if (g_ok) begin act <= 1'b1; act_ms <= 1'b0; os <= ok_pk; ol <= ok_pk; end else if ((cl_i | ms_i) & end_i) begin act <= 1'b0; gap <= act_ms ? 2'd2 : 2'd0; end
        if (gap != 0) gap <= gap - 2'd1; cr <= cr + 3'(cl_i | h0c) - 3'(pop); pv <= {pv[1] , pv[0] | cl_i, ms_i};
      end
      if (g_ms) sb <= {mtag, mok, 1'b1, msl}; else if (g_ok) begin sb <= '0; for (int k = 0; k < M; k++) if (ok_pk[k]) sb <= {etag[(c+k*NC)*TW +: TW], 1'b1, 1'b0, 8'd0, eit[(c+k*NC)*8 +: 8]}; end
      pl <= {pl[1], cl_i ? end_i : pl[0], end_i}; pm <= {pm[1], cl_i ? 1'b0 : pm[0], 1'b1}; ps[0] <= '0; ps[1] <= cl_i ? os : ps[0]; ps[2] <= ps[1]; pb[0] <= sb; pb[1] <= cl_i ? sb : pb[0]; pb[2] <= pb[1];
    end
    logic [DW-1:0] wdt; always_comb begin wdt = md & {DW{pm[2]}}; for (int k = 0; k < M; k++) wdt |= qd[(c+k*NC)*DW +: DW] & {DW{ps[2][k]}}; end
    logic [1:0] wp, rp; logic [2:0] cnt; logic [DW+SD:0] ff [0:FD-1]; assign m_v[c] = up & (cnt != 0); assign pop = m_v[c] & m_r[c]; assign {m_tag[c*TW +: TW], m_ok[c], m_src[c], m_info[c*16 +: 16], m_last[c], m_d[c*DW +: DW]} = ff[rp];
    always_ff @(posedge clk) begin if (rst) begin wp <= '0; rp <= '0; cnt <= '0; end else begin wp <= wp + 2'(pv[2]); rp <= rp + 2'(pop); cnt <= cnt + 3'(pv[2]) - 3'(pop); end if (pv[2]) ff[wp] <= {pb[2], pl[2], wdt}; end
    assign busy_o[c] = act | (|pv) | (cnt != 0);
  end
  // ---- counters and idle (no frame anywhere)
  wire [NC-1:0] ogo_c [0:NC-1];
  logic [7:0] inf; logic [2:0] ni, no; always_comb begin ni = '0; no = '0; for (int c = 0; c < NC; c++) begin ni += 3'(in1[c]); no += 3'(mrg[c] | (|ogo_c[c])); end end
  for (genvar c = 0; c < NC; c++) begin : g_o wire [N-1:0] t; for (genvar e = 0; e < N; e++) begin : k assign t[e] = ogo[e] & ((e % NC) == c); end assign ogo_c[c] = NC'(|t); end
  assign idle = up & (inf == 0) & ~(|busy_o) & ~(|iv_o);
  always_ff @(posedge clk) if (rst) begin inf <= '0; c_in <= '0; c_cl2 <= '0; c_esc <= '0; c_msok <= '0; c_msbad <= '0; c_ab <= '0; end
    else begin inf <= inf + 8'(ni) - 8'(no) - 8'((|ehit) | mhit); c_in <= c_in + 32'(ni); c_cl2 <= c_cl2 + 32'(no) - 32'(|mrg); c_esc <= c_esc + 32'(|mgo); c_msok <= c_msok + 32'((|mrg) & mok); c_msbad <= c_msbad + 32'((|mrg) & ~mok); c_ab <= c_ab + 32'((|ehit) | mhit); end
endmodule
`default_nettype wire
