#!/bin/bash
cd "$(dirname "$0")/.."
C="--code ../../sim/codes/C4.txt --amp 7 --list data/C4_w0.txt --a0 0.1 --umix 0.1 --share 0.85"
for p in 0.0050 0.0040 0.0030 0.0020; do for s in 301 302; do ./e3_c4 is --tag c4_is $C --p $p --frames 3e5 --seed $s --out data/isc4_${p}_$s.txt >> data/c4_bsc.jsonl; done; done
./e3_c4 mc --tag c4_mc $C --p 0.0050 --frames 3e7 --seed 101 --out data/valc4_0.0050.txt >> data/c4_bsc.jsonl
