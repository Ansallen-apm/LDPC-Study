#!/bin/bash
cd "$(dirname "$0")/.."; A="--code ../../sim/codes/C4.txt --chan file --dmc channels/tlc_MSB_t10_r3_0.0050.dmc --eps 0.004 --tag calib2"
while pgrep -f "thrB3.sh" >/dev/null; do sleep 3; done
./e4 mc $A --specs specs_ret.txt --only a7,a7i40,a7+a5,a7+u8,sw10a5,sw10u8 --frames 1e9 --tmax 1200 --seed 111 --out raw/mc_soft_calib2.txt >> data/mc_soft.jsonl
for s in 301 302; do ./e4 is $A --specs specs_final.txt --only a7,a7+u8,sw10u8,u8 --list raw/C4_wsoft.txt --share 0.01,0.04,0.85 --frames 4e4 --seed $s >> data/is_soft.jsonl; done
