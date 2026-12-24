#!/bin/bash
# tune.sh name start pc lat p steps extra...   (seed 7 = tuning seed)
cd "$(dirname "$0")"; n=$1 s=$2 pc=$3 lat=$4 p=$5 st=$6; shift 6
./fastbf tune --code ../../sim/codes/C4.txt --dec lut --lut $s --pc $pc --lat $lat --p $p --steps $st --iters 20 --threads 1 --seed 7 --out luts/$n.lut "$@" > /dev/null 2> raw/tune_$n.log; echo $n $(tail -1 raw/tune_$n.log)
