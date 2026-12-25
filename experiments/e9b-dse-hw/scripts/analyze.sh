#!/bin/bash
# analyze.sh WORK : all tables from the raw results
set -e; W=$1; H=$(cd "$(dirname "$0")/.."; pwd); cd $H; mkdir -p $W/log
$PY scripts/results9.py $W $H > $W/log/res.out; $PY scripts/fair_ab.py $W $H b4 m0 m3 c4f4 o4 o4f2 o4f4 > $W/log/fair.out; $PY scripts/cycfit.py $W > $W/log/cycfit.out
$PY scripts/system9.py $W $H; $PY scripts/pick9.py $H > $W/log/pick.out; $PY scripts/system9.py $W $W --ld 8 --csv system_ld8.csv; mkdir -p $W/ld8; $PY scripts/pick9.py $W system_ld8.csv > $W/log/pick_ld8.out
$PY scripts/dse9.py $W $H; $PY scripts/group9.py $H/cl2_grouping.jsonl > $W/log/group.out; cp $W/v/verify.jsonl $H/verify.jsonl
