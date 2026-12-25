#!/bin/bash
# IS floor of one code. usage: floor.sh code.txt name amp "p1 p2" frames [seeds]     (same pipeline and settings as E3 run_orth.sh)
cd "$(dirname "$0")/.."; C=$1; N=$2; A=$3; PS=$4; F=$5; SEEDS=${6:-"301 302"}; K="--code $C --amp $A"
[ -f data/${N}_ts.txt ] || NOPA2=1 ./bin/enumts $C 9 4:8,5:8,6:8,7:8,8:8,9:8 4 data/${N}_ts.txt 2> data/${N}_enum.log
[ -f data/${N}_crit$A.txt ] || ./bin/e3 crit $K --p 0.005 --list data/${N}_ts.txt --out data/${N}_crit$A.txt --kmax 9 --cw 1 > data/${N}_crit$A.log 2>&1
[ -f data/${N}_pilot$A.txt ] || ./bin/e3 pilot $K --p 0.005 --share 0.8 --list data/${N}_ts.txt --out data/${N}_pilot$A.txt --n 16 > data/${N}_pilot$A.log
python3 scripts/mkweights.py data/${N}_crit$A.txt data/${N}_pilot$A.txt 0.005 256 data/${N}_w$A.txt
for p in $PS; do for s in $SEEDS; do ./bin/e3 is --tag ${N}_is $K --share 0.85 --list data/${N}_w$A.txt --a0 0.1 --umix 0.1 --p $p --frames $F --seed $s --out data/is_${N}_a${A}_${p}_$s.txt | sed "s/^{/{\"code\":\"$N\",\"amp\":$A,/" >> data/is.jsonl; done; done
