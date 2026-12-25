#!/bin/bash
# dump.sh CONFIG WORKDIR : build the RTL with trace writers and record frames at three RBERs (seed 2100)
set -e; H=$(cd "$(dirname "$0")/.."; pwd); C=$1; B=$2; PY=${PY:-python3}; R=$(cd $H/../..; pwd); D=$B/dump/$C; mkdir -p $D
read K TAB QM QP NUM SM P Q M MIS < <(cd $H/scripts; $PY -c "
from units import CFG; c=CFG['$C']; p=c.get('PIPE',(0,0,0)); print(c['kind'],c['tab'],c.get('QM',0),c.get('QP',0),c.get('NUM',0),c.get('SM',0),*p,c.get('MIS',0))")
(cd $H/scripts; $PY gen_dump.py $C $B/gen $D/${K}_dump.svh)
if [ $K = ms ]; then export PARAMS="QM = $QM, QP = $QP, NUM = $NUM, SM = $SM, PIPE_P = $P, PIPE_Q = $Q, PIPE_M = $M" CF="-DPIPED=$((1+P+Q+M))"; else export PARAMS="NLUT = 5, NT = 3, WLAT = 1, CH = 32, MIS = $MIS"; fi
DUMPSVH=$D/${K}_dump.svh $H/scripts/build_sim.sh $K $B/gen/$TAB.svh $B/sim/$C +define+DUMP
CODE=$R/sim/codes/$([[ $TAB == orth* ]] && echo C4-orth || echo C4).txt; POOL=$R/experiments/e1-fast-bf/raw/pool_$(basename $CODE).bin
AMP=${AMP:-$([ $QM = 3 ] && echo 3 || echo 7)}
for r in ${RBERS:-0.002 0.004 0.006}; do mkdir -p $D/$r
  if [ $K = ms ]; then $B/sim/$C/obj/sim $CODE $POOL $r 2100 ${NF:-3} $AMP 0 $QM $QP $NUM $SM 0 0 1 +dump=$D/$r > $D/$r/frames.json
  else $B/sim/$C/obj/sim $CODE $POOL $r 2100 ${NF:-6} 30 $R/experiments/e1-fast-bf/luts/CL2.lut 0 0 1 +dump=$D/$r > $D/$r/frames.json; fi; cat $D/$r/frames.json; done
