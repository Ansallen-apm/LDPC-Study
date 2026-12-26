#!/bin/bash
# everything after tuning, one thread, resumable. NEW table = winner of the selection stage -> luts/CL2_P20_pc8.lut, luts/CL2_P20_pc4.lut
cd "$(dirname "$0")"; export E12W=${E12W:-/tmp/claude-0/s/274633766428/scratchpad/e12}; PY=${PY:-/tmp/claude-0/s/274633766428/scratchpad/venv/bin/python}; H=$(cd ..; pwd); L=$E12W/log
until grep -q TUNEEND $L/qtune.out; do sleep 5; done
./check12.sh
for pc in 8 4; do $PY cl2_12.py screen $pc > $L/screen$pc.txt || exit 1; t=$(grep ^TOP $L/screen$pc.txt | cut -d' ' -f2-); [ -n "$t" ] || { echo "no candidate for $pc"; exit 1; }
 $PY cl2_12.py select $pc $t > $L/select$pc.txt || exit 1; b=$(grep ^TOP $L/select$pc.txt | cut -d' ' -f2); [ -n "$b" ] || exit 1; echo "$pc $b" >> $L/winner.txt; cp $H/luts/cand/$b $H/luts/CL2_P20_pc$pc.lut
 [ $pc = 8 ] && { $PY cl2_12.py final 8 $H/luts/CL2_P20_pc8.lut || exit 1; $PY ret12.py P20 || exit 1; $PY cl2_12.py qlc $H/luts/CL2_P20_pc8.lut || exit 1; ./stats12.sh $H/luts/CL2_P20_pc8.lut; ./rtl12.sh $H/luts/CL2_P20_pc8.lut; $PY system12.py > $L/system.txt || exit 1; }; done
$PY cl2_12.py final 4 $H/luts/CL2_P20_pc4.lut; $PY ret12.py C4-orth; echo Q2END
