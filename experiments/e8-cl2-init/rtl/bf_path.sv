// Timing check only: register-to-register paths that cross the sampled units. Not part of the decoder.
`default_nettype none
// write path: flip register -> shifter (-> latch) -> layer selection and merge -> syndrome register. One lane is real, the others are inputs.
module path_wr #(parameter int Z = 256, N = 7, LATCH = 0, DMX = 0, ISO = 0, ORD = 0, OM = 0, GS = 15952, SW = $clog2(Z))
  (input wire clk, input wire clr, input wire [Z-1:0] d, input wire [SW-1:0] sh, input wire [N-1:0] sel, input wire en, input wire sen, input wire iso, input wire [(N-1)*Z-1:0] fo, output wire [Z-1:0] q, output wire nz);
  logic [Z-1:0] fr; logic [SW-1:0] sr; logic [N-1:0] sl; logic [(N-1)*Z-1:0] fq; logic er, ser, cr, ir; wire [Z-1:0] l;
  always_ff @(posedge clk) begin fr <= d; sr <= sh; sl <= sel; fq <= fo; er <= en; ser <= sen; cr <= clr; ir <= iso; end
  if (LATCH) begin : g_l bf_flane #(.Z(Z), .N(1), .DMX(DMX), .ORD(ORD)) u(.clk(clk), .en(er), .d(fr), .sh(sr), .sel(sl[0]), .q(l)); end
  else begin : g_n rot #(.Z(Z), .B(1), .ORD(ORD)) u(.d(fr), .sh(sr), .q(l)); end
  bf_synd #(.Z(Z), .N(N), .ISO(ISO), .NOSEL(DMX ? 8'd1 : 8'd0), .OM(OM), .GS(GS)) s(.clk(clk), .clr(cr), .en(ser), .iso(ir), .sel(sl), .f({fq, l}), .q(q), .nz(nz));
endmodule
// read path: syndrome register (-> isolation) -> layer selection -> shifter -> lane register
module path_rd #(parameter int Z = 256, N = 7, ISO = 0, ORD = 0, SW = $clog2(Z))
  (input wire clk, input wire [N*Z-1:0] s, input wire iso, input wire en, input wire [N-1:0] sel, input wire [SW-1:0] sh, output wire [Z-1:0] q);
  logic [N*Z-1:0] sr; logic ir, er; logic [N-1:0] sl; logic [SW-1:0] hr;
  always_ff @(posedge clk) begin sr <= s; ir <= iso; er <= en; sl <= sel; hr <= sh; end
  rdlane #(.Z(Z), .B(1), .N(N), .REG(1), .ORD(ORD)) u(.clk(clk), .en(er), .d(ISO != 0 ? sr & {(N*Z){ir}} : sr), .sel(sl), .sh(hr), .q(q));
endmodule
// glitch check: one syndrome layer together with all write lanes that serve it, driven from the flip and shift registers. FIX: lane without shifter.
module path_sy #(parameter int Z = 256, N = 7, FIX = 0, LATCH = 0, DMX = 0, ISO = 0, ORD = 0, OM = 0, GS = 0, SW = $clog2(Z))
  (input wire clk, input wire clr, input wire en, input wire iso, input wire [N-1:0] sel, input wire [N-1:0] len, input wire [N*Z-1:0] d, input wire [N*SW-1:0] sh, output wire [Z-1:0] q, output wire nz);
  wire [N*Z-1:0] f;
  for (genvar n = 0; n < N; n++) begin : l
    if ((FIX >> n) & 1) begin : x assign f[n*Z +: Z] = d[n*Z +: Z]; end
    else if (LATCH != 0) begin : t bf_flane #(.Z(Z), .N(1), .DMX(DMX), .ORD(ORD)) u(.clk(clk), .en(len[n]), .d(d[n*Z +: Z]), .sh(sh[n*SW +: SW]), .sel(sel[n]), .q(f[n*Z +: Z])); end
    else begin : r rot #(.Z(Z), .B(1), .ORD(ORD)) u(.d(d[n*Z +: Z]), .sh(sh[n*SW +: SW]), .q(f[n*Z +: Z])); end
  end
  bf_synd #(.Z(Z), .N(N), .ISO(ISO), .NOSEL(DMX != 0 ? ~8'(FIX) : 8'd0), .OM(OM), .GS(GS)) s(.clk(clk), .clr(clr), .en(en), .iso(iso), .sel(sel), .f(f), .q(q), .nz(nz));
endmodule
`default_nettype wire
