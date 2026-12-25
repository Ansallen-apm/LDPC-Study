#!/bin/bash
# reproduce.sh WORK : the order in which the results of E9b were made. WORK needs the tools and libraries of E6-E8 (dl/, mamba/, vroot/, lib/asap7,
# vcdcount) and PY, ORFS, VROOT in the environment. About 5-10 minutes per configuration and thread.
set -e; W=$1; H=$(cd "$(dirname "$0")/.."; pwd); cd $H; E1=$H/../e1-fast-bf
g++ -O3 -march=native -std=c++17 -w -Itb -o $W/cascade9 tb/cascade9.cpp
( mkdir -p $W/raw; cd $W; $E1/fastbf sim --code $H/codes/P20.txt --dec lut --lut $E1/luts/CL2.lut --pc 4 --lat 2 --iters 20 --chan bsc --p 0.004 --frames 200 --errs 1000 --seed 3108 --threads 1 ) # codeword pool of P20
export POOL_P20=$W/raw/pool_P20.txt.bin
go() { RBERS="${2//,/ }" scripts/run.sh dump $1 $W $3; $PY scripts/flow.py asap7 $1 $W --rber $2; $PY scripts/time9.py $W $1 >> $W/time9.jsonl; scripts/run.sh verify $1 $W $W/v/verify.jsonl "$4" 2027; }
V="0.002:12 0.004:12 0.0085:12"; T=0.002,0.004,0.006
go m0 $T 3 "$V"; go m4 $T 3 "$V"; go m3 $T,0.008 3 "$V"; for c in m1 m2 c3 c4f2 c4f4 c3c3 c3f2c2 o4 o3 o4f2 o4f4 o4c2 o3p2c3; do go $c 0.004 3 "$V"; done
for c in p4 p4f2 p4f4; do go $c 0.004 3 "0.002:12 0.004:12 0.0105:12 0.012:8"; done
B="0.002:80 0.004:100 0.006:80 0.0075:50"; go b4o $T 6 "0.004:60 0.0075:30"; go b4 $T 6 "0.002:200 0.004:200 0.006:300 0.0075:350"; go bo4 0.004 6 "$B"; go bp4 0.004 6 "0.002:80 0.004:100 0.006:80 0.0095:50"
LUT=$H/CL2_pc2.lut go b2 0.004 6 "$B"; for c in b8 bo8; do LUT=$H/CL2_pc8.lut go $c 0.004 6 "$B"; done; LUT=$H/CL2_pc8.lut go bp8 0.004 6 "0.002:80 0.004:100 0.006:80 0.0095:50"
for c in b4 b4o; do BOTH=0 $PY scripts/flow.py asap7 $c $W --rber 0.004 --nosdf --tag _nosdf; $PY scripts/flow.py asap7 $c $W --rber 0.004 --wire 2 --tag _w2; done
# LUT tuning (fastbf tune, seed 7, two stages of at most 600 s): see REPORT.md section 4; the results are CL2_pc2/4/8.lut
LUT4=$H/CL2_pc4.lut LUT2=$H/CL2_pc2.lut scripts/stats.sh $W $H/CL2_pc8.lut
scripts/analyze.sh $W
