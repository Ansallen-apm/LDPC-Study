#!/bin/bash
# stats12.sh NEWLUT : per-frame statistics of the reference models for the system model (seed 3301, the frames of E9b) -> $E12W/stats
cd "$(dirname "$0")"; W=${E12W:-/tmp/claude-0/s/274633766428/scratchpad/e12}; E=$(cd ../../e9b-dse-hw; pwd); O=$W/stats; mkdir -p $O; P=$E/codes/P20.txt; L=$W/raw/pool_P20.txt.bin
go() { [ -s $O/$1.csv ] || { shift 0; f=$1; shift; $W/bin/cascade9 $P $L "$@" > $O/$f.tmp && mv $O/$f.tmp $O/$f.csv; }; }
for x in 0.001:4000 0.002:4000 0.004:4000 0.005:4000 0.006:8000 0.007:4000 0.008:4000 0.009:2000 0.01:2000; do r=${x%:*}; n=${x#*:}
  go old_$r $E/CL2_pc8.lut 8 $r 3301 $n 20 0 1; go new_$r $1 8 $r 3301 $n 20 0 1; go ms_$r - 4 $r 3301 $n 20 1 1; done; echo STATSEND
