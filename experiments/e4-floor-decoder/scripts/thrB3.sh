#!/bin/bash
# thread B part 3: 3-read soft and outliers (eps = extra strong-wrong probability)
cd "$(dirname "$0")/.."; C="--code ../../sim/codes/C4.txt --specs specs_final.txt"; X=../../sim/channels
while pgrep -f "thrB2.sh" >/dev/null; do sleep 3; done
A="--chan file --dmc $X/tlc_MSB_t10_r3_0.0100.dmc"
# IS versus MC for a7 on a soft channel where MC can reach the floor (artificial eps)
./e4 is $C --only a7,a7+u8,sw10u8,u8 $A --eps 0.003 --list raw/C4_wsoft.txt --share 0.02,0.15,0.75 --frames 5e4 --seed 301 --tag calib >> data/is_soft.jsonl
./e4 mc --tag calib --code ../../sim/codes/C4.txt --specs specs_ret.txt --only a7,a7i40,a7+a5,a7+u8,sw10a5,sw10u8 $A --eps 0.003 --frames 1e9 --tmax 900 --seed 111 --out raw/mc_soft_calib.txt >> data/mc_soft.jsonl
for x in "$X/tlc_MSB_t10_r3_0.0120 0" "$X/qlc_b0_t10_r3_0.0120 0" "$X/tlc_MSB_t10_r3_0.0120 0.00012" "$X/tlc_MSB_t10_r3_0.0120 0.0012" "channels/tlc_MSB_t10_r3_0.0050 0" "channels/tlc_MSB_t10_r3_0.0050 0.00012" "$X/qlc_b0_t10_r3_0.0120 0.00012"; do set -- $x; for s in 301 302; do
 ./e4 is $C --only a7,u8,a7+u8,a7+a5,sw10u8 --chan file --dmc $1.dmc --eps $2 --list raw/C4_wsoft.txt --share 0.02,0.2,0.7 --frames 4e4 --seed $s >> data/is_soft.jsonl; done; done
for e in 0 0.00012 0.0012; do for r in 0.0140 0.0150; do for n in tlc_MSB qlc_b0; do ./e4 wf $C --only a7,u8,a7+u8,sw10u8 --chan file --dmc $X/${n}_t10_r3_$r.dmc --eps $e --frames 8000 --seed 101 >> data/wf_outlier.jsonl; done; done; done
./e4 mc --tag u8_soft --code ../../sim/codes/C4.txt --specs specs_u8.txt --chan file --dmc $X/tlc_MSB_t10_r3_0.0120.dmc --eps 0.00012 --frames 1e9 --tmax 1800 --seed 111 --out raw/mc_u8_soft.txt >> data/mc_soft.jsonl
