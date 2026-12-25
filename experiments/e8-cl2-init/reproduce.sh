#!/bin/bash
# reproduce.sh E6WORK WORK ORFS : E8 from the E6 work directory (tools, libraries, tables; read-only). About 3 h on two threads, 3 GB in WORK.
set -e; cd "$(dirname "$0")/scripts"; E=$(realpath $1); mkdir -p $2; W=$(realpath $2); export ORFS=$(realpath $3) PY=${PY:-python3} VROOT=$W/vroot; R=$(cd ../../..; pwd)
./prep_e8.sh $E $W $R/sim/codes/C4.txt
for c in bf0 bf_g bf_n bf_r bf_d; do ./dump.sh $c $W; $PY flow.py asap7 $c $W --orfs $ORFS; done            # power, with and without glitches
./verify.sh $W ../verify.jsonl bf0 bf_g bf_n bf_r bf_d; ./check_ms_relabel.sh $W $R/experiments/e6-rtl-energy  # bit-exact checks
for c in cmp0 cmpg cmpd; do RBERS=0.004 ./dump.sh $c $W; $PY flow.py asap7 $c $W --rber 0.004 --orfs $ORFS; done; $PY comp_check.py $W
$PY path.py $W .55; $PY analyze8.py $W ..; $PY ab_energy.py ../e8_energy.csv --out ../ab_energy.csv; $PY sens.py $W bf_g bf_n bf_r bf_d
$PY order_toggles.py $R/sim/codes/C4.txt $R/experiments/e1-fast-bf/raw/pool_C4.txt.bin
