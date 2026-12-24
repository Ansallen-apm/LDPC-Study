#!/bin/bash
cd "$(dirname "$0")/.."
C="--code codes/F1.txt --amp 4 --list data/F1_w0.txt --a0 0.1 --umix 0.1 --share 0.6"
for p in 0.0030 0.0020 0.0015 0.0012; do for s in 201 202; do ./e3_bsc is --tag bsc_is $C --p $p --frames 1e9 --tmax 60 --seed $s --out data/is_bsc_${p}_$s.txt >> data/calib_bsc.jsonl; done; done
for x in "0.0030 1.5e7" "0.0020 5e7" "0.0015 1.6e8" "0.0012 4e8"; do set -- $x; ./e3_bsc mc --tag bsc_mc $C --p $1 --frames $2 --errs 150 --seed 101 --out data/val_bsc_$1.txt >> data/calib_bsc.jsonl; done
