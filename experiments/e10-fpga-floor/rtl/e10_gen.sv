// Channel generator. Original work of this study.
// Random numbers: Speck64/128 in counter mode, block = {frame[46:0], segment[2:0], draw[13:0]}, key = 128-bit run key. Every draw of every frame is
// therefore a different cipher input under one key; nothing is carried over from frame to frame, and any frame can be regenerated on its own.
// Errors: the gap to the next event is geometric, by inverse CDF: G = #{k in 1..255 : u < Q[k]}, Q[k] = round(2^32 (1-p)^k); u < Q[256] means
// "no event in the next 256 positions" (then redraw: the geometric distribution has no memory). p = probability of an event = not (correct, strong).
// Event type from the other 32 bits v: v < TWC weak correct, v < TWE weak wrong, else strong wrong. Hard reads: TWC = TWE = 0, p = RBER.
`default_nettype none
module e10_speck(input wire clk, input wire [63:0] pt, input wire [27*32-1:0] rk, output wire [63:0] ct); // latency 27, one block per cycle
  (* shreg_extract = "no" *) logic [31:0] x [0:27], y [0:27];
  assign ct = {x[27], y[27]};
  always_comb begin x[0] = pt[63:32]; y[0] = pt[31:0]; end
  for (genvar i = 0; i < 27; i++) begin : r
    wire [31:0] a = ({x[i][7:0], x[i][31:8]} + y[i]) ^ rk[i*32 +: 32];
    always_ff @(posedge clk) begin x[i+1] <= a; y[i+1] <= {y[i][28:0], y[i][31:29]} ^ a; end
  end
endmodule

// Key schedule, one round key per cycle after start; done when all 27 are ready.
module e10_keys(input wire clk, input wire rst, input wire start, input wire [127:0] key, output logic [27*32-1:0] rk, output logic done);
  logic [31:0] k, l0, l1, l2; logic [5:0] i; wire [31:0] nl = (k + {l0[7:0], l0[31:8]}) ^ 32'(i);
  always_ff @(posedge clk) if (rst) begin done <= 0; i <= 27; end
    else if (start) begin k <= key[31:0]; l0 <= key[63:32]; l1 <= key[95:64]; l2 <= key[127:96]; i <= 0; done <= 0; end
    else if (i < 27) begin rk <= {k, rk[27*32-1:32]}; k <= {k[28:0], k[31:29]} ^ nl; l0 <= l1; l1 <= l2; l2 <= nl; i <= i + 1; done <= (i == 26); end
endmodule

// 8-stage pipelined binary search in Q[1..256]. Table level j holds Q[(2i+1)*2^(7-j)], i < 2^j. gap = result, none = (u < Q[256]). Latency 9.
module e10_gap(input wire clk, input wire [31:0] u, input wire we, input wire [8:0] wa, input wire [31:0] wd, output logic [7:0] gap, output logic none);
  logic [31:0] ud [0:8]; logic [7:0] g [0:8]; logic nn [0:8]; logic [31:0] q256;
  always_comb begin ud[0] = u; g[0] = '0; nn[0] = 1'b0; end
  always_ff @(posedge clk) if (we && wa == 9'd256) q256 <= wd;
  for (genvar j = 0; j < 8; j++) begin : s
    (* ram_style = "distributed" *) logic [31:0] m [0:(1<<j)-1]; logic [31:0] t; logic [31:0] u1; logic [7:0] g1; logic n1;
    wire [7:0] a = g[j] >> (8-j);
    always_ff @(posedge clk) if (we && !wa[8] && wa[7-j:0] == 8'(1 << (7-j))) m[8'(wa[7:0] >> (8-j))] <= wd;
    assign t = m[a];
    always_ff @(posedge clk) begin ud[j+1] <= ud[j]; g[j+1] <= g[j] | (8'(ud[j] < t) << (7-j)); nn[j+1] <= (j == 0) ? (ud[0] < q256) : nn[j]; end
  end
  always_ff @(posedge clk) begin gap <= g[8]; none <= nn[8]; end
endmodule

// One generator segment: serves the banks S, S+SEG, ... (KB of them), 4 columns each, order: column-in-bank outer, bank inner, bit z inner.
// Writes {weak, error, x} folds to the frame buffer. Unused (padding) columns are generated and discarded.
module e10_seg #(parameter int S = 0, SEG = 4, NL = 38, Z = 256, FO = 4, NBUF = 2, KB = (NL-S+SEG-1)/SEG, parameter [4*NL-1:0] VAL = '1, parameter ROMA = "rom0_a.hex", ROMB = "rom0_b.hex",
    parameter int ZF = Z/FO, LF = FO > 1 ? $clog2(FO) : 1, BB = $clog2(NBUF))
  (input wire clk, input wire rst, input wire start, input wire keys_ok, input wire [27*32-1:0] rk, input wire [31:0] twc, input wire [31:0] twe,
   input wire qwe, input wire [8:0] qwa, input wire [31:0] qwd, input wire [46:0] f0, input wire [40:0] nf,
   input wire [BB:0] rcount, output logic [BB:0] wcount,                      // frames read / written, modulo 2*NBUF
   output logic [KB-1:0] bwe, output logic [BB+2+LF-1:0] bwa, output logic [ZF*3-1:0] bwd, output wire [NBUF*14-1:0] weight);
  localparam int LAT = 27 + 9, NC = 4*KB;
  wire [NC-1:0] vld; for (genvar g = 0; g < 4; g++) for (genvar k = 0; k < KB; k++) begin : vv assign vld[g*KB+k] = VAL[(S+k*SEG)*4+g]; end // VAL: [bank][column-in-bank] is a real column
  // ---- issue: one draw per cycle while credits last
  logic act, ep; logic [46:0] fi; logic [13:0] dr; logic [6:0] cred; wire pop; wire iss = act & keys_ok & (cred != 0); logic fdone; logic [40:0] left;
  wire [63:0] ct; logic [LAT-1:0] v, e; wire [7:0] gap; wire none; logic [63:0] pt;
  always_ff @(posedge clk) if (rst) begin act <= 0; ep <= 0; cred <= 7'd64; v <= '0; end
    else begin
      v <= {v[LAT-2:0], iss}; e <= {e[LAT-2:0], ep}; cred <= cred - 7'(iss) + 7'(pop);
      if (start) begin act <= nf != 0; fi <= f0; dr <= '0; left <= nf; end
      else if (fdone) begin act <= left != 1; fi <= fi + 1; dr <= '0; ep <= ~ep; left <= left - 1; end
      else if (iss) dr <= dr + 1;
    end
  // the block is registered once, so the cipher sees v delayed by one: total latency LAT+1
  always_ff @(posedge clk) pt <= {fi, 3'(S), dr};
  e10_speck u_sp(.clk(clk), .pt(pt), .rk(rk), .ct(ct));
  e10_gap u_g(.clk(clk), .u(ct[63:32]), .we(qwe), .wa(qwa), .wd(qwd), .gap(gap), .none(none));
  logic [1:0] ty [0:8]; always_ff @(posedge clk) begin ty[0] <= {ct[31:0] < twc, ct[31:0] < twe}; for (int i = 1; i < 9; i++) ty[i] <= ty[i-1]; end // {weak and correct, weak}
  logic vq, eq; always_ff @(posedge clk) begin vq <= v[LAT-1] & ~rst; eq <= e[LAT-1]; end
  // ---- FIFO of draws
  (* ram_style = "distributed" *) logic [11:0] ff [0:63]; logic [6:0] wp, rp; wire ne = wp != rp; wire [11:0] h = ff[rp[5:0]]; wire hs = h[11] != ep;
  always_ff @(posedge clk) begin if (vq) ff[wp[5:0]] <= {eq, ty[8], none, gap}; if (rst) begin wp <= '0; rp <= '0; end else begin wp <= wp + 7'(vq); rp <= rp + 7'(pop); end end
  // ---- place events. pos: next free position in the column being filled
  logic [255:0] me, mw, oe, ow; logic [7:0] pos; logic [5:0] cl, ocl; logic ov, olast; wire otake; logic [5:0] cwsel, ocw;
  wire [8:0] t = {1'b0, pos} + (h[8] ? 9'd256 : {1'b0, h[7:0]}); wire cdone = t[8] | (t[7:0] == 8'hff); wire canc = ~ov | otake;
  wire use_h = ne & ~hs & act & (~cdone | canc); assign pop = (ne & (hs | ~act)) | use_h; wire lastc = (32'(cl) == NC-1);
  wire [255:0] bitm = h[8] ? '0 : (256'b1 << t[7:0]); wire [255:0] be = h[10] ? '0 : bitm, bw = h[9] ? bitm : '0;
  assign fdone = use_h & cdone & lastc;
  always_ff @(posedge clk) if (rst | start) begin me <= '0; mw <= '0; pos <= '0; cl <= '0; ov <= 0; cwsel <= f0[5:0]; end
    else begin
      if (otake) ov <= 0;
      if (use_h) begin
        pos <= h[8] ? pos : t[7:0] + 8'd1;
        if (cdone) begin
          oe <= t[8] ? me : me | be; ow <= t[8] ? mw : mw | bw; ov <= 1; ocl <= cl; olast <= lastc; ocw <= cwsel;
          me <= (t[8] & ~lastc) ? be : '0; mw <= (t[8] & ~lastc) ? bw : '0; cl <= lastc ? '0 : cl + 1; if (lastc) begin pos <= '0; cwsel <= cwsel + 1; end
        end else begin me <= me | be; mw <= mw | bw; end
      end
    end
  // ---- serialise into folds, add the codeword, write the frame buffer
  logic [LF-1:0] fo; logic [BB:0] wst; wire room = (BB+1)'(wst - rcount) != (BB+1)'(NBUF); wire go = ov & room; wire lf = (32'(fo) == FO-1); assign otake = go & lf;
  (* ram_style = "block" *) logic [ZF-1:0] ra [0:8*NC*FO-1]; (* ram_style = "block" *) logic [ZF-1:0] rb [0:8*NC*FO-1];
  initial begin $readmemh(ROMA, ra); $readmemh(ROMB, rb); end
  wire [12:0] off = 13'(32'(ocl)*FO + 32'(fo)); logic [ZF-1:0] qa, qb, e1, w1; logic g1, last1; logic [KB-1:0] we1; logic [BB+2+LF-1:0] a1; logic val1; logic [BB:0] b1;
  logic [ZF-1:0] ef, wf; always_comb for (int i = 0; i < ZF; i++) begin ef[i] = oe[i*FO + 32'(fo)]; wf[i] = ow[i*FO + 32'(fo)]; end
  logic [1:0] gc; logic [KB-1:0] ks; // column-in-bank counter and one-hot bank of the column being written
  always_ff @(posedge clk) begin
    qa <= ra[13'(32'(ocw[2:0])*NC*FO) + off]; qb <= rb[13'(32'(ocw[5:3])*NC*FO) + off]; e1 <= ef; w1 <= wf; val1 <= vld[ocl]; a1 <= {wst[BB-1:0], gc, fo}; b1 <= wst;
    if (rst | start) begin fo <= '0; g1 <= 0; gc <= '0; ks <= KB'(1); wst <= '0; wcount <= '0; bwe <= '0; last1 <= 0; end
    else begin
      g1 <= go; we1 <= ks; last1 <= go & lf & olast; if (go) fo <= lf ? '0 : fo + 1'b1;
      if (go & lf) begin ks <= {ks[KB-2:0], ks[KB-1]}; if (ks[KB-1]) gc <= gc + 1; if (olast) wst <= wst + 1; end
      bwe <= we1 & {KB{g1}}; bwd <= {w1, e1, qa ^ qb}; bwa <= a1; if (last1) wcount <= b1 + 1'b1;
    end
  end
  // channel error count per buffer (real columns only)
  logic [8:0] p1; logic [BB:0] pb; logic clr; logic [13:0] w [0:NBUF-1];
  always_comb begin p1 = '0; for (int i = 0; i < ZF; i++) p1 += 9'(e1[i]); end
  logic [8:0] pr; logic pl;
  always_ff @(posedge clk) begin pr <= p1 & {9{val1 & g1}}; pb <= b1; pl <= last1;
    if (rst | start) begin for (int i = 0; i < NBUF; i++) w[i] <= '0; clr <= 1; end
    else begin clr <= pl | (clr & ~(|bwe)); if (|bwe) w[pb[BB-1:0]] <= (clr ? 14'd0 : w[pb[BB-1:0]]) + 14'(pr); end end
  for (genvar i = 0; i < NBUF; i++) begin : o assign weight[i*14 +: 14] = w[i]; end
endmodule
`default_nettype wire
