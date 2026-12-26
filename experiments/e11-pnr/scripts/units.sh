#!/bin/bash
# units.sh WORK [THREADS]: all sampled units of the three configurations, resumable (finished units are skipped)
W=$1; T=${2:-2}; H=$(cd "$(dirname "$0")"; pwd); PY=${PY:-$W/../venv/bin/python}
for x in bp8:bf_zlane0 bp8:bf_lane1 bp8:bf_flane1 bp8:bf_slice0_0 bp8:bf_synd0 bp8:bf_synd9 bp8:bf_zlane4 bp8:bf_synd1 bp8:bf_synd2 p4f4:ms_cnu0 p4f4:ms_col35 p4f4:ms_col37 p4f4:ms_cmem0 p4:ms_cmem0 p4:ms_col35 p4:ms_col37 p4f4:ms_lane4 bp8:bf_phase p4:ms_lane4; do
  [ -f $W/impl/${x%:*}/${x#*:}/done ] || $PY $H/pnr.py $W $x --thr $T $(grep "^$x " $H/unit_opts.txt 2>/dev/null | cut -d' ' -f2-); done
