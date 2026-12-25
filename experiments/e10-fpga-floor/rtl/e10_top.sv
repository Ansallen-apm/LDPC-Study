// Board-independent tops: NCORE test cores behind one register bus, driven by a UART (e10_top_uart) or an AXI4-Lite slave (e10_top_axil).
// Bus address (words): {core[5:0], reg[9:0]}. Core number NCORE-1 or less; other addresses read 0. No vendor IP: the board file must supply clk
// (one clock for everything), a synchronous reset and pins. Original work of this study.
`default_nettype none
module e10_cores #(parameter int NCORE = 1, C0 = 0)(input wire clk, input wire rst, input wire [15:0] addr, input wire we, input wire [31:0] wd, input wire re, output logic [31:0] rd, output logic rv, output logic [NCORE-1:0] running);
  // two register stages each way, so that cores can sit in different SLRs; read data valid 8 cycles after re
  logic [31:0] rdq [0:NCORE-1]; logic [5:0] sel; logic [7:0] rp;
  for (genvar i = 0; i < NCORE; i++) begin : c
    logic [9:0] a0, a1; logic w0, w1, rs0, rs1, run; logic [31:0] d0, d1; wire [31:0] q;
    always_ff @(posedge clk) begin a0 <= addr[9:0]; w0 <= we && (addr[15:10] == 6'(i)); d0 <= wd; a1 <= a0; w1 <= w0; d1 <= d0; rs0 <= rst; rs1 <= rs0; rdq[i] <= q; running[i] <= run; end
    e10_core #(.CORE(C0+i)) u(.clk(clk), .rst(rs1), .addr(a1), .we(w1), .wd(d1), .re(1'b0), .rd(q), .running(run));
  end
  logic [31:0] m; always_comb begin m = '0; for (int i = 0; i < NCORE; i++) m |= rdq[i] & {32{sel == 6'(i)}}; end
  always_ff @(posedge clk) begin if (re) sel <= addr[15:10]; rp <= {rp[6:0], re & ~rst}; rd <= m; rv <= rp[7]; end // addr must be held until rv
endmodule

// UART, 8N1. Commands: 'W' a1 a0 d3 d2 d1 d0 (no answer); 'R' a1 a0 -> d3 d2 d1 d0; any other first byte is ignored and answered with '?'.
// A partial command is dropped after 2^20 clocks without a byte.
module e10_top_uart #(parameter int NCORE = 1, DIV = 1736)(input wire clk, input wire rst, input wire rx, output wire tx, output wire [NCORE-1:0] running); // DIV = f_clk / baud
  logic [2:0] rs; always_ff @(posedge clk) rs <= {rs[1:0], rx};
  logic [15:0] rc; logic [3:0] rb; logic [7:0] rsh; logic rdy, ract;
  always_ff @(posedge clk) if (rst) begin ract <= 0; rdy <= 0; end
    else begin rdy <= 0;
      if (!ract) begin if (!rs[2]) begin ract <= 1; rc <= 16'(DIV/2); rb <= 0; end end
      else if (rc != 0) rc <= rc - 1;
      else begin rc <= 16'(DIV-1); rb <= rb + 1; if (rb == 0) begin if (rs[2]) ract <= 0; end else if (rb <= 8) rsh <= {rs[2], rsh[7:1]}; else begin ract <= 0; rdy <= rs[2]; end end end
  logic [55:0] cmd; logic [2:0] n; logic [20:0] to; logic we, re, bad; logic [15:0] addr; logic [31:0] wd; wire [31:0] rd; wire rv; logic [39:0] txs; logic [5:0] txn; logic [15:0] tc;
  wire [55:0] nc = {cmd[47:0], rsh}; wire isw = (n == 6) && (cmd[47:40] == "W"), isr = (n == 2) && (cmd[15:8] == "R");
  always_ff @(posedge clk) if (rst) begin n <= 0; we <= 0; re <= 0; bad <= 0; to <= 0; end
    else begin we <= 0; re <= 0; bad <= 0; to <= (rdy || n == 0) ? 21'd0 : to + 1; if (to[20]) n <= 0;
      if (rdy) begin cmd <= nc;
        if (n == 0) begin if (rsh == "W" || rsh == "R") n <= 1; else bad <= 1; end
        else if (isw) begin addr <= nc[47:32]; wd <= nc[31:0]; we <= 1; n <= 0; end else if (isr) begin addr <= nc[15:0]; re <= 1; n <= 0; end else n <= n + 1; end end
  e10_cores #(.NCORE(NCORE)) u(.clk(clk), .rst(rst), .addr(addr), .we(we), .wd(wd), .re(re), .rd(rd), .rv(rv), .running(running));
  // transmitter: up to 4 bytes, each as start, 8 data, stop
  assign tx = txn == 0 ? 1'b1 : txs[0];
  always_ff @(posedge clk) if (rst) begin txn <= 0; tc <= 0; end
    else if (rv) begin txs <= {1'b1, rd[7:0], 1'b0, 1'b1, rd[15:8], 1'b0, 1'b1, rd[23:16], 1'b0, 1'b1, rd[31:24], 1'b0}; txn <= 40; tc <= 16'(DIV-1); end
    else if (bad && txn == 0) begin txs <= {30'h3fffffff, 1'b1, 8'h3f, 1'b0}; txn <= 10; tc <= 16'(DIV-1); end
    else if (txn != 0) begin if (tc != 0) tc <= tc - 1; else begin tc <= 16'(DIV-1); txs <= {1'b1, txs[39:1]}; txn <= txn - 1; end end
endmodule

// AXI4-Lite slave, 32-bit data, byte address = 4*word address, one transaction at a time, WSTRB ignored (full words only), always OKAY.
module e10_top_axil #(parameter int NCORE = 1)(input wire clk, input wire rst,
  input wire [17:0] s_axi_awaddr, input wire s_axi_awvalid, output wire s_axi_awready, input wire [31:0] s_axi_wdata, input wire [3:0] s_axi_wstrb, input wire s_axi_wvalid, output wire s_axi_wready,
  output wire [1:0] s_axi_bresp, output logic s_axi_bvalid, input wire s_axi_bready, input wire [17:0] s_axi_araddr, input wire s_axi_arvalid, output wire s_axi_arready,
  output logic [31:0] s_axi_rdata, output wire [1:0] s_axi_rresp, output logic s_axi_rvalid, input wire s_axi_rready, output wire [NCORE-1:0] running);
  logic we, re, busy; logic [15:0] addr; logic [31:0] wd; wire [31:0] rd; wire rv; assign s_axi_bresp = 0; assign s_axi_rresp = 0;
  wire wgo = s_axi_awvalid & s_axi_wvalid & ~s_axi_bvalid & ~busy, rgo = s_axi_arvalid & ~s_axi_rvalid & ~busy & ~wgo; // both write channels are taken together
  assign s_axi_awready = wgo; assign s_axi_wready = wgo; assign s_axi_arready = rgo;
  always_ff @(posedge clk) if (rst) begin we <= 0; re <= 0; busy <= 0; s_axi_bvalid <= 0; s_axi_rvalid <= 0; end
    else begin we <= wgo; re <= rgo; if (wgo) begin addr <= s_axi_awaddr[17:2]; wd <= s_axi_wdata; s_axi_bvalid <= 1; end else if (s_axi_bready) s_axi_bvalid <= 0;
      if (rgo) begin addr <= s_axi_araddr[17:2]; busy <= 1; end if (rv) begin s_axi_rdata <= rd; s_axi_rvalid <= 1; busy <= 0; end else if (s_axi_rready) s_axi_rvalid <= 0; end
  e10_cores #(.NCORE(NCORE)) u(.clk(clk), .rst(rst), .addr(addr), .we(we), .wd(wd), .re(re), .rd(rd), .rv(rv), .running(running));
endmodule
`default_nettype wire
