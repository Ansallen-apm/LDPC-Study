#!/usr/bin/env python3
"""gen_dump.py CONFIG GENDIR OUT.svh: RTL include that writes one text line per clock and sampled unit: phase, then inputs and outputs in hex.
Values are sampled at the clock edge, before the flops update. phase: 1 decoding, 2 loading (CL2: initial syndrome pass)."""
import sys; from units import *
c = CFG[sys.argv[1]]; U, j = units(c['kind'], f"{sys.argv[2]}/{c['tab']}.svh", c)
st = '|start' if c.get('WP') else ''  # the pipelined weight unit already sees the start cycle
ph = "(busy ? 2'd1 : ld ? 2'd2 : 2'd0)" if c['kind'] == 'ms' else f"(run ? 2'd1 : (clr|ld|ld2|v3{st}) ? 2'd2 : 2'd0)"
with open(sys.argv[3], 'w') as f:
    f.write("string dd; initial if (!$value$plusargs(\"dump=%s\", dd)) dd = \".\";\n")
    for n, u in U.items():
        wr = ''; al = ''
        for x, w, e in u['inp']+u['out']:  # one hex token per port; $fwrite takes at most 8192 bits, so wide ports are printed in pieces
            cut = [0] + list(range(4096, w, 4096)) + [w]; al += f"wire [{w-1}:0] tr_{n}_{x} = {e};\n"
            wr += ' $fwrite(fd, " ");'.replace('fd', f'fd_{n}') + ' '.join(f' $fwrite(fd_{n}, "%h", tr_{n}_{x}[{h-1}:{l}]);' for l, h in reversed(list(zip(cut, cut[1:]))))
        f.write(f"int fd_{n}; initial fd_{n} = 0;\n{al}always @(posedge clk) if (dump & ({ph} != 0)) begin if (fd_{n} == 0) fd_{n} = $fopen({{dd, \"/{n}.txt\"}}, \"w\"); $fwrite(fd_{n}, \"%0d\", {ph});{wr} $fwrite(fd_{n}, \"\\n\"); end\n")
