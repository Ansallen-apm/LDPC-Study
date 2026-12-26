#!/bin/bash
# reproduce.sh WORK: order of the steps of E11 (about 6 h at 2 threads). Needs OpenROAD with OpenRCX, yosys, iverilog, verilator, the ASAP7 platform files
# (ORFS) and the E9b work directory (netlists, stimulus dumps, statistics); see scripts/or.sh and the paths at the top of pnr.py. Every step is resumable.
set -e; W=$(realpath $1); X=$(cd "$(dirname "$0")"; pwd); P=${PY:-$W/../venv/bin/python}; export PY=$P VROOT=${VROOT:-$W/../e6/vroot} ORFS=${ORFS:-$W/../git/orfs}; cd $W
# the synthesised netlists of the unchanged units are read from ../e9b/impl/asap7; variants p4f4r (fix 1), p4f4q (fix 1+2), p4r are made here
for c in p4f4r p4f4q p4r; do RBERS=0.004 $X/run.sh dump $c $W; $P $X/flow.py asap7 $c . --rber 0.004; done
for c in p4f4r p4f4q; do $X/run.sh verify $c $W $X/../verify.jsonl "0.002:12 0.004:12 0.0105:12 0.012:8" 2027; done
echo ${THR:-1} > threads; $X/units.sh $W; $X/post.sh $W                          # unit place and route, RCX, STA, gate simulation, power
$P $X/pwr.py . bp8 bf_lane1 --neg; $P $X/pwr.py . p4f4 ms_cnu0 --neg; $P $X/pwr.py . p4f4q ms_cnu0 --neg   # negative controls, mismatches must be > 0
g++ -O3 -march=native -o fp $X/fp.cpp; g++ -O3 -march=native -o gr $X/gr.cpp
for c in bp8 p4f4 p4f4r; do $P $X/topsyn.py . $c; done; for c in p4f4 p4f4r; do $P $X/genconn.py . $c --check; done; ln -sfn ../p4f4r/top.json top/p4f4q/top.json; for c in p4r p4; do $P $X/genconn.py . $c; done
WT="--wt ms_cnu.l:2,ms_cmem.rd:6,ms_cnu.wr:2,orlane.q:1.5"
$P $X/sweep.py . bp8 "1.08,3.24 2.16,8.64 4.32,12.96" --mv 40 --it 15 --open; $P $X/sweep.py . bp8 "4.32,12.96 8.64,17.28 12.96,25.92" --mv 40 --it 15
$P $X/sweep.py . p4f4 "1.08,3.24 2.16,8.64 4.32,17.28 8.64,25.92 12.96,38.88" --mv 20 --it 12 --open --ldbits 1
for c in p4f4r p4f4q p4r; do $P $X/sweep.py . $c "1.08,9.72" --mv 60 --it 15 --open --suf w --ldbits 1 --fpargs "$WT"; done; $P $X/sweep.py . p4 "2.16,9.72" --mv 20 --it 8 --open --ldbits 1
GRAB=1 $P $X/sweep.py . p4f4 "12.96,38.88" --reuse --it 12 --open --ldbits 1; GRAB=1 $P $X/sweep.py . p4f4r "2.16,25.92" --mv 40 --it 12 --ldbits 1
for t in g2.16_8.64 g4.32_12.96; do $P $X/topsta.py . bp8 $t; $P $X/stagroups.py . bp8 $t; done; for c in p4f4r p4f4q; do $P $X/topsta.py . $c g1.08_9.72w --len 220 --nodpl; $P $X/stagroups.py . $c g1.08_9.72w; done
cp $X/pick.json $X/cases.json .; $P $X/results11.py . $X/..
