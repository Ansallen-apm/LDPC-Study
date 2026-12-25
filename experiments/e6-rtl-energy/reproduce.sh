#!/bin/bash
# reproduce.sh WORK : everything from the tables to rho. WORK must be outside the repository (about 3 GB; about 2.5 h on one thread).
# Needed in WORK: dl/orpkg + mamba/envs/or (OpenROAD 2.0-12381 and its libraries, see REPORT section 7), vroot (VERILATOR_ROOT copy with bin/),
# ../git/orfs (OpenROAD-flow-scripts platforms asap7, nangate45), fb/fastbf (E1 build). yosys 0.33, iverilog, verilator, g++, python3 with numpy.
set -e; cd "$(dirname "$0")/scripts"; W=$(realpath "$1"); export VROOT=$W/vroot PY=${PY:-python3}; M=ms_cmem0,ms_cnu0,ms_lane2,ms_col37,ms_col36; X=ms_lane0,ms_col113,ms_col59,ms_cnu101,ms_cmem101
./gen_all.sh $W; g++ -O2 -o $W/vcdcount vcdcount.cpp; echo "libraries: see prep_lib.py"
./dump.sh bf $W; ./dump.sh ms_d4 $W; NF=2 RBERS=0.004 ./dump.sh ms_d4tc $W; NF=2 RBERS=0.004 ./dump.sh ms3_d4 $W; NF=2 RBERS=0.004 ./dump.sh ms_d3 $W
F() { $PY flow.py "$@"; }
F asap7 bf $W; F asap7 ms_d4 $W --units $M; F asap7 ms_d4 $W --units $X --rber 0.004
for c in ms_d4tc ms3_d4 ms_d3; do F asap7 $c $W --rber 0.004 --units $M; done; F nangate45 bf $W --rber 0.004; F nangate45 ms_d4 $W --rber 0.004 --units $M
F asap7 bf $W --rber 0.004 --nosdf --tag _nosdf; F asap7 ms_d4 $W --rber 0.004 --units $M --nosdf --tag _nosdf
F asap7 bf $W --rber 0.004 --wire 2 --tag _w2; F asap7 ms_d4 $W --rber 0.004 --units $M --wire 2 --tag _w2
export SETTLED=1; F asap7 bf $W --rber 0.004 --tag _set; for c in ms_d4 ms3_d4; do F asap7 $c $W --rber 0.004 --units $M --tag _set; done; unset SETTLED
./verify.sh $W $W/fb/fastbf ../verify.jsonl; $PY analyze.py $W .. --rows
