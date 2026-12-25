#!/bin/bash
# thread B part 2: hard-read IS (2 seeds, both codes); real a7 failures on C4-orth; soft channels
cd "$(dirname "$0")/.."; C=../../sim/codes; X=../../sim/channels
while pgrep -f "thrB.sh" >/dev/null; do sleep 3; done
for s in 301 302; do for c in C4 C4-orth; do [ $c = C4 ] && W=raw/C4_w0.txt || W=raw/orth_w0.txt
 ./e4 is --code $C/$c.txt --specs specs_final.txt --only a7,u8,a7+u8,a7+a5,sw10u8,a7n11 --list $W --p 0.005 --share 0.85 --frames 1e5 --seed $s >> data/is_final_bsc.jsonl
 ./e4 is --code $C/$c.txt --specs specs_final.txt --only u8,a5n11 --list raw/w_${c}_u8.txt --p 0.005 --share 0.9 --frames 1e5 --seed $s >> data/is_final_bsc.jsonl; done; done
./e4 mc --tag orth_a7 --code $C/C4-orth.txt --specs specs_ret.txt --only a7,a7i40,a7+a5,a7+u8,sw10a5,sw10u8 --p 0.0055 --frames 1e9 --tmax 1200 --seed 112 --out raw/mc_a7_orth.txt >> data/mc_a7_orth.jsonl
