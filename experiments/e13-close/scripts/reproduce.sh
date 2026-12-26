#!/bin/bash
# reproduce.sh WORK: order of the E13 steps (about 2.5 h at 3 threads). WORK = scratch folder next to those of E9b, E11 and E12 (lib, gen tables, frame pools, routed
# units that did not change: impl/bp8c/{bf_lane1,bf_flane1,bf_synd*,bf_zlane*} -> e11/impl/bp8, impl/p4f4c/ms_lane4 -> e11/impl/p4f4r). Every step is resumable.
# Put together from the commands that were run; never run from start to end in one go.
set -e; W=$(realpath $1); X=$(cd "$(dirname "$0")/.."; pwd); S=$X/scripts; P=${PY:-$W/../venv/bin/python}; export PY=$P VROOT=${VROOT:-$W/../e6/vroot} ORFS=${ORFS:-$W/../git/orfs}; cd $W; J=$X/verify.jsonl
O=$X/../e9b-dse-hw/CL2_pc8.lut; N=$X/../e12-p20-cl2-qlc/luts/CL2_P20_pc8.lut; export CAP=20
g++ -O3 -march=native -o fp $S/fp.cpp; g++ -O3 -march=native -o gr $S/gr.cpp; g++ -O3 -o legal $S/legal.cpp
LUT=$O $S/run.sh verify bp8c $W $J "0.002:60 0.004:60 0.006:80 0.008:120 0.0095:40" 3113; REUSE=1 LUT=$N $S/run.sh verify bp8c $W $J "0.002:60 0.004:60 0.006:80 0.008:200 0.0095:60" 3114
$S/run.sh verify p4f4c $W $J "0.002:20 0.004:20 0.006:20 0.0105:30 0.012:36" 3125; REUSE=1 SOFT=2,7 $S/run.sh verify p4f4c $W $J "0.004:10 0.012:12 0.014:24" 3126
RBERS=0.004 LUT=$O $S/run.sh dump bp8c $W 6 2100; RBERS=0.004 $S/run.sh dump p4f4c $W 3 2100; mkdir -p log; for c in bp8c p4f4c; do mv sim/$c sim/d_$c; $P $S/topsyn.py . $c; done
$P $S/flow.py asap7 bp8c . --impl --units bf_slice0_0,bf_phase; $P $S/flow.py asap7 p4f4c . --impl --units ms_cmem0,ms_cnu0,ms_col35,ms_col37
while read u o; do $P $S/pnr.py $W $u --thr 1 $o; $P $S/unitlib.py . ${u%:*} ${u#*:}; $P $S/pwr.py . ${u%:*} ${u#*:}; done < $S/unit_opts.txt
for u in bf_lane1 bf_flane1 bf_synd0 bf_synd1 bf_synd2 bf_synd9 bf_zlane0 bf_zlane4; do $P $S/pwr.py . bp8c $u; done; $P $S/pwr.py . p4f4c ms_lane4
for u in bp8c:bf_slice0_0 p4f4c:ms_cnu0 p4f4c:ms_cmem0 p4f4c:ms_col35 p4f4c:ms_col37; do $P $S/gaterand.py . ${u%:*} ${u#*:} 1000 --neg 6; done; $P $S/gaterand.py . bp8c bf_phase 60 --neg 4
WT="--wt ms_cnu.l:2,ms_cmem.rd:6,ms_cnu.wr:2,orlane.q:1.5"
$P $S/sweep.py . bp8c "4.32,12.96" --mv 40 --it 15 --open --suf r; $P $S/sweep.py . bp8c "4.32,12.96" --mv 40 --it 15 --open --use45 .31,.21 --suf rv
$P $S/sweep.py . p4f4c "1.08,9.72" --mv 60 --it 15 --open --suf w --fpargs "$WT"; $P $S/sweep.py . p4f4c "1.08,9.72" --mv 60 --it 15 --open --use45 .31,.21 --suf wv --fpargs "$WT"
$P $S/topsta.py . bp8c g4.32_12.96r --out _f --skew "bf_synd:HB4xp67,BUFx4f" --hm 25; $P $S/topsta.py . p4f4c g1.08_9.72w --len 220 --own --out _f --hm 15
for x in "bp8c g4.32_12.96r" "p4f4c g1.08_9.72w"; do $P $S/stagroups.py . $x _f; cp top/${x/ //}/sta_f.json top/${x/ //}/sta.json; $P $S/energy11.py . $x --open; done
# placed top netlist (write_verilog of top/CFG/TAG/sta_f.odb) against the reference model: gatetop.py, then OUT/build.sh and OUT/obj/sim
$P $S/sys13.py $W/.. $X/results; $P $S/results13.py $W $X
