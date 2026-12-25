// Provenance: experiments/e9b-dse-hw/rtl/common.sv, modules regbank and latbank, unchanged (latbank is only elaborated if LATCH=1, which E10 never sets).
`default_nettype none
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
