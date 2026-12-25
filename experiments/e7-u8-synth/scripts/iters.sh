#!/bin/bash
# iters.sh OUT : mean iterations of a7 and u8 with the frozen simulator, and layers until the hard decision is a codeword (ideal per-layer
# stop, the E1 tool with --layerstat). Seed 3107, not used elsewhere. 1 thread.
R=$(cd "$(dirname "$0")/../../.."; pwd); O=$1; : > $O; N=${N:-20000}; NL=${NL:-4000}
U="--qm 8 --llrmax 7 --thr 1,3,4,5,6,7,11 --rec 0,1,2,3,3,4,5,8"
for K in C4 C4-orth; do for p in 0.002 0.004 0.006 0.007; do for d in u8 a7; do [ $d = u8 ] && o="$U" || o="--qm 4 --num 12"
  X="sim --code $R/sim/codes/$K.txt --dec nms $o --qp 6 --amp 7 --iters 20 --chan bsc --p $p --errs 1000000 --seed 3107 --threads 1"
  echo "{\"code\":\"$K\",\"dec\":\"$d\",\"sim\":\"ldpcsim\",\"r\":$($R/sim/ldpcsim $X --frames $N)}" >> $O
  [ $K = C4 ] && { echo "{\"code\":\"$K\",\"dec\":\"$d\",\"sim\":\"fastbf\",\"r\":$($R/experiments/e1-fast-bf/fastbf $X --frames $NL --layerstat 1)}" >> $O
  echo "{\"code\":\"$K\",\"dec\":\"$d\",\"sim\":\"fastbf_nolayer\",\"r\":$($R/experiments/e1-fast-bf/fastbf $X --frames $NL)}" >> $O; }
done; done; done
