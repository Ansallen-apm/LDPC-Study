#!/bin/bash
cd "$(dirname "$0")/.."
K="--code ../../sim/codes/C4.txt --a0 0.1 --umix 0.1"
for a in 6 5; do for s in 301 302; do ./e3_c4b is --tag c4_is $K --amp $a --share 0.85 --list data/C4_w_amp$a.txt --p 0.0050 --frames 3e5 --seed $s --out data/isc4a${a}_$s.txt | sed "s/^{/{\"dec\":\"amp$a\",/" >> data/c4_amp.jsonl; done; done
for x in "tlc_MSB 0.0100" "qlc_b0 0.0100" "tlc_MSB 0.0120" "tlc_MSB 0.0080" "qlc_b0 0.0080"; do set -- $x; for s in 301 302; do ./e3_c4b is --tag $1_is $K --amp 7 --chan file --dmc ../../sim/channels/$1_t10_r3_$2.dmc --share 0.02,0.2,0.7 --list data/C4_wsoft.txt --frames 1e5 --seed $s --out data/isc4_$1_$2_$s.txt >> data/c4_soft.jsonl; done; done
./e3_c4b mc --tag c4_mc $K --amp 5 --share 0.85 --list data/C4_w_amp5.txt --p 0.0050 --frames 2e7 --seed 101 --out data/valc4a5.txt | sed "s/^{/{\"dec\":\"amp5\",/" >> data/c4_amp.jsonl
