// The shared min-sum decoder with its frame control: takes the channel bits of a frame CL2 could not solve out of that CL2 engine (round robin), which is
// free again as soon as they are read, decodes, and holds the hard decisions until an output channel fetches them. Original work.
// Load: one 2048-bit word every two cycles = two min-sum beats of 1024 bits. Read-out: the same, a word is never split.
`default_nettype none
module ms_eng #(parameter int N = 6, NC = 2, TW = 8, DW = 2048, NBT = 19)
  (input wire clk, input wire rst, input wire et_en, input wire [15:0] max_slots,
   input wire [N-1:0] rq, input wire [N*TW-1:0] rq_tag, output wire [N-1:0] rq_go, output wire [N-1:0] rq_adv, input wire [N-1:0] rq_iss, input wire [N*DW-1:0] rq_d,
   output wire [NC-1:0] rs, output logic [TW-1:0] tag, output wire ok, output wire [15:0] slots, input wire rs_go, input wire rs_adv, output wire rs_h0, output wire rs_h1, output wire rs_last, output wire [DW-1:0] rs_d, // word valid three cycles after rs_h1
   input wire ab_v, input wire [TW-1:0] ab_tag, output wire ab_hit);
  localparam int HW = DW/2;
  typedef enum logic [2:0] {IDLE, LD, GO, RUN, RES, RD} st_t; st_t st; logic [N-1:0] e, last; logic [4:0] w; logic h, ph; wire busy; logic [NC-1:0] ch;
  // round robin: first request after the last one served
  wire [2*N-1:0] dq = {rq, rq}; logic [N-1:0] pick; always_comb begin pick = '0; for (int i = N-1; i >= 0; i--) for (int k = 0; k < N; k++) if (last[k] && dq[k+1+i]) begin pick = '0; pick[(k+1+i)%N] = 1'b1; end end
  assign rq_go = pick & {N{st == IDLE}}; assign rq_adv = e & {N{(st == LD) & ~ph}}; // a read every second cycle
  // pipeline: issue -> (d1) -> engine register valid (d2: low half) -> (d3: high half); mq -> ms_top
  logic d1, d2, d3; logic [4:0] wd; logic [HW-1:0] mq, mn; logic mv; logic [7:0] mg; wire ld_end = mv & (mg == 8'(2*NBT-1));
  always_comb begin mn = '0; for (int i = 0; i < N; i++) mn |= (d2 ? rq_d[i*DW +: HW] : rq_d[i*DW+HW +: HW]) & {HW{e[i]}}; end
  always_ff @(posedge clk) if (d2 | d3) mq <= mn;
  assign ab_hit = ab_v & (ab_tag == tag) & (st == GO || st == RUN || st == RES);
  assign rs = ch & {NC{(st == RES) & ~ab_hit}}; assign rs_h0 = (st == RD) & ~h & rs_adv; assign rs_h1 = (st == RD) & h; assign rs_last = w == 5'(NBT-1);
  wire rst_c = rst | ab_hit; wire [N-1:0] rq_iss_g = rq_iss & e & {N{st == LD}};
  always_ff @(posedge clk) if (rst) begin st <= IDLE; e <= '0; last <= N'(1); w <= '0; h <= 1'b0; ph <= 1'b0; d1 <= 1'b0; d2 <= 1'b0; d3 <= 1'b0; wd <= '0; mv <= 1'b0; mg <= '0; tag <= '0; ch <= '0; end
    else begin
      ph <= (st == LD) & ~ph; d1 <= |rq_iss_g; d2 <= d1; d3 <= d2; mv <= d2 | d3; if (d2 | d3) mg <= {2'd0, wd, d3}; if (d3) wd <= wd + 5'd1;
      if (ab_hit) st <= IDLE;
      else case (st)
        IDLE: begin wd <= '0; if (|rq) begin e <= pick; last <= pick; st <= LD; for (int i = 0; i < N; i++) if (pick[i]) begin tag <= rq_tag[i*TW +: TW]; for (int c = 0; c < NC; c++) ch[c] <= (i % NC) == c; end end end
        LD: if (ld_end) st <= GO;
        GO: st <= RUN;
        RUN: if (~busy) st <= RES;
        RES: if (rs_go) begin st <= RD; w <= '0; h <= 1'b0; end
        RD: if (rs_h0) h <= 1'b1; else if (rs_h1) begin h <= 1'b0; w <= w + 5'd1; if (rs_last) st <= IDLE; end
        default: st <= IDLE;
      endcase
    end
  wire [HW-1:0] rd; logic [HW-1:0] lo; logic r1, r2, r3; always_ff @(posedge clk) begin r1 <= rs_h0 & ~rst; r2 <= r1 & ~rst; r3 <= r2 & ~rst; if (r3) lo <= rd; end assign rs_d = {rd, lo};
  ms_top u(.clk(clk), .rst(rst_c), .ld_s(mv), .ld_m(mv), .ld_g(mg), .ld_w(1'b0), .ld_d(mq), .start(st == GO), .et_en(et_en), .max_slots(max_slots), .busy(busy), .slots(slots), .ok(ok),
    .rd_v(rs_h0 | rs_h1), .rd_g({2'd0, w, h}), .rd_d(rd));
endmodule
`default_nettype wire
