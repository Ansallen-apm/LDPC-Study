// Simulation wrappers that fix the parameters of the two tops (Verilator's -G does not work with --hierarchical).
module tb_uart(input wire clk, input wire rst, input wire rx, output wire tx, output wire running); e10_top_uart #(.NCORE(1), .DIV(4)) u(.*); endmodule
module tb_axil(input wire clk, input wire rst, input wire [17:0] s_axi_awaddr, input wire s_axi_awvalid, output wire s_axi_awready, input wire [31:0] s_axi_wdata, input wire [3:0] s_axi_wstrb, input wire s_axi_wvalid, output wire s_axi_wready,
  output wire [1:0] s_axi_bresp, output wire s_axi_bvalid, input wire s_axi_bready, input wire [17:0] s_axi_araddr, input wire s_axi_arvalid, output wire s_axi_arready, output wire [31:0] s_axi_rdata, output wire [1:0] s_axi_rresp, output wire s_axi_rvalid, input wire s_axi_rready, output wire [1:0] running);
  e10_top_axil #(.NCORE(2)) u(.*); endmodule
