// Systematic encoder of P20z: 130 block columns (33,280 bits: 4096 data bytes and 64 bytes for CRC and metadata) in, 150 out, one column of 256 bits per cycle.
// p = B * s + Q * w with the syndrome s = H_u * u of the data, w = (sum of the 20 syndrome blocks) / (x+1); see gen_code.py. s is accumulated while the data
// passes through; then R coefficients of all 20 blocks are processed per cycle (Horner's rule, highest first): 256/R cycles; then 20 parity columns.
// A frame takes 150 + 256/R + 2 cycles; the input stalls while the parity is computed and sent. Original work.
`default_nettype none
module ldpc_enc #(parameter int R = 2, TW = 8)
  (input wire clk, input wire rst_n, input wire s_v, output wire s_r, input wire [255:0] s_d, input wire [TW-1:0] s_tag,
   output wire m_v, input wire m_r, output logic [255:0] m_d, output logic [TW-1:0] m_tag, output logic m_last);
`include "enc_pkg.svh"
  localparam int DV = 4, SW = 8, NK = Z/R; wire rst, up; rst_sync u_rst(.clk(clk), .rst_n(rst_n), .rst(rst), .up(up));
  typedef enum logic [1:0] {DATA, CALC, FL, PAR} st_t; st_t st; logic [7:0] n; logic [TW-1:0] tag;
  logic mv; assign m_v = mv & up; wire adv = ~mv | (m_r & up), in = s_v & s_r; assign s_r = up & (st == DATA) & adv;
  // ---- syndrome: edge i of the column goes through its own shifter: check z gets bit (z + shift) mod Z
  logic iv, ifst; logic [255:0] iq; logic [DV*SW-1:0] sh; logic [DV*MB-1:0] dst; logic [MB*Z-1:0] s;
  function automatic [KB*DV*SW-1:0] shtab(input integer d); integer c, r, i; begin shtab = '0; for (c = 0; c < KB; c = c+1) begin i = 0; for (r = 0; r < MB; r = r+1) if (ENC_SH[(r*KB+c)*16+15] == 1'b0) begin shtab[(c*DV+i)*SW +: SW] = ENC_SH[(r*KB+c)*16 +: SW]; i = i+1; end end end endfunction
  function automatic [KB*DV*5-1:0] dstab(input integer d); integer c, r, i; begin dstab = '0; for (c = 0; c < KB; c = c+1) begin i = 0; for (r = 0; r < MB; r = r+1) if (ENC_SH[(r*KB+c)*16+15] == 1'b0) begin dstab[(c*DV+i)*5 +: 5] = 5'(r); i = i+1; end end end endfunction
  localparam logic [KB*DV*SW-1:0] SHT = shtab(0); localparam logic [KB*DV*5-1:0] DST = dstab(0);
  wire [DV*Z-1:0] ro; for (genvar i = 0; i < DV; i++) begin : g_r rot #(.Z(Z), .B(1), .ORD(2)) u(.d(iq), .sh(sh[i*SW +: SW]), .q(ro[i*Z +: Z])); end
  logic [DV*SW-1:0] sh_n; logic [DV*MB-1:0] dst_n;
  for (genvar i = 0; i < DV; i++) begin : g_lk // table look-up, one column at a time
    wire [KB-1:0] hit [0:MB-1]; wire [SW-1:0] v [0:KB-1];
    for (genvar c = 0; c < KB; c++) begin : g_c localparam logic [4:0] D = DST[(c*DV+i)*5 +: 5]; localparam logic [SW-1:0] V = SHT[(c*DV+i)*SW +: SW]; wire me = n == 8'(c); assign v[c] = V & {SW{me}}; for (genvar r = 0; r < MB; r++) begin : g_h assign hit[r][c] = me & (D == 5'(r)); end end
    always_comb begin sh_n[i*SW +: SW] = '0; for (int c = 0; c < KB; c++) sh_n[i*SW +: SW] = sh_n[i*SW +: SW] | v[c]; end
    for (genvar r = 0; r < MB; r++) begin : g_d assign dst_n[i*MB+r] = |hit[r]; end
  end
  always_ff @(posedge clk) begin iv <= in & ~rst; ifst <= n == 0; if (in) begin iq <= s_d; sh <= sh_n; dst <= dst_n; end end
  // ---- parity accumulators
  logic [MB*Z-1:0] p, pn; logic w, wn; logic c1, cv; // w: running coefficient of (sum s)/(x+1), from the top: w_k = w_(k+1) ^ t_(k+1), w_255 = 0 (the sum of all coefficients of t is 0)
  wire [MB*R-1:0] top; for (genvar j = 0; j < MB; j++) begin : g_t assign top[j*R +: R] = s[j*Z+Z-R +: R]; end
  logic [R-1:0] t, wv; always_comb begin wn = w; for (int r = R-1; r >= 0; r--) begin t[r] = 1'b0; for (int j = 0; j < MB; j++) t[r] ^= top[j*R+r]; wv[r] = wn; wn = wn ^ t[r]; end end
  logic cv1; logic [MB*R-1:0] tq; logic [R-1:0] wq; always_ff @(posedge clk) begin cv1 <= cv & ~rst; if (cv) begin tq <= top; wq <= wv; end end // the coefficients are registered: high fan-out
  // pn = p * x^R + the selected constants, each times x^r (rotations of constants: only wires)
  function automatic [Z-1:0] rl(input [Z-1:0] v, input integer r); rl = r == 0 ? v : (v << r) | (v >> (Z-r)); endfunction
  for (genvar c = 0; c < MB; c++) begin : g_p wire [Z-1:0] a [0:R*(MB+1)-1];
    for (genvar r = 0; r < R; r++) begin : g_x
      for (genvar j = 0; j < MB; j++) begin : g_y localparam logic [Z-1:0] K = rl(ENC_B[(c*MB+j)*Z +: Z], r); assign a[r*(MB+1)+j] = K & {Z{tq[j*R+r]}}; end
      localparam logic [Z-1:0] KQ = rl(ENC_Q[c*Z +: Z], r); assign a[r*(MB+1)+MB] = KQ & {Z{wq[r]}}; end
    always_comb begin pn[c*Z +: Z] = {p[c*Z +: Z-R], p[c*Z+Z-R +: R]}; for (int i = 0; i < R*(MB+1); i++) pn[c*Z +: Z] = pn[c*Z +: Z] ^ a[i]; end end
  always_ff @(posedge clk) begin
    if (iv) for (int r = 0; r < MB; r++) begin logic [Z-1:0] d; d = '0; for (int i = 0; i < DV; i++) d ^= ro[i*Z +: Z] & {Z{dst[i*MB+r]}}; s[r*Z +: Z] <= (ifst ? '0 : s[r*Z +: Z]) ^ d; end
    else if (cv) for (int r = 0; r < MB; r++) s[r*Z +: Z] <= s[r*Z +: Z] << R;
    if (st == CALC && ~cv) w <= 1'b0; else if (cv) w <= wn;
    if (st == CALC && ~cv) p <= '0; else if (cv1) p <= pn; else if (st == PAR && adv) p <= p >> Z;
  end
  // ---- control and output register
  always_ff @(posedge clk) if (rst) begin st <= DATA; n <= '0; cv <= 1'b0; mv <= 1'b0; m_last <= 1'b0; tag <= '0; end
    else begin if (adv) mv <= in | (st == PAR); if (adv) m_last <= (st == PAR) & (n == 8'(MB-1));
      case (st)
        DATA: if (in) begin if (n == 0) tag <= s_tag; n <= n + 8'd1; if (n == 8'(KB-1)) begin n <= '0; st <= CALC; end end
        CALC: begin cv <= 1'b1; if (cv) begin n <= n + 8'd1; if (n == 8'(NK-1)) begin n <= '0; cv <= 1'b0; st <= FL; end end end // first cycle: last syndrome update
        FL: st <= PAR; // last parity update
        PAR: if (adv) begin n <= n + 8'd1; if (n == 8'(MB-1)) begin n <= '0; st <= DATA; end end
        default: st <= DATA; endcase end
  always_ff @(posedge clk) if (adv) begin if (st == PAR) begin m_d <= p[Z-1:0]; m_tag <= tag; end else if (in) begin m_d <= s_d; m_tag <= n == 0 ? s_tag : tag; end end
endmodule
`default_nettype wire
