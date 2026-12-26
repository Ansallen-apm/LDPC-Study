#!/bin/bash
# all waterfalls, one thread; soft t10 and g first, then hard, then t6
cd "$(dirname "$0")"; PY=${PY:-/tmp/claude-0/s/274633766428/scratchpad/venv/bin/python}
for p in b0 b3; do for s in t10 g; do for c in P20 C4-orth; do $PY wf12.py $c qlc_${p}_${s}_r3 || exit 1; done; done; done
for x in b0_t10 b3_t10 b0_g; do for c in P20 C4-orth; do $PY wf12.py $c qlc_${x}_r1 $([ $x = b0_g ] && echo 0 || echo 1) || exit 1; done; done
for p in b0 b3; do for c in P20 C4-orth; do $PY wf12.py $c qlc_${p}_t6_r3 0 || exit 1; done; done; $PY wf12.py P20 tlc_MSB_t10_r3 0; echo WFEND
