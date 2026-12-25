#!/bin/bash
# build_sim.sh CODE(P20|C4-orth) OUTDIR [gen10 options] : Verilator model of e10_core with tb/tb_core.cpp. Needs W (work directory), PY, VROOT as in reproduce.sh
set -e; H=$(cd "$(dirname "$0")/.."; pwd); C=$1; O=$2; shift 2; mkdir -p $O; case $C in P20) F=$H/../e9b-dse-hw/codes/P20.txt;; *) F=$H/../../sim/codes/$C.txt;; esac
$PY $H/scripts/gen10.py $F $H/tables/$C.banks $H/tables/$C.cw.hex $O "$@"
[ -n "$VROOT" ] && export VERILATOR_ROOT=$VROOT PATH=$VROOT/bin:$PATH
verilator --cc --exe --build -j 1 -O3 --x-assign fast --x-initial fast --noassert -Wno-fatal -Wno-WIDTH -Wno-UNUSED -Wno-UNOPTFLAT -Wno-lint --unroll-count 4096 --hierarchical $VARGS -MAKEFLAGS "OPT_FAST=-O1 OPT_SLOW=-O0" --prefix Vtop --top-module ${TOP:-e10_core} -I$O -I$H/rtl --Mdir $O/obj \
  -CFLAGS "-DSEGN=${SEG:-4} -std=c++17 -march=native -w -I$H/sw -I$H/tb $CF" $H/rtl/e9b_common.sv $H/rtl/e9b_ms_units.sv $H/rtl/e10_gen.sv $H/rtl/e10_dec.sv $H/rtl/e10_core.sv $XV $H/tb/${TB:-tb_core.cpp} -o sim > $O/build.log 2>&1 || { grep -E "rror" $O/build.log | head -30; exit 1; }
echo $O/obj/sim
