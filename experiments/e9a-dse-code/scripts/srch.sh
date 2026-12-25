#!/bin/bash
# srch.sh name mb nb "constraint" seed sec
cd /tmp/claude-0/s/274633766428/scratchpad/e9a; n=$1; B="--mb $2 --nb $3 $4 --w58 1 --wh 0 --seed $5"; S=./bin/codesearch
$S --out codes/${n}_0.txt $B --sec ${7:-120} --t0 1 --t1 1 --log 100 --budget 0 > log/$n.log 2>&1 || { echo "$n FAIL init: $(grep init log/$n.log)"; exit 1; }
B="$4 --w58 1 --wh 0 --seed $5"
$S --in codes/${n}_0.txt --out codes/${n}_1.txt $B --sec $6 --log 60 --t0 .3 --t1 .3 --pblock 1 --blk0 999 --blk1 999 --btotal 10000 --masks 300 --cap 2000 --budget 0 >> log/$n.log 2>&1
$S --in codes/${n}_1.txt --out codes/${n}.txt $B --sec 40 --log 60 --t0 .5 --t1 .3 --masks 60 --budget 0 >> log/$n.log 2>&1
echo "$n $(tail -1 log/$n.log)"
