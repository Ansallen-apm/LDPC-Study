#!/bin/bash
# thread A: floor MC
cd "$(dirname "$0")/.."; C=../../sim/codes
while pgrep -f "e4 mc .*disc60" >/dev/null; do sleep 3; done
./e4 mc --tag u8_floor --code $C/C4.txt --specs specs_u8.txt --p 0.0055 --frames 1e9 --tmax 4800 --seed 111 --out raw/mc_u8_C4.txt > data/mc_u8_C4.jsonl
./e4 mc --tag u8_floor --code $C/C4-orth.txt --specs specs_u8.txt --p 0.0055 --frames 1e9 --tmax 3600 --seed 111 --out raw/mc_u8_orth.txt > data/mc_u8_orth.jsonl
