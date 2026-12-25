#!/usr/bin/env python3
"""synstat.py NAME=DIR:F ... > results/synth.json : totals of the whole hierarchy from yosys stat (stat.txt of synth.sh). LUT sites of memories: RAM64M8 and
RAM32M16 take 8 LUTs. lc = yosys "Estimated number of LCs" (LUT cells after pairing small ones into dual-output LUTs), luts = LUT1..LUT6 cells."""
import sys, re, json
out = {}
for a in sys.argv[1:]:
    n, x = a.split('=', 1) if a.count('=') == 1 else a.rsplit('=', 1); d, F = x.rsplit(':', 1); t = open(d+'/stat.txt').read(); t = t[t.rindex('design hierarchy'):]; g = lambda k: sum(int(v) for v in re.findall(r'^\s+%s\s+(\d+)' % k, t, re.M))
    out[n] = dict(F=int(F), luts=sum(g(f'LUT{i}') for i in range(1, 7)), lc=int(re.search(r'LCs:\s+(\d+)', t)[1]), lutram=8*(g('RAM32M16')+g('RAM64M8'))+4*(g('RAM32M')+g('RAM64M')), srl=g('SRL16E')+g('SRLC32E'), ff=g('FDRE')+g('FDSE')+g('FDCE')+g('FDPE'), bram=g('RAMB36E2')+g('RAMB18E2')/2, dsp=g('DSP48E2'), carry4=g('CARRY4'))
json.dump(out, sys.stdout, indent=1)
