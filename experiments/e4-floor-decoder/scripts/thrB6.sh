#!/bin/bash
cd "$(dirname "$0")/.."
./e4 is --code ../../sim/codes/C4-orth.txt --specs specs_final.txt --only a7,a7+u8,a7+a5 --chan file --dmc ../../sim/channels/tlc_MSB_t10_r3_0.0120.dmc --list raw/orth_w0.txt --share 0.02,0.2,0.7 --frames 4e4 --seed 301 >> data/is_soft.jsonl
scripts/thrB4.sh
