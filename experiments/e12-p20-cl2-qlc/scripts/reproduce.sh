#!/bin/bash
# Whole experiment, 2 threads, about 3.5-4 hours. Needs AVX-512 VBMI, python3 with numpy/scipy (PY), and for the system model and the RTL check the E9b
# work directory (E9BW: res9.json, cycfit.json, stats/, sim/bp8, gen/). Finished points in data/*.jsonl are skipped: move data/ away to rerun from zero.
set -e; cd "$(dirname "$0")"; export E12W=${E12W:?work directory} PY=${PY:-python3}; mkdir -p $E12W/{bin,raw,ch,log,out} ../{data,luts/cand}; ./build.sh; E=../../e9b-dse-hw
P=$(cd $E; pwd)/codes/P20.txt; (cd $E12W; bin/bf12 sim --code $P --dec lut --lut $(dirname $P)/../CL2_pc8.lut --pc 8 --lat 2 --iters 20 --chan bsc --p .004 --frames 200 --seed 1 --threads 1 > /dev/null) # writes the codeword pool raw/pool_P20.txt.bin
$PY oldtune_rng.py                       # seeding fault of the old tuner
./qwf.sh > $E12W/log/qwf.out 2>&1 &      # thread 1: waterfalls (seed 4401)
./qtune.sh > $E12W/log/qtune.out 2>&1    # thread 2: tuning (seeds 7x)
./queue2.sh > $E12W/log/q2.out 2>&1 &    # check12, screen, select, final, retention, CL2 on QLC, statistics, RTL, system model
./queue3.sh > $E12W/log/q3.out 2>&1; $PY asym2.py; wait
$PY system12.py > $E12W/log/system.txt; $PY tables12.py > ../data/tables.txt; $PY rows12.py
# cheapest single checks (about 1 minute each):
#  $E12W/bin/bf12 multi --code $P --dec lut --luts OLD,NEW --pc 8 --lat 2 --iters 20 --chan bsc --p .008 --frames 10000 --seed 7 --threads 1   (run inside $E12W)
#  $PY wf12.py ... or: $E12W/bin/e9 mc --code $P --specs ../specs.txt --only u8 --chan file --dmc FILE --frames 40000 --seed N
