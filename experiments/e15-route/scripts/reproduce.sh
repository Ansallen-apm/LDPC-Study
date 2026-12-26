#!/bin/bash
# reproduce.sh WORK: order of the E15 steps (about 3 h at 3 threads). WORK = scratch folder prepared as for E14 (lib, tables, routed units under impl/, rt/, top/*/{info.json,macros.lef,pins.txt,net.v,place.tcl}
# of E14, statistics in ../e12/stats). Put together from the commands that were run; never run from start to end in one go. Between iterations rins.py, rspef.py, rtop.py and gr.cpp were changed (see PROGRESS.md):
# a run today gives the final method, not iterations 1-3 of bp8d or 1-2 of p4f4d.
set -e; W=$(realpath $1); export W X=$(cd "$(dirname "$0")/.."; pwd); S=$X/scripts; export PY=${PY:-$W/../venv/bin/python}; P=$PY; cd $W; A="bp8d g4.32_12.96t"; B="p4f4d g1.08_9.72w"
g++ -O3 -march=native -o gr $S/gr.cpp; g++ -O3 -o legal $S/legal.cpp
SK="bf_synd:HB4xp67,HB4xp67,HB3xp67,BUFx4f;bf_flane:HB4xp67,HB3xp67,HB2xp67,BUFx4f;rdlane:HB2xp67,HB1xp67,BUFx4f,BUFx4f;bf_phase:HB3xp67,HB2xp67,HB1xp67,BUFx4f"
RLIM=bf_synd.q:950,bf_slice.flip:1150,ld:1500 RUSE=.33,.225 RLB=rdlane.q:12,sellane.q:60 GRCWL=.6 $P $S/rtop.py . $A --out _i4 --skew "$SK" --opt 3 --hm 20          # bp8d, iteration 4 (final)
export RLIM=ld:1700,orlane.q:1450,ms_cnu.l:2000,ms_colsel.q:900 RUSE=.33,.225 RLB=ms_cnu.l:20,ms_cnu.wr:35,ms_cmem.rd:25,ms_colsel.q:25 GRCWL=.6 GRDEN=.5
$P $S/rtop.py . $B --out _i3 --hm 12 --ldskew HB4xp67,HB4xp67,BUFx8                                                                                              # p4f4d, iteration 3
D=$W/top/${B/ //}; cp $D/sta_i3.lib $D/sta_i4.lib; sed "s#@W@#$W#g; s#@S@#$(dirname $W)#g" $S/run_ms_i4.tcl > $D/sta_i4.tcl; ./or.sh $D/sta_i4.tcl $D/sta_i4.log  # p4f4d, iteration 4 (final): repair of iteration 3
for x in "$A" "$B"; do set -- $x; D=$W/top/$1/$2; $P $S/topeval.py . $1 $2 --odb $D/sta_i4.odb --out _i4 --name rt --routed --rc 1.0,1.1 --paths; $P $S/busrep.py . $1 $2 $D/rt_i4 x; $P $S/energy11.py . $1 $2 --open; done
# placed netlist: fin.sh CFG TAG _i4, gsim.sh CFG sim/g_CFG SEED "RBER:frames .." OUT (seeds 5151-5154, LUT= or SOFT=2,7 for the second table; broken copies 5161, 5162)
# control energy: topact.py .. --build on an earlier netlist, one run with seed 2100 at RBER 0.004 (6 / 3 frames), then topact.py .. --power ODB SPEF LOG mb.json FINAL_NETLIST; power.json goes to sim/g_CFG
MSRUN=i4 $P $S/results15.py $W $X engines; $P $S/sys15.py $W/.. $X/results; MSRUN=i4 $P $S/results15.py $W $X
