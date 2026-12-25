#!/bin/bash
# gen_all.sh WORK : schedule and wiring tables for C4 and C4-orth at update latencies 1..4, and a Z=32 version of C4 for quick tests (needs numpy; set PY)
set -e; H=$(cd "$(dirname "$0")/.."; pwd); R=$(cd $H/../..; pwd); G=$1/gen; PY=${PY:-python3}; mkdir -p $G
for D in 4 3 2 1; do $PY $H/scripts/gen_pkg.py $R/sim/codes/C4.txt $G/C4_D$D.svh --D $D; $PY $H/scripts/gen_pkg.py $R/sim/codes/C4-orth.txt $G/orth_D$D.svh --D $D; done
$PY $H/scripts/gen_pkg.py $R/sim/codes/C4.txt $G/C4_Z32.svh --D 4 --Z 32
