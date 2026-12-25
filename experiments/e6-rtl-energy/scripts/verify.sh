#!/bin/bash
# verify.sh WORK FASTBF OUT : bit-exact check of the RTL at Z=256 (random codewords) against tb/refmodel.h, and of the reference against
# fastbf (E1) on the same seeds and frames. One JSON line per run.
set -e; H=$(cd "$(dirname "$0")/.."; pwd); R=$(cd $H/../..; pwd); B=$1; F=$2; O=$3; C=$R/sim/codes/C4.txt; P=$R/experiments/e1-fast-bf/raw/pool_C4.txt.bin; L=$R/experiments/e1-fast-bf/luts/CL2.lut; : > $O
[ -n "$REUSE" -a -x $B/sim/bf_v/obj/sim ] || $H/scripts/build_sim.sh bf $B/gen/C4_D4.svh $B/sim/bf_v >&2
[ -n "$REUSE" -a -x $B/sim/ms_v/obj/sim ] || PARAMS="" $H/scripts/build_sim.sh ms $B/gen/C4_D4.svh $B/sim/ms_v >&2
[ -s "$P" ] || { echo "no codeword pool $P" >&2; exit 1; }
for x in 0.002:300 0.004:300 0.006:300 0.0075:150; do p=${x%:*}; n=${x#*:}
  $B/sim/bf_v/obj/sim $C $P $p 2026 $n 30 $L 0 0 - >> $O
  $F sim --code $C --dec lut --lut $L --pc 4 --lat 2 --iters 30 --chan bsc --p $p --frames $n --errs 100000 --seed 2026 --threads 1 | sed 's/^/fastbf /' >> $O; done
for x in 0.002:60 0.004:100 0.006:60 0.0075:20; do p=${x%:*}; n=${x#*:}
  $B/sim/ms_v/obj/sim $C $P $p 2026 $n 7 0 4 6 12 1 0 0 - >> $O
  $F sim --code $C --dec nms --qm 4 --qp 6 --amp 7 --iters 20 --chan bsc --p $p --frames $n --errs 100000 --seed 2026 --threads 1 | sed 's/^/fastbf /' >> $O; done
