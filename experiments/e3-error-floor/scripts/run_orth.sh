#!/bin/bash
# same pipeline on E2's C4-orth (read-only input), baseline amp=7, BSC
cd "$(dirname "$0")/.."; O=../e2-orthogonal-code/codes/C4-orth.txt; K="--code $O --amp 7"
NOPA2=1 ./enumts $O 9 4:8,5:8,6:8,7:8,8:8,9:8 4 data/orth_ts.txt 2> data/orth_enum.log
./e3_c4b crit $K --p 0.005 --list data/orth_ts.txt --out data/orth_crit.txt --kmax 9 --cw 1 > data/orth_crit.log 2>&1
./e3_c4b pilot $K --p 0.005 --share 0.8 --list data/orth_ts.txt --out data/orth_pilot.txt --n 16 > data/orth_pilot.log
python3 scripts/mkweights.py data/orth_crit.txt data/orth_pilot.txt 0.005 256 data/orth_w0.txt
for p in 0.0050 0.0030; do for s in 301 302; do ./e3_c4b is --tag orth_is $K --share 0.85 --list data/orth_w0.txt --a0 0.1 --umix 0.1 --p $p --frames 3e5 --seed $s --out data/isorth_${p}_$s.txt >> data/orth_bsc.jsonl; done; done
./e3_c4b mc --tag orth_mc $K --share 0.85 --list data/orth_w0.txt --a0 0.1 --umix 0.1 --p 0.0050 --frames 2e7 --seed 101 --out data/valorth_0.0050.txt >> data/orth_bsc.jsonl
