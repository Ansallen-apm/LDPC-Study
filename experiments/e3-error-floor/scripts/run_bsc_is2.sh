#!/bin/bash
cd "$(dirname "$0")/.."
C="--code codes/F1.txt --amp 4 --list data/F1_w0.txt --a0 0.1 --umix 0.1 --share 0.6"
for x in "0.0012 3e5" "0.0015 4e5" "0.0020 6e5" "0.0030 8e5"; do set -- $x; for s in 301 302; do ./e3_is2 is --tag bsc_is2 $C --p $1 --frames $2 --seed $s --out data/is2_bsc_$1_$s.txt >> data/calib_bsc_is2.jsonl; done; done
