#!/bin/bash
# verify.sh CONFIG WORK OUT "rber:frames ..." [seed] : RTL (trace build of dump.sh, or a plain build) against tb/refmodel.h on random codewords,
# all posterior bits and the stop slot; then the frozen simulator on the same seed and frames. Appends one JSON line per run to OUT.
set -e; H=$(cd "$(dirname "$0")/.."; pwd); R=$(cd $H/../..; pwd); C=$1; B=$2; O=$3; PTS=$4; SD=${5:-2026}; PY=${PY:-python3}
eval "$(cd $H/scripts; $PY params.py $C)"; export PARAMS THR REC CF="-DPIPED=$DEPTH"; K=$([[ $TAB == orth* ]] && echo C4-orth || echo C4)
CODE=$R/sim/codes/$K.txt; P=$R/experiments/e1-fast-bf/raw/pool_$K.txt.bin; [ -s "$P" ] || { echo "no codeword pool" >&2; exit 1; }
[ -x $B/sim/$C/obj/sim ] || $H/scripts/build_sim.sh ms $B/gen/$TAB.svh $B/sim/$C >&2
if [ -n "$THR" ]; then S="--qm 8 --llrmax 7 --thr 1,3,4,5,6,7,11 --rec 0,1,2,3,3,4,5,8"; else S="--qm 4 --num $NUM"; fi
for x in $PTS; do p=${x%:*}; n=${x#*:}
  (echo -n "{\"config\":\"$C\",\"rtl\":"; $B/sim/$C/obj/sim $CODE $P $p $SD $n 7 0 $QM $QP $NUM $SM 0 0 - || true) | tr -d '\n' > $B/v_$C.tmp
  (cat $B/v_$C.tmp; echo -n ",\"ldpcsim\":"; $R/sim/ldpcsim sim --code $CODE --dec nms $S --qp 6 --amp 7 --iters 20 --chan bsc --p $p --frames $n --errs 1000000 --seed $SD --threads 1 | tr -d '\n'; echo "}") | tee -a $O | cut -c1-700; done
