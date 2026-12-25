#!/bin/bash
# evaluation of the winners. run after search_final.sh
cd "$(dirname "$0")/.."; python3 scripts/finalize.py data/U_f.txt codes/E5-U.txt; python3 scripts/finalize.py data/P_f.txt codes/E5-P22.txt
python3 scripts/check.py codes/E5-U.txt codes/E5-P22.txt > data/check.jsonl; python3 scripts/structures.py codes/E5-U.txt codes/E5-P22.txt > data/structures.jsonl
for c in codes/E5-U.txt codes/E5-P22.txt; do for d in 4 6; do for f in 1 2; do ./bin/schedule $c $d $f 1 1 10 print; done; done; done > data/schedule.jsonl
C4=../../sim/codes/C4.txt; CO=../../sim/codes/C4-orth.txt
for x in "C4 $C4" "C4-orth $CO" "E5-U codes/E5-U.txt" "E5-P22 codes/E5-P22.txt"; do set -- $x; ./bin/codesearch --in $2 --report 1; done > data/counts.jsonl
for a in 7; do for x in "E5-U codes/E5-U.txt" "E5-P22 codes/E5-P22.txt"; do set -- $x; ./scripts/floor.sh $2 $1 $a 0.0050 3e5; done; done
