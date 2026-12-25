#!/bin/bash
# Reproduces the simulation results. W: work directory, PY: python3 with numpy+scipy, VROOT: Verilator root usable with --hierarchical (see E9b), AVX-512 VBMI host.
set -e; H=$(cd "$(dirname "$0")/.."; pwd); R=$(cd $H/../..; pwd); : ${W:?} ${PY:=python3}; export PY VROOT; mkdir -p $W; ulimit -s unlimited; cd $H
# bank tables and codewords are stored in tables/; to redo them: scripts/bank.py CODE 4 44 out.npy (search from 44 banks downwards), sw/mkcw
for f in mc replay gentest fakecore; do g++ -O3 -march=native -w -std=c++17 -Isw -Itb -pthread -o $W/$f sw/$f.cpp; done
# V4 generator statistics, V5 FER against sim/ldpcsim
for s in 40101 40102 40103; do $W/gentest $R P20 0.0075 4e6 $s; done > $W/gentest.jsonl; for s in 40201 40202 40203; do $W/gentest $R C4-orth 0.0055 4e6 $s; done >> $W/gentest.jsonl
for f in tailtest; do g++ -O3 -march=native -w -std=c++17 -Isw -Itb -pthread -o $W/$f sw/$f.cpp; done; $W/tailtest $R P20 0.0075 2e7 40301; $W/gentest $R C4-orth 0.0055 2e7 40302   # follow-ups 1 and 2 of PREREG.md
$PY sw/fer_compare.py $W/mc $W/fer_compare.jsonl 0.067526:0.015543:0.003727
# V1, V2 RTL against the models
scripts/build_sim.sh P20 $W/s_P20; (cd $W/s_P20; ./obj/sim $R P20 p=0.0117 frames=1000 seed=50101 scalar=1000; ./obj/sim $R P20 p=0.0104 frames=1000 seed=50102 base=4294966796 cap=65535; ./obj/sim $R P20 soft=0.066:0.0145:0.0035 frames=300 seed=50104
  ./obj/sim $R P20 p=0.0040 frames=1100 seed=50201 inj=769 cap=65535; ./obj/sim $R P20 p=0.0040 frames=60 seed=50202 inj=2 cap=65535 || echo "mismatch expected: stuck-at fault"; ./obj/sim $R P20 p=0.0040 frames=600 seed=50203 nohalt=1; ./obj/sim $R P20 p=0.0040 frames=1100 seed=50204 slowpop=30000)
scripts/build_sim.sh C4-orth $W/s_C4o; (cd $W/s_C4o; ./obj/sim $R C4-orth p=0.0090 frames=1000 seed=50111 scalar=1000)
scripts/build_sim.sh P20 $W/s_f8 --FO 8 --CX 4; (cd $W/s_f8; ./obj/sim $R P20 p=0.0112 frames=200 seed=50121); scripts/build_sim.sh P20 $W/s_f2 --FO 2 --CX 8; (cd $W/s_f2; ./obj/sim $R P20 p=0.0112 frames=200 seed=50122)
TOP=tb_uart XV="$H/rtl/e10_top.sv $H/tb/tb_tops.sv" CF="-DUARTTB -DDIVN=4" scripts/build_sim.sh P20 $W/s_uart; (cd $W/s_uart; ./obj/sim $R P20 p=0.0112 frames=30 seed=50131)
TOP=tb_axil XV="$H/rtl/e10_top.sv $H/tb/tb_tops.sv" CF="-DAXITB -DCORE_ID=1 -DRBIT=1" scripts/build_sim.sh P20 $W/s_axi; (cd $W/s_axi; ./obj/sim $R P20 p=0.0112 frames=30 seed=50132)
# host script against the software stand-in
$PY sw/host.py --dev "pipe:$W/fakecore $R P20 2" --log $W/h.jsonl --code P20 --rber 0.0102 --frames 8000 --chunk 4000 --golden 1000 --key-seed 5 --mc $W/mc --poll 0
# synthesis (about 8 minutes and 5 GB each for F=4)
for f in "4 4" "8 4" "2 8"; do set -- $f; mkdir -p $W/t_$1; $PY scripts/gen10.py ../e9b-dse-hw/codes/P20.txt tables/P20.banks tables/P20.cw.hex $W/t_$1 --FO $1 --CX $2; scripts/synth.sh $W/t_$1 $W/y_$1; done
mkdir -p $W/t_c4; $PY scripts/gen10.py ../../sim/codes/C4-orth.txt tables/C4-orth.banks tables/C4-orth.cw.hex $W/t_c4 --FO 4 --CX 4; scripts/synth.sh $W/t_c4 $W/y_c4
mkdir -p $W/nl; scripts/netlist_check.sh $W/t_4 $W/nl
$PY scripts/synstat.py "P20 F=8=$W/y_8:8" "P20 F=4=$W/y_4:4" "P20 F=2=$W/y_2:2" "C4-orth F=4=$W/y_c4:4" > $W/synth.json; echo "plan: copy synth.json to results/ and run scripts/plan.py"
