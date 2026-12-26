#!/bin/bash
# all tuning runs, one thread
cd "$(dirname "$0")"; P=$(cd ../../e9b-dse-hw; pwd); E1=$(cd ../../e1-fast-bf/luts; pwd); T=480
E1T=$P/../e12-p20-cl2-qlc/luts/start_E1_oldthr.lut; [ -e $E1T ] || sed 's/^thr.*/thr 246 109 0/' $E1/CL2.lut > $E1T
./tune.sh p8_bal_7 8 $P/CL2_pc8.lut 7 bal $T
./tune.sh p8_esc_71 8 $P/CL2_pc8.lut 71 esc $T
./tune.sh p8_low_72 8 $P/CL2_pc8.lut 72 low $T
./tune.sh p8_E1bal_73 8 $E1T 73 bal $T
./tune.sh p8_bal_74 8 $PWD/../luts/cand/p8_esc_71.lut 74 bal $T
./tune.sh p8_pc4bal_75 8 $P/CL2_pc4.lut 75 bal $T
./tune.sh p8_low_76 8 $PWD/../luts/cand/p8_bal_7.lut 76 low $T
./tune.sh p4_bal_7 4 $P/CL2_pc4.lut 7 bal $T
./tune.sh p4_esc_71 4 $P/CL2_pc4.lut 71 esc $T
./tune.sh p8_free_77 8 $PWD/../luts/cand/p8_bal_7.lut 77 bal $T 0
echo TUNEEND
