#!/bin/bash
# thread A part 2: list check for u8 at a RBER where it does fail (seed 22), then more floor MC on a fresh seed
cd "$(dirname "$0")/.."; C=../../sim/codes
while pgrep -f "thrA.sh" >/dev/null; do sleep 3; done
./e4 mc --tag u8_list --code $C/C4.txt --specs specs_u8.txt --p 0.0066 --frames 1e9 --tmax 700 --seed 22 --out raw/mc_u8_list.txt > data/mc_u8_list.jsonl
./e4 mc --tag u8_floor2 --code $C/C4.txt --specs specs_u8.txt --p 0.0055 --frames 1e9 --tmax 2700 --seed 113 --out raw/mc_u8_C4b.txt > data/mc_u8_C4b.jsonl
