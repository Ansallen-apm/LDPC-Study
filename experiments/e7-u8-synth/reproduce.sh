#!/bin/bash
# reproduce.sh WORK E6WORK : E7 results. WORK is a new directory outside the repository next to E6WORK (the E6 work directory: tools, libraries,
# CL2 results; only read). About 2.5 h on two threads if the independent flow.py lines are run in parallel; written here in sequence.
set -e; H=$(cd "$(dirname "$0")"; pwd); W=$(realpath -m "$1"); O=$(realpath "$2"); mkdir -p $W/{gen,sim,dump,impl/asap7,impl/nangate45,res}
export VROOT=$O/vroot PY=${PY:-python3}; cd $H/scripts; for x in dl mamba lib; do ln -sfn $O/$x $W/$x; done
for l in asap7 nangate45; do ln -sfn $O/impl/$l/bf $W/impl/$l/bf; done; ln -sfn $O/impl/nangate45/ms_d4 $W/impl/nangate45/ms_d4; ln -sfn $O/dump/bf $W/dump/bf
cp $O/gen/* $W/gen/; $PY gen_pkg.py ../../../sim/codes/C4.txt $W/gen/C4_D5.svh --D 5; g++ -O2 -o $W/vcdcount vcdcount.cpp; g++ -O3 -march=native -std=c++17 -w -o $W/cascade ../tb/cascade.cpp
M=ms_cmem0,ms_cnu0,ms_lane2,ms_col37,ms_col36; X=ms_lane0,ms_col113,ms_col59,ms_cnu101,ms_cmem101; F() { $PY flow.py "$@"; }
ln -sfn $W/dump/ms_d4n $W/dump/ms_d4  # the control is synthesised from the E6 files; its vectors come from the E7 RTL with NT=0 (identical to the E6 vectors)
for c in ms_d4n ms_u8b ms_u8h ms_d4h; do ./dump.sh $c $W; done; for c in ms_u8b3 ms_u8h3 ms_u8t5; do NF=2 RBERS=0.004 ./dump.sh $c $W; done
for c in ms_d4n ms_u8b ms_u8h; do SEED=2200 SUF=b REUSE=1 RBERS=0.004 ./dump.sh $c $W; SEED=2300 NF=12 SUF=c REUSE=1 ./dump.sh $c $W; done
for c in ms_d4 ms_u8b ms_u8h ms_d4h; do F asap7 $c $W --units $M; F asap7 $c $W --units $X --rber 0.004; done
for c in ms_u8b3 ms_u8h3 ms_u8t5; do F asap7 $c $W --units $M --rber 0.004; done; for c in ms_d4n ms_d4t ms_u8a ms_u8at ms_u8bt; do F asap7 $c $W --units ms_cnu0 --impl; done
F asap7 ms_u8b $W --units $M --rber 0.004 --nosdf --tag _nosdf; F asap7 ms_u8b $W --units $M --rber 0.004 --wire 2 --tag _w2
for c in ms_u8b ms_u8h; do SETTLED=1 F asap7 $c $W --units $M --rber 0.004 --tag _set; F nangate45 $c $W --units $M --rber 0.004; done
for c in ms_d4 ms_u8b ms_u8h; do F asap7 $c $W --units $M --rber 0.004b --tag _b; F asap7 $c $W --units $M --rber 0.004c$([ $c = ms_u8h ] || echo ,0.002c,0.006c) --tag _c; done
P="0.002:60 0.004:100 0.006:60 0.0078:60 0.009:60"; V=$W/verify.jsonl; ./verify.sh ms_u8b $W $V "$P" 2026; ./verify.sh ms_u8h $W $V "$P" 2027; ./verify.sh ms_d4n $W $V "0.004:40 0.0085:40" 2026; ./verify.sh ms_d4h $W $V "0.004:40 0.0085:40" 2027
./verify.sh ms_u8ho $W $V "0.002:20 0.004:30 0.006:30 0.009:30" 2028; for c in ms_u8t5 ms_u8b3 ms_u8h3; do ./verify.sh $c $W $V "0.004:20 0.009:20" 2029; done
./iters.sh $W/iters.jsonl; E=../../e1-fast-bf; for a in "0.006 3107 8000" "0.004 3107 2000" "0.002 3107 2000"; do $W/cascade ../../../sim/codes/C4.txt $E/raw/pool_C4.txt.bin $E/luts/CL2.lut $a; done > $W/cascade.jsonl
$PY timing.py asap7 $W ms_d4 ms_d4n ms_d4t ms_d4h ms_u8a ms_u8at ms_u8b ms_u8bt ms_u8h ms_u8h3 ms_u8b3 ms_u8t5 > $W/timing.jsonl; $PY timing.py nangate45 $W ms_d4 ms_u8b ms_u8h >> $W/timing.jsonl; $PY analyze.py $W ..
