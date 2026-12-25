// One test core: generator segments, frame buffers, decoder, statistics, capture memory. Original work of this study.
// Register map (32-bit words): see README section "Registers" in HANDOFF.md.
`default_nettype none
`include "e10_tab.svh"
module e10_core #(parameter int CORE = 0, CAPW = 9, FAULT = 1)
  (input wire clk, input wire rst, input wire [9:0] addr, input wire we, input wire [31:0] wd, input wire re, output logic [31:0] rd, output logic running); // rd valid 3 cycles after re
  // ---- registers
  logic [127:0] key; logic [40:0] base, nfr; logic [31:0] twc, twe; logic [4:0] lst, lwk; logic [7:0] mxi; logic [15:0] inj, capth; logic hof, go, rst_s;
  logic wq; logic [9:0] aq; logic [31:0] dq; wire cw = wq & (aq[9:8] == 0), qw = wq & (aq[9] == 1);
  always_ff @(posedge clk) begin wq <= we & ~rst; aq <= addr; dq <= wd; go <= 0; rst_s <= rst;
    if (rst) begin twc <= 0; twe <= 0; lst <= 5'd7; lwk <= 5'd2; mxi <= 8'd20; inj <= 0; capth <= 16'hffff; hof <= 1; base <= 0; nfr <= 0; end
    else if (cw) case (aq[7:0])
      8'h00: begin go <= dq[0]; hof <= dq[1]; if (dq[2]) rst_s <= 1; end
      8'h01: key[31:0] <= dq; 8'h02: key[63:32] <= dq; 8'h03: key[95:64] <= dq; 8'h04: key[127:96] <= dq;
      8'h05: base[31:0] <= dq; 8'h06: base[40:32] <= dq[8:0]; 8'h07: nfr[31:0] <= dq; 8'h08: nfr[40:32] <= dq[8:0];
      8'h09: twc <= dq; 8'h0a: twe <= dq; 8'h0b: {mxi, lwk, lst} <= {dq[23:16], dq[12:8], dq[4:0]}; 8'h0c: inj <= dq[15:0]; 8'h0d: capth <= dq[15:0];
      default: ; endcase end
  // ---- run control
  logic start; wire [27*32-1:0] rk; wire kd; logic arm; logic [40:0] left; wire idle; wire [46:0] f0 = {6'(CORE), base}; logic r_v, r_ok; logic [46:0] r_fr; logic [15:0] r_slots, r_res, r_w; logic [2:0] kq;
  always_ff @(posedge clk) begin start <= go & ~running; if (rst_s) begin running <= 0; left <= 0; end else if (go & ~running) begin running <= nfr != 0; left <= nfr; end
    else if (r_v & running) begin left <= left - 1; if (left == 1) running <= 0; end end
  e10_keys u_k(.clk(clk), .rst(rst_s), .start(start), .key(key), .rk(rk), .done(kd));
  logic [5:0] kdq; always_ff @(posedge clk) if (rst_s | start) kdq <= 0; else kdq <= {kdq[4:0], kd}; // start clears old segments before keys_ok rises
  // ---- generator and frame buffers
  wire [SEG*(BB+1)-1:0] wc; wire [BB:0] rc, lp; logic [SEG-1:0] av; logic avail; wire [BB+2+LF-1:0] fra; wire [NL*ZF*3-1:0] fq; wire [SEG*NBUF*14-1:0] sw; logic [15:0] wsum; logic hold;
  for (genvar s = 0; s < SEG; s++) begin : g_s
    localparam int KB = (NL-s+SEG-1)/SEG; wire [KB-1:0] bwe; wire [BB+2+LF-1:0] bwa; wire [ZF*3-1:0] bwd;
    localparam RA = {"rom", 8'("0"+s), "_a.hex"}, RB = {"rom", 8'("0"+s), "_b.hex"};
    e10_seg #(.S(s), .SEG(SEG), .NL(NL), .Z(Z), .FO(FO), .NBUF(NBUF), .VAL(T_VALID), .ROMA(RA), .ROMB(RB)) u(.clk(clk), .rst(rst_s), .start(start), .keys_ok(kdq[5]), .rk(rk), .twc(twc), .twe(twe), .qwe(qw), .qwa(aq[8:0]), .qwd(dq), .f0(f0), .nf(nfr),
      .rcount(rc), .wcount(wc[s*(BB+1) +: BB+1]), .bwe(bwe), .bwa(bwa), .bwd(bwd), .weight(sw[s*NBUF*14 +: NBUF*14]));
    for (genvar k = 0; k < KB; k++) begin : b
      e10_fbuf #(.ZF(ZF), .AW(BB+2+LF)) f(.clk(clk), .we(bwe[k]), .wa(bwa), .wd(bwd), .ra(fra), .q(fq[(s+k*SEG)*ZF*3 +: ZF*3])); end
    // a frame counts as available a few cycles after its last word, so that memory and weights have settled; cleared at once when claimed (lp moves)
    always_ff @(posedge clk) begin av[s] <= wc[s*(BB+1) +: BB+1] != lp; end
  end
  logic [BB:0] lq; logic [2:0] stab;
  always_ff @(posedge clk) begin lq <= lp; if (rst_s | start | lp != lq | ~(&av)) stab <= 0; else if (stab != 7) stab <= stab + 1; avail <= (stab == 7) & (lp == lq); end
  logic [15:0] ws; always_comb begin ws = '0; for (int s = 0; s < SEG; s++) ws += 16'(sw[(s*NBUF + 32'(lp[BB-1:0]))*14 +: 14]); end always_ff @(posedge clk) wsum <= ws;
  // ---- decoder
  e10_dec #(.FAULT(FAULT)) u_d(.clk(clk), .rst(rst_s), .start(start), .f0(f0), .lstrong(lst), .lweak(lwk), .max_it(mxi), .inj(inj), .fb_ra(fra), .fb_q(fq), .rcount(rc), .lptr(lp), .avail(avail & ~start), .w_in(wsum), .hold(hold),
    .r_v(r_v), .r_ok(r_ok), .r_fr(r_fr), .r_slots(r_slots), .r_res(r_res), .r_w(r_w), .idle(idle));
  // ---- statistics: all counters 64 bits (no overflow at any reachable rate), saturating lost counter
  logic [63:0] nf_c, c_det, c_det0, c_und, c_slots, c_w, c_w2, sig, lost; logic v1, v2; logic ok1, z1; logic [15:0] s1, w1, rs1; logic [46:0] f1; logic [31:0] sq; logic [63:0] sx, sy; logic [15:0] w2; logic [15:0] s2;
  logic [7:0] itq; logic [15:0] acc; // iteration bin: ceil(slots/NS)
  wire [63:0] s_in = {rs1, f1[15:0], w1, s1} ^ {17'd0, f1[46:16], 16'(ok1)}; wire [63:0] sa = s_in ^ (s_in << 13), sb = sa ^ (sa >> 7), scx = sb ^ (sb << 17);
  always_ff @(posedge clk) begin
    v1 <= r_v & ~rst_s; ok1 <= r_ok; z1 <= r_res == 0; s1 <= r_slots; w1 <= r_w; rs1 <= r_res; f1 <= r_fr; v2 <= v1; sq <= w1 * w1; sx <= scx; w2 <= w1; s2 <= s1;
    if (rst_s | start) begin nf_c <= 0; c_det <= 0; c_det0 <= 0; c_und <= 0; c_slots <= 0; c_w <= 0; c_w2 <= 0; sig <= 0; end
    else begin if (v1) begin nf_c <= nf_c + 1; c_det <= c_det + 64'(!ok1 && !z1); c_det0 <= c_det0 + 64'(!ok1 && z1); c_und <= c_und + 64'(ok1 && !z1); end
      if (v2) begin c_slots <= c_slots + 64'(s2); c_w <= c_w + 64'(w2); c_w2 <= c_w2 + 64'(sq); sig <= sig + sx; end end end
  // histogram: 32 bins of 48 bits, bin = ceil(slots/NS), 31 = more; the decoder delivers at most one result per FO cycles, so for FO = 1 results
  // can be back to back and the bins are plain registers written in one cycle
  logic [47:0] hist [0:31]; logic [4:0] hb; logic v3;
  always_ff @(posedge clk) begin v3 <= v1; hb <= (32'(s1) > 30*NS) ? 5'd31 : 5'((32'(s1) + NS-1) / NS); if (rst_s | start) for (int i = 0; i < 32; i++) hist[i] <= 0; else if (v3) hist[hb] <= hist[hb] + 1; end
  // ---- capture: failures, and successes slower than capth layers. 128-bit records, read by the host in order; never overwritten, excess is counted.
  (* ram_style = "block" *) logic [127:0] cap [0:(1<<CAPW)-1]; logic [127:0] cq; logic [CAPW:0] cwp, crp; wire cfull = (cwp - crp) == (CAPW+1)'(1 << CAPW); wire cne = (~ok1 | ~z1 | s1 > capth); wire pop = cw & (aq[7:0] == 8'h0e);
  always_ff @(posedge clk) begin if (v1 & cne & ~cfull) cap[cwp[CAPW-1:0]] <= {15'd0, ok1, s1, rs1, w1, 17'd0, f1}; cq <= cap[crp[CAPW-1:0]];
    if (rst_s | start) begin cwp <= 0; crp <= 0; lost <= 0; end else begin cwp <= cwp + (CAPW+1)'(v1 && cne && !cfull); lost <= lost + 64'(v1 & cne & cfull); crp <= crp + (CAPW+1)'(pop & (cwp != crp)); end
    hold <= hof & ((cwp - crp) > (CAPW+1)'((1 << CAPW) - CX - 4)); end // stop claiming frames while every frame in flight still fits
  // ---- read side. Writing 1 to 0x0f copies the 64-bit counters into shadow registers, so that a running core can be read consistently.
  logic [9*64-1:0] sh; logic [31:0] r1, r2; logic [9:0] a1;
  always_ff @(posedge clk) begin
    if (cw & (aq[7:0] == 8'h0f)) sh <= {lost, sig, c_w2, c_w, c_slots, c_und, c_det0, c_det, nf_c};
    a1 <= addr;
    if (a1[7:0] == 8'h00) r1 <= {16'(cwp - crp), 12'd0, hold, 1'b0, hof, running};
    else if (a1[7:0] == 8'h10) r1 <= 32'h45313000 | 32'(CORE); else if (a1[7:0] == 8'h11) r1 <= {8'(NL), 8'(NS), 8'(FO), 8'(CX)}; else if (a1[7:0] == 8'h12) r1 <= {16'(NB*Z), 8'(SEG), 8'(CAPW)};
    else if (a1[7:2] == 6'h05) r1 <= cq[a1[1:0]*32 +: 32];                                                   // 14-17
    else if (a1[7:0] >= 8'h20 && a1[7:0] < 8'h32) r1 <= sh[(a1[7:0]-8'h20)*32 +: 32];                       // 20-31
    else if (a1[7:6] == 2'b01) r1 <= a1[0] ? {16'd0, hist[a1[5:1]][47:32]} : hist[a1[5:1]][31:0];           // 40-7f
    else r1 <= 0;
    r2 <= r1; rd <= r2; end
endmodule
`default_nettype wire
