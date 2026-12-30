#!/bin/bash
# sim.sh TOP OUTDIR [verilator args]: TOP = ldpc_dec (env N, NC, default 6 2) | ldpc_enc (env R, default 2). Verilator 5; random initial values (x-initial unique).
set -e; H=$(cd "$(dirname "$0")/.."; pwd); T=$1; O=$(realpath -m $2); shift 2; mkdir -p $O; N=${N:-6}; NC=${NC:-2}; R=${R:-2}
[ -n "$VROOT" ] && export VERILATOR_ROOT="$VROOT" PATH="$VROOT/bin:$PATH" # hierarchical builds need a VERILATOR_ROOT that contains verilator_bin (Debian splits it)
case $T in ldpc_dec) G="-DLDPC_N=$N -DLDPC_NC=$NC"; F="common bf_units bf_top ms_units ms_top rst_sync cl2_eng ms_eng ldpc_dec"; B=tb_dec; HI="--hierarchical $H/scripts/hier.vlt";; ldpc_enc) G="-GR=$R"; F="common rst_sync ldpc_enc"; B=tb_enc; HI=;; esac
verilator --cc --exe --build -j ${J:-2} -O3 --x-assign unique --x-initial unique --noassert -Wno-fatal -Wno-WIDTH -Wno-UNUSED -Wno-UNOPTFLAT -Wno-TIMESCALEMOD -Wno-lint --unroll-count 4096 --output-split 8000 --output-split-cfuncs 1000 $HI -MAKEFLAGS "OPT_FAST=-O1 OPT_SLOW=-O0" --top-module $T $G \
 -I$H/tables -I$H/src --Mdir $O/obj -CFLAGS "-std=c++17 -O2 -march=native -w -I$H/tb -DNENG=$N -DNCH=$NC" "$@" $(for f in $F; do echo $H/src/$f.sv; done) $H/tb/$B.cpp -o sim > $O/build.log 2>&1 || { grep -E "Error|error" $O/build.log | head -20; exit 1; }
find $O/obj -type f \( -name "*.gch" -o -name "*.o" -o -name "*.a" \) -delete # about 1 GB per decoder build
echo $O/obj/sim
