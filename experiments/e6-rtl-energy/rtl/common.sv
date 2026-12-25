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
module rot #(parameter int Z = 256, B = 1, SW = $clog2(Z))(input wire [Z*B-1:0] d, input wire [SW-1:0] sh, output wire [Z*B-1:0] q); /*verilator hier_block*/
  logic [Z*B-1:0] r;
  always_comb begin
    r = d;
    for (int k = 0; k < SW; k++) if (sh[k]) r = (r >> ((1 << k)*B)) | (r << ((Z - (1 << k))*B));
  end
  assign q = r;
endmodule

// One lane: one-hot AND-OR selection of N sources, cyclic shift, optional output register.
module rdlane #(parameter int Z = 256, B = 1, N = 6, REG = 1, SW = $clog2(Z))
  (input wire clk, input wire en, input wire [N*Z*B-1:0] d, input wire [N-1:0] sel, input wire [SW-1:0] sh, output wire [Z*B-1:0] q); /*verilator hier_block*/
  logic [Z*B-1:0] m; wire [Z*B-1:0] r;
  always_comb begin m = '0; for (int n = 0; n < N; n++) m |= d[n*Z*B +: Z*B] & {(Z*B){sel[n]}}; end
  rot #(.Z(Z), .B(B)) u_rot(.d(m), .sh(sh), .q(r));
  if (REG) begin : g_r regbank #(.W(Z*B)) u_q(.clk(clk), .en(en), .d(r), .q(q)); end
  else begin : g_c assign q = r; end
endmodule
`default_nettype wire
