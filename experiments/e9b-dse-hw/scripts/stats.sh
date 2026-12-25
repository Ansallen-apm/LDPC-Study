#!/bin/bash
# stats.sh WORK LUT8 : per-frame iteration statistics from the reference models (seed 3301, not used elsewhere). 1 thread.
W=$1; L8=$2; R=$(cd "$(dirname "$0")/../../.."; pwd); O=$W/stats; mkdir -p $O; P=$R/experiments/e1-fast-bf/raw; L=${LUT4:-$R/experiments/e1-fast-bf/luts/CL2.lut}; L2=${LUT2:-$L}; S=${SEED:-3301}
for x in 0.002:4000 0.004:4000 0.006:8000 0.008:4000; do r=${x%:*}; n=${x#*:}
  $W/cascade9 $R/sim/codes/C4.txt $P/pool_C4.txt.bin $([ $r = 0.008 ] && echo - || echo $L) 4 $r $S $n 20 1 1 > $O/C4_pc4_$r.csv
  L4=$([ $r = 0.008 ] && echo - || echo $L); $W/cascade9 $R/sim/codes/C4-orth.txt $P/pool_C4-orth.txt.bin $L4 4 $r $S $n 20 1 1 > $O/C4o_pc4_$r.csv
  $W/cascade9 $R/experiments/e9b-dse-hw/codes/P20.txt $W/raw/pool_P20.txt.bin $L4 4 $r $S $n 20 1 1 > $O/P20_pc4_$r.csv
  [ $r = 0.008 ] || { $W/cascade9 $R/sim/codes/C4.txt $P/pool_C4.txt.bin $L2 2 $r $S $n 20 0 1 > $O/C4_pc2_$r.csv; $W/cascade9 $R/sim/codes/C4.txt $P/pool_C4.txt.bin $L8 8 $r $S $n 20 0 1 > $O/C4_pc8_$r.csv; $W/cascade9 $R/sim/codes/C4-orth.txt $P/pool_C4-orth.txt.bin $L8 8 $r $S $n 20 0 1 > $O/C4o_pc8_$r.csv; }
done; echo STATSEND
