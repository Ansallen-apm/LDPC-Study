#!/bin/bash
# reproduce.sh WORK: order of the E14 steps (about 2.5 h at 3 threads). WORK = scratch folder prepared as for E13 (lib, tables, frame pools, routed units of E11/E13 linked
# under impl/{bp8d,p4f4d}). Put together from the commands that were run; never run from start to end in one go.
set -e; W=$(realpath $1); X=$(cd "$(dirname "$0")/.."; pwd); S=$X/scripts; P=${PY:-$W/../venv/bin/python}; export PY=$P CAP=20; cd $W
O=$X/../e9b-dse-hw/CL2_pc8.lut; N=$X/../e12-p20-cl2-qlc/luts/CL2_P20_pc8.lut; J=$X/verify.jsonl
g++ -O3 -march=native -o fp $S/fp.cpp; g++ -O3 -march=native -o gr $S/gr.cpp; g++ -O3 -o legal $S/legal.cpp
for u in impl/bp8d/*; do $P $S/unitlib.py . bp8d $(basename $u); done; for u in impl/p4f4d/*; do $P $S/unitlib.py . p4f4d $(basename $u); done
LUT=$O $S/run.sh verify bp8d $W $J "0.002:80 0.004:80 0.006:100 0.008:150 0.0095:50" 4133; REUSE=1 LUT=$N $S/run.sh verify bp8d $W $J "0.002:80 0.004:80 0.006:100 0.008:250 0.0095:60" 4134
$S/run.sh verify p4f4d $W $J "0.002:20 0.004:20 0.006:20 0.0105:30 0.012:36" 4125; REUSE=1 SOFT=2,7 $S/run.sh verify p4f4d $W $J "0.004:10 0.012:12 0.014:24" 4126
RBERS=0.004 LUT=$O $S/run.sh dump bp8d $W 6 2100; for c in bp8d p4f4d; do $P $S/topsyn.py . $c; done
for u in bf_flane1 bf_lane1 bf_synd0 bf_synd1 bf_synd2 bf_synd9 bf_zlane0 bf_zlane4 bf_slice0_0 bf_phase; do $P $S/pwr.py . bp8d $u; done
for u in bp8d:bf_flane1 bp8d:bf_lane1 bp8d:bf_synd0 bp8d:bf_synd9 bp8d:bf_zlane0 bp8d:bf_zlane4 p4f4d:ms_lane4; do $P $S/gaterand.py . ${u%:*} ${u#*:} 2000 --neg 6; done
B='--mv 80 --open'; BF='--wt bf_slice.flip:2 --tim 1e5,800,600,470,470'; M='--mv 60 --open'; MF='--wt ms_cnu.l:2,ms_cmem.rd:6,ms_cnu.wr:2,orlane.q:1.5'
for v in "t .2,.15 w" "tv .31,.21 wv"; do set -- $v; $P $S/sweep.py . bp8d 4.32,12.96 $B --it 15 --use45 $2 --suf $1 --fpargs "$BF"; $P $S/sweep.py . p4f4d 1.08,9.72 $M --it 15 --use45 $2 --suf $3 --fpargs "$MF"; done
GRMG=1 $P $S/sweep.py . bp8d 4.32,12.96 $B --it 40 --use45 .2,.15 --suf t --reroute _m1; GRMG=1 $P $S/sweep.py . p4f4d 1.08,9.72 $M --it 40 --use45 .2,.15 --suf w --reroute _m1
$P $S/topsta.py . bp8d g4.32_12.96t --out _i6 --opt 3 --hm 15 --skew "bf_synd:HB4xp67,HB4xp67,HB3xp67,BUFx4f;bf_flane:HB4xp67,HB3xp67,HB2xp67,BUFx4f;rdlane:HB2xp67,HB1xp67,BUFx4f,BUFx4f;bf_phase:HB3xp67,HB2xp67,HB1xp67,BUFx4f"
# p4f4d run 4 was made before the pin limits were in maclib.py (file name _i3); a run today repairs the slews inside topsta.py and will differ. Run 5 = slew-only repair of run 4.
$P $S/topsta.py . p4f4d g1.08_9.72w --out _i3 --hm 15; $P $S/sloweco.py . p4f4d g1.08_9.72w sta_i3.odb _i5
for x in "bp8d g4.32_12.96t _i6" "p4f4d g1.08_9.72w _i5"; do set -- $x; D=$W/top/$1/$2; $P $S/topeval.py . $1 $2 --odb $D/sta$3.odb --out $3; $P $S/topeval.py . $1 $2 --odb $D/sta$3.odb --out $3 --name rtb --routed $D/len_open_m1.txt --rc 1.0,1.1; done
# sta.json for energy11.py: tree_fF from the log of the final run, sp = routed um / number of repeaters in write_verilog of the final odb; then
for x in "bp8d g4.32_12.96t" "p4f4d g1.08_9.72w"; do $P $S/energy11.py . $x --open; done
# placed netlist against the reference: gatetop.py on write_verilog of the final odb, OUT/build.sh, OUT/obj/sim (seeds 4151-4154; broken copies 4161, 4162)
$P $S/results14.py $W $X engines; $P $S/sys14.py $W/.. $X/results; $P $S/results14.py $W $X
