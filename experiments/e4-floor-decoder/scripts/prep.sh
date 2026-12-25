#!/bin/bash
# prep.sh code spec : list weights for IS (crit + pilot, seed 7) for one spec. BSC 0.5%
cd "$(dirname "$0")/.."; c=$1; s=$2; F=${3:-specs2.txt}; [ $c = C4 ] && L=raw/C4_ts.txt || L=raw/orth_ts.txt
K="--code ../../sim/codes/$c.txt --specs $F --only $s --list $L --p 0.005"
[ -s raw/crit_$c.$s ] || ./e4 crit $K --out raw/crit_$c --kmax 9 >> data/crit_full.jsonl
[ -s raw/pilot_${c}_$s.txt ] || ./e4 pilot $K --share 0.8 --n 16 --out raw/pilot_${c}_$s.txt >> data/pilot.log
python3 scripts/mkweights.py raw/crit_$c.$s raw/pilot_${c}_$s.txt 0.005 256 raw/w_${c}_$s.txt
