#!/bin/bash
# dump.sh CONFIG WORKDIR : build the min-sum RTL with trace writers and record frames (default: three RBERs, 3 frames, seed 2100 as in E6)
# SEED, NF, RBERS, OUTC (name of the trace set) can be overridden; REUSE=1 keeps an existing build.
set -e; H=$(cd "$(dirname "$0")/.."; pwd); C=$1; B=$2; PY=${PY:-python3}; R=$(cd $H/../..; pwd); D=$B/dump/${OUTC:-$C}; mkdir -p $D
eval "$(cd $H/scripts; $PY params.py $C)"; export PARAMS THR REC CF="-DPIPED=$DEPTH"
if [ -z "$REUSE" -o ! -x $B/sim/$C/obj/sim ]; then (cd $H/scripts; $PY gen_dump.py $C $B/gen $D/ms_dump.svh); DUMPSVH=$D/ms_dump.svh $H/scripts/build_sim.sh ms $B/gen/$TAB.svh $B/sim/$C +define+DUMP; fi
CODE=$R/sim/codes/$([[ $TAB == orth* ]] && echo C4-orth || echo C4).txt; POOL=$R/experiments/e1-fast-bf/raw/pool_$(basename $CODE).bin
for r in ${RBERS:-0.002 0.004 0.006}; do L=$r$SUF; mkdir -p $D/$L # SUF: label suffix for another seed
  $B/sim/$C/obj/sim $CODE $POOL $r ${SEED:-2100} ${NF:-3} ${AMP:-7} 0 $QM $QP $NUM $SM 0 0 1 +dump=$D/$L > $D/$L/frames.json; cat $D/$L/frames.json; done
