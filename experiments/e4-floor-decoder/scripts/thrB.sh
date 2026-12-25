#!/bin/bash
# thread B: waterfall decision runs, then IS, soft, outliers
cd "$(dirname "$0")/.."; C=../../sim/codes; X=../../sim/channels
while pgrep -f "e4 is .*is_tune|e4 is --code" >/dev/null; do sleep 3; done
for c in C4 C4-orth; do
 for x in "0.0070 30000" "0.0074 20000" "0.0076 15000" "0.0078 10000" "0.0080 6000"; do set -- $x; ./e4 wf --code $C/$c.txt --specs specs_final.txt --p $1 --frames $2 --seed 101 >> data/wf_final.jsonl; done
 for n in tlc_MSB qlc_b0; do for x in "0.0140 12000" "0.0150 6000" "0.0160 3000"; do set -- $x; ./e4 wf --code $C/$c.txt --specs specs_final.txt --chan file --dmc $X/${n}_t10_r3_$1.dmc --frames $2 --seed 101 >> data/wf_final.jsonl; done; done
done
