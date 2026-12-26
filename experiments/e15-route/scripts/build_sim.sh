#!/bin/bash
# build_sim.sh ms|bf TABLE.svh OUTDIR [verilator args, e.g. +define+DUMP]; PARAMS='QM = 3, ...' replaces the top's parameter list   (single threaded)
set -e; H=$(cd "$(dirname "$0")/.."; pwd); K=$1; T=$(realpath "$2"); O=$3; shift 3; rm -rf "$O"; mkdir -p "$O"; cp "$T" "$O/code_pkg.svh"; O=$(realpath "$O")
[ -n "$PARAMS" ] && echo "\`define ${K^^}_PARAMS $PARAMS" >> "$O/code_pkg.svh"
[ -n "$DUMPSVH" ] && cp "$DUMPSVH" "$O/${K}_dump.svh"
# hierarchical builds need a VERILATOR_ROOT that contains verilator_bin (Debian splits it); set VROOT to such a copy
[ -n "$VROOT" ] && export VERILATOR_ROOT="$VROOT" PATH="$VROOT/bin:$PATH"
verilator --cc --exe --build -j 1 -O3 --x-assign fast --x-initial fast --noassert -Wno-fatal -Wno-WIDTH -Wno-UNUSED -Wno-UNOPTFLAT -Wno-TIMESCALEMOD -Wno-lint --unroll-count 4096 --hierarchical -MAKEFLAGS "OPT_FAST=-O1 OPT_SLOW=-O0" --top-module ${K}_top \
  -I"$O" -I"$H/rtl" --Mdir "$O/obj" -CFLAGS "-std=c++17 -march=native -w -I$H/tb $CF" "$@" "$H/rtl/common.sv" "$H/rtl/${K}_units.sv" "$H/rtl/${K}_top.sv" "$H/tb/tb_$K.cpp" -o sim > "$O/build.log" 2>&1 || { tail -40 "$O/build.log"; exit 1; }
echo "$O/obj/sim"
