#!/bin/bash
# run.sh verify CONFIG WORK OUT "rber:frames ..." [seed] : bit-exact check, one JSON line per point appended to OUT (plain build in WORK/sim/v_CONFIG)
# run.sh dump CONFIG WORK [NF] [SEED] [SUF]              : build with trace writers and record frames at RBERS (default three points)
set -e; ulimit -s unlimited; H=$(cd "$(dirname "$0")/.."; pwd); M=$1; C=$2; B=$3; PY=${PY:-python3}; cd $H/scripts; eval "$($PY units.py $C $B)"; export PARAMS THR REC CF OFFS
LUT=${LUT:-$H/../e1-fast-bf/luts/CL2.lut}
sim() { if [ $KIND = ms ]; then $1 $CODE $POOL $2 $3 $4 ${AMP:-7} $QM $QP 0 1 ${F0:-0} $5; else $1 $CODE $POOL $2 $3 $4 ${CAP:-30} $LUT ${F0:-0} 0 $5; fi; }
if [ $M = verify ]; then X=$B/sim/$C; [ -x $X/obj/sim ] || { X=$B/sim/v_$C; [ -n "$REUSE" ] || ./build_sim.sh $KIND $TABF $X >&2; } # an existing trace build is used
  for x in $5; do (sim $X/obj/sim ${x%:*} ${6:-2026} ${x#*:} - || true) | tr -d '\n' | sed "s/^{/{\"config\":\"$C\",/" | tee -a $4; echo | tee -a $4; done
else D=$B/dump/$C; X=$B/sim/$C; mkdir -p $D
  if [ -z "$REUSE" ]; then $PY gen_dump.py $C $B $D/${KIND}_dump.svh; DUMPSVH=$D/${KIND}_dump.svh ./build_sim.sh $KIND $TABF $X +define+DUMP; fi
  for r in ${RBERS:-0.002 0.004 0.006}; do L=$D/$r$6; mkdir -p $L; sim $X/obj/sim $r ${5:-2100} ${4:-3} "1 +dump=$L" > $L/frames.json; cat $L/frames.json; done; fi
