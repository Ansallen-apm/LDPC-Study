#!/bin/bash
# verify.sh WORK OUT CONFIG... : bit-exact check at Z=256 with random codewords against the E6 reference model on the original code
set -e; H=$(cd "$(dirname "$0")/.."; pwd); R=$(cd $H/../..; pwd); B=$1; O=$2; shift 2; PY=${PY:-python3}; cd $H/scripts
for c in "$@"; do TAB=$($PY -c "from units import CFG; print(CFG['$c']['tab'])"); export PARAMS=$($PY -c "from units import *; print(params(CFG['$c']))"); unset OFFS; [ $TAB = C4_z ] && export OFFS=$B/gen/offs.txt
  ./build_sim.sh bf $B/gen/$TAB.svh $B/sim/v_$c >&2
  for x in ${PTS:-0.002:300 0.004:300 0.006:300 0.0075:150}; do
    $B/sim/v_$c/obj/sim $R/sim/codes/C4.txt $R/experiments/e1-fast-bf/raw/pool_C4.txt.bin ${x%:*} ${SEED:-2026} ${x#*:} 30 $R/experiments/e1-fast-bf/luts/CL2.lut 0 0 - | sed "s/^{/{\"config\":\"$c\",/" | tee -a $O; done; done
