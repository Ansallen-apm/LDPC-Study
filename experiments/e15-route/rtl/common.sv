// Shared building blocks. Original work for this study.
`default_nettype none
// Register bank with one clock gate per GRP bits. Under `SYNTH the gate is explicit (mapped to a library ICG);
// in RTL simulation it is an enabled flop, which is cycle-equivalent.
module regbank #(parameter int W = 32, GRP = 32)(input wire clk, input wire en, input wire [W-1:0] d, output logic [W-1:0] q);
`ifdef SYNTH
  for (genvar i = 0; i < W; i += GRP) begin : g
    localparam int N = (W-i < GRP) ? W-i : GRP;
    wire gck;
    clkgate u_cg(.CK(clk), .E(en), .GCK(gck));
    always_ff @(posedge gck) q[i +: N] <= d[i +: N];
  end
`else
  always_ff @(posedge clk) if (en) q <= d;
`endif
endmodule

// Cyclic shifter on Z positions of B bits: out[i] = in[(i+sh) mod Z]. Works for any Z. Fixed-Z logarithmic network.
// ORD (E8): 0 smallest shift first (E6), 1 largest shift first, 2 radix-4 one-hot stages, largest first; if log2(Z) is odd the last stage
// (shift by one position) is radix 2.
module rot #(parameter int Z = 256, B = 1, SW = $clog2(Z), ORD = 0)(input wire [Z*B-1:0] d, input wire [SW-1:0] sh, output wire [Z*B-1:0] q); /*verilator hier_block*/
  logic [Z*B-1:0] r, t;
  always_comb begin
    t = '0; r = d;
    if (ORD == 0) begin for (int k = 0; k < SW; k++) if (sh[k]) r = (r >> ((1 << k)*B)) | (r << ((Z - (1 << k))*B)); end
    else if (ORD == 1) begin for (int k = SW-1; k >= 0; k--) if (sh[k]) r = (r >> ((1 << k)*B)) | (r << ((Z - (1 << k))*B)); end
    else begin
      for (int k = SW/2-1; k >= 0; k--) begin
        t = '0; for (int j = 0; j < 4; j++) t |= ((r >> ((j << (2*k+SW%2))*B)) | (r << ((Z - (j << (2*k+SW%2)))*B))) & {(Z*B){sh[2*k+SW%2 +: 2] == 2'(j)}};
        r = t; end
      if (SW%2 != 0) r = (r & {(Z*B){~sh[0]}}) | (((r >> B) | (r << ((Z-1)*B))) & {(Z*B){sh[0]}});
    end
  end
  assign q = r;
endmodule

// One lane: one-hot AND-OR selection of N sources, cyclic shift, optional output register.
module rdlane #(parameter int Z = 256, B = 1, N = 6, REG = 1, SW = $clog2(Z), ORD = 0)
  (input wire clk, input wire en, input wire [N*Z*B-1:0] d, input wire [N-1:0] sel, input wire [SW-1:0] sh, output wire [Z*B-1:0] q); /*verilator hier_block*/
  logic [Z*B-1:0] m; wire [Z*B-1:0] r;
  always_comb begin m = '0; for (int n = 0; n < N; n++) m |= d[n*Z*B +: Z*B] & {(Z*B){sel[n]}}; end
  rot #(.Z(Z), .B(B), .ORD(ORD)) u_rot(.d(m), .sh(sh), .q(r));
  if (REG) begin : g_r regbank #(.W(Z*B)) u_q(.clk(clk), .en(en), .d(r), .q(q)); end
  else begin : g_c assign q = r; end
endmodule

// One flop as a library cell in synthesis, so that intentional copies are not merged.
`ifndef SYNTH
module dffone(input wire CK, input wire D, output logic Q); always_ff @(posedge CK) Q <= D; endmodule
// E14: flip-any gate of one write lane: OR of the eight slice flags, gates the latch enable and the destination selection. One hand-mapped copy per lane.
// sh/sho: the four low shift bits (last two shifter stages) are held at zero as well; the high bits would come too late and still change in every cycle.
module anygate #(parameter int N = 5)(input wire [7:0] af, input wire v, input wire [N-1:0] s, input wire [3:0] sh, output wire en, output wire [N-1:0] so, output wire [3:0] sho); assign en = v & (|af); assign so = s & {N{|af}}; assign sho = sh & {4{|af}}; endmodule
`endif

// Latches transparent while clk is low and en is set; en must settle in the high phase. In RTL simulation the held value is a flop, which is
// equivalent when outputs are sampled at the rising edge.
module latbank #(parameter int W = 256, GRP = 32)(input wire clk, input wire en, input wire [W-1:0] d, output wire [W-1:0] q);
`ifdef SYNTH
  for (genvar i = 0; i < W; i += GRP) begin : g
    localparam int N = (W-i < GRP) ? W-i : GRP; wire ck;
    latgate u_lg(.CK(clk), .E(en), .G(ck));
    for (genvar k = 0; k < N; k++) begin : b latcell u(.G(ck), .D(d[i+k]), .Q(q[i+k])); end
  end
`else
  logic [W-1:0] h; assign q = en ? d : h; always_ff @(posedge clk) if (en) h <= d;
`endif
endmodule
`default_nettype wire
// Table look-up with a one-hot index: AND-OR. Original work.
`default_nettype none
module rom1h #(parameter int N = 4, W = 8, parameter logic [N*W-1:0] T = '0)(input wire [N-1:0] h, output wire [W-1:0] q);
  for (genvar b = 0; b < W; b++) begin : g wire [N-1:0] t; for (genvar i = 0; i < N; i++) begin : k assign t[i] = h[i] & T[i*W+b]; end assign q[b] = |t; end
endmodule
`default_nettype wire
