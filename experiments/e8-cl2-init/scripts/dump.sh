#!/bin/bash
# dump.sh CONFIG WORKDIR : build the RTL with trace writers and record frames at three RBERs (seed 2100, as in E6)
set -e; H=$(cd "$(dirname "$0")/.."; pwd); C=$1; B=$2; PY=${PY:-python3}; R=$(cd $H/../..; pwd); D=$B/dump/$C; mkdir -p $D; cd $H/scripts
TAB=$($PY -c "from units import CFG; print(CFG['$C']['tab'])"); export PARAMS=$($PY -c "from units import *; print(params(CFG['$C']))"); [ $TAB = C4_z ] && export OFFS=$B/gen/offs.txt
$PY gen_dump.py $C $B/gen $D/bf_dump.svh; DUMPSVH=$D/bf_dump.svh ./build_sim.sh bf $B/gen/$TAB.svh $B/sim/$C +define+DUMP
for r in ${RBERS:-0.002 0.004 0.006}; do mkdir -p $D/$r
  $B/sim/$C/obj/sim $R/sim/codes/C4.txt $R/experiments/e1-fast-bf/raw/pool_C4.txt.bin $r ${SEED:-2100} ${NF:-6} 30 $R/experiments/e1-fast-bf/luts/CL2.lut 0 0 1 +dump=$D/$r | tee $D/$r/frames.json; done
