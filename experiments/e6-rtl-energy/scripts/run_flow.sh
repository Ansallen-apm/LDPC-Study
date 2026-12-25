#!/bin/bash
# run_flow.sh WORK "lib:cfg[:extra args]" ... : sequential unit flows, one log per job
W=$1; shift; PY=${PY:-python3}; cd "$(dirname "$0")"; mkdir -p $W/log
for x in "$@"; do IFS=: read l c e <<< "$x"; $PY flow.py $l $c $W $e > $W/log/${c}_$l$(echo "$e" | tr -d ' -/,.').log 2>&1; echo "$x done $(date +%T)" >> $W/log/progress; done
