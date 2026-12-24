#!/bin/bash
# serial queue so that only one CPU thread is used
cd "$(dirname "$0")/.."
while pgrep -f scripts/run_bsc.sh >/dev/null; do sleep 5; done
scripts/run_c4.sh
./e3_soft mc --tag bsc_mc --code codes/F1.txt --amp 4 --list data/F1_w0.txt --a0 0.1 --umix 0.1 --share 0.6 --p 0.0030 --frames 3e7 --seed 102 --out data/val2_bsc_0.0030.txt >> data/calib_bsc.jsonl
scripts/run_soft.sh
