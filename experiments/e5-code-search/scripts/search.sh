#!/bin/bash
# Search used for the report: fresh girth-8 code -> repeated full greedy reconstruction (keeps the best) -> short single-column refinement.
# usage: search.sh name "constraint options" "objective options" seed tconstruct trefine
cd "$(dirname "$0")/.."; N=$1; B="$2 $3 --seed $4"
./bin/codesearch --out data/${N}_0.txt $B --sec 2 --t0 1 --t1 1 --log 100 --budget 0 > data/$N.log 2>&1 || exit 1
./bin/codesearch --in data/${N}_0.txt --out data/${N}_1.txt $B --sec $5 --log 60 --t0 .3 --t1 .3 --pblock 1 --blk0 999 --blk1 999 --btotal ${BT:-10000} --masks 300 --cap 2000 --budget 0 >> data/$N.log 2>&1
./bin/codesearch --in data/${N}_1.txt --out data/${N}_2.txt $B --sec $6 --log 60 --t0 .5 --t1 .3 --masks 60 --budget 0 >> data/$N.log 2>&1
tail -1 data/$N.log
