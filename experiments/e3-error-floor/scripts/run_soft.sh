#!/bin/bash
cd "$(dirname "$0")/.."
for x in "tlc_MSB 0.0060 3e7" "qlc_b0 0.0060 3e7" "tlc_MSB 0.0050 5e7" "qlc_b0 0.0050 5e7"; do set -- $x
C="--code codes/F1.txt --amp 5 --chan file --dmc channels/$1_t10_r3_$2.dmc --list data/F1_wsoft_full.txt --a0 0.1 --umix 0.1 --share 0.1,0.15,0.4"
for s in 301 302; do ./e3_soft is --tag $1_is $C --frames 3e5 --seed $s --out data/is_$1_$2_$s.txt >> data/calib_soft.jsonl; done
./e3_soft mc --tag $1_mc $C --frames $3 --errs 1000 --seed 101 --out data/val_$1_$2.txt >> data/calib_soft.jsonl; done
