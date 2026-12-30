// Reset: rst_n is asserted asynchronously and released synchronously. The core uses synchronous active-high resets, so rst goes through two more plain
// flops (an asynchronous edge never reaches a data path flop) and is at least two cycles long even for a short rst_n pulse. up is low from the
// asynchronous edge on: it gates the handshake outputs, also while the clock is stopped. The clock must run for the core itself to be reset. Original work.
`default_nettype none
module rst_sync(input wire clk, input wire rst_n, output logic rst, output wire up);
  logic a0, a1, s0; // a0, a1: asynchronous clear
  always_ff @(posedge clk or negedge rst_n) if (!rst_n) begin a0 <= 1'b0; a1 <= 1'b0; end else begin a0 <= 1'b1; a1 <= a0; end
  always_ff @(posedge clk) begin s0 <= ~a1; rst <= s0; end
  logic u0; always_ff @(posedge clk or negedge rst_n) if (!rst_n) u0 <= 1'b0; else u0 <= ~rst & ~s0 & a1;
  assign up = u0;
endmodule
`default_nettype wire
