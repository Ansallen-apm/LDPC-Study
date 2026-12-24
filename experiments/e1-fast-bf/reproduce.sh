#!/bin/bash
# Rebuild, regression-check against the frozen simulator, rerun all points (resumable, ~1.5-2 h at 2 threads), regenerate tables.
# RETUNE=1 additionally shows how the final LUTs were polished (tuning seed 7; writes luts/*.lut, overwriting them).
set -e; cd "$(dirname "$0")"; mkdir -p raw; ./build.sh
T=$(mktemp -d); g++ -O3 -march=native -std=c++17 -pthread -w -o $T/orig ../../sim/ldpcsim.cpp
for o in "--dec nms --qm 4 --qp 6 --amp 7 --iters 20 --p 0.0075" "--dec pgdbf --pflip 0.9 --iters 100 --p 0.0055"; do
  a=$($T/orig sim --code ../../sim/codes/C4.txt $o --frames 2000 --errs 9999 --threads 2 | grep -o '"rber.*"it999":[0-9]*'); b=$(./fastbf sim --code ../../sim/codes/C4.txt $o --frames 2000 --errs 9999 --threads 2 | grep -o '"rber.*"it999":[0-9]*')
  [ "$a" = "$b" ] && echo "regression OK: $o" || { echo "MISMATCH: $a / $b"; exit 1; }; done; rm -r $T
if [ "$RETUNE" = 1 ]; then M="--tframes 1200 --resample 400"
  ./tune.sh CL2 luts/v1_c2n.lut 4 2 0.006 900 $M --tps 0.004,0.0055,0.006 --nochan 1; ./tune.sh CL1 luts/n1.lut 4 2 0.006 900 $M --tps 0.004,0.0055,0.006 --onebit 1
  ./tune.sh FL2 luts/f2.lut 146 0 0.006 500 $M --tps 0.004,0.005,0.0055; ./tune.sh FL1 luts/f1.lut 146 0 0.006 500 $M --tps 0.004,0.0045,0.005 --onebit 1
  ./tune.sh CL2S luts/start_soft3.lut 4 2 0 1500 --chan file --dmc ../../sim/channels/tlc_CSB_g_r3_0.0100.dmc --bfw 1,0 --nochan 1 --tframes 600 --resample 500; python3 tune_ms.py; fi
python3 run_all.py; python3 analyze.py > /dev/null; echo "see results.csv, raw/tables.md"
