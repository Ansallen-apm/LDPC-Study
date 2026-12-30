// One CL2 decoder with its frame control: load, start, hold the result until it is fetched, frame abort. The next frame may be loaded while the
// result of the previous one is still being read, one beat behind the read-out. Original work.
// Load beats go directly to the core: last beat, two idle cycles, start (the syndrome of the last beat is registered two cycles later).
`default_nettype none
module cl2_eng #(parameter int TW = 8, DW = 2048, NBT = 19)
  (input wire clk, input wire rst, input wire [199:0] lut, input wire [38:0] thr, input wire [7:0] kick, input wire [7:0] kper, input wire [7:0] max_it,
   input wire ld_v, input wire [DW-1:0] ld_d, input wire [TW-1:0] ld_tag, input wire ld_dir, output wire ld_r, output wire ld_new, // ld_v only if ld_r; ld_new: next beat starts a frame
   output wire rq_ok, output wire rq_fail, output logic [TW-1:0] tag, output wire [7:0] iter, // result waiting: decoded / for the min-sum decoder
   input wire rd_go, input wire rd_raw, input wire rd_adv, output wire rd_iss, output wire rd_last, output wire [DW-1:0] rd_d, // rd_go: fetch the result; a beat is read when rd_adv, data two cycles after rd_iss
   input wire ab_v, input wire [TW-1:0] ab_tag, output wire ab_hit);
  typedef enum logic [2:0] {CLR, AV, W1, W2, GO, RUN, RES} st_t; st_t st; logic [4:0] g, rc; logic dir, bad, ra, raw; wire busy, ok; wire [15:0] gr_nc;
  assign ab_hit = ab_v & (ab_tag == tag) & (st == W1 || st == W2 || st == GO || st == RUN || st == RES);
  assign ld_r = (st == AV) & (~ra | (rc > g)); assign ld_new = g == 0;
  assign rq_ok = (st == RES) & ~bad & ~ab_hit; assign rq_fail = (st == RES) & bad & ~ab_hit;
  assign rd_iss = ra & rd_adv; assign rd_last = rc == 5'(NBT-1);
  always_ff @(posedge clk) if (rst) begin st <= CLR; g <= '0; rc <= '0; ra <= 1'b0; raw <= 1'b0; dir <= 1'b0; bad <= 1'b0; tag <= '0; end
    else begin
      if (rd_iss) begin rc <= rc + 5'd1; if (rd_last) ra <= 1'b0; end
      if (ab_hit) st <= CLR;
      else case (st)
        CLR: begin st <= AV; g <= '0; end
        AV: if (ld_v) begin if (ld_new) begin tag <= ld_tag; dir <= ld_dir; end if (g == 5'(NBT-1)) begin g <= '0; st <= W1; end else g <= g + 5'd1; end
        W1: st <= W2;
        W2: begin st <= dir ? RES : GO; bad <= 1'b1; end
        GO: st <= RUN;
        RUN: if (~busy) begin st <= RES; bad <= ~ok; end
        RES: if (rd_go) begin st <= CLR; ra <= 1'b1; rc <= '0; raw <= rd_raw; end
        default: st <= CLR;
      endcase
    end
  bf_top u(.clk(clk), .rst(rst | ab_hit), .lut(lut), .thr(thr), .kick(kick), .kper(kper), .clr(st == CLR), .ld(ld_v), .ld_g({3'd0, g}), .ld_d(ld_d), .start(st == GO), .max_it(max_it),
    .busy(busy), .ok(ok), .iter(iter), .groups(gr_nc), .rd_v(rd_iss), .rd_g({3'd0, rc}), .rd_raw(raw), .rd_d(rd_d));
endmodule
`default_nettype wire
