#!/bin/bash
# synth.sh TABDIR OUTDIR [TOP] : yosys synth_xilinx -family xcup (UltraScale+), out of context, hierarchy kept, no place-and-route
set -e; ulimit -f 2000000  # no file above 2 GB (an ltp pass once filled the disk)
H=$(cd "$(dirname "$0")/.."; pwd); T=$(realpath $1); O=$2; TOP=${3:-e10_core}; mkdir -p $O; O=$(realpath $O); cd $T
cat > $O/syn.ys <<Y
read_verilog -sv -I. -I$H/rtl $H/rtl/e9b_common.sv $H/rtl/e9b_ms_units.sv $H/rtl/e10_gen.sv $H/rtl/e10_dec.sv $H/rtl/e10_core.sv
hierarchy -check -top $TOP
# units that repeat are kept as modules (each is mapped once and counted per instance); everything below them is flattened
setattr -mod -set keep_hierarchy 1 *ms_cnu* *e10_lane* *e10_seg* e10_speck e10_gap e10_keys *e10_fbuf* *e10_bram* *e10_dec* *e10_core*
synth_xilinx -family xcup -top $TOP -flatten $SYNARG
tee -o $O/stat.json stat -json
tee -o $O/stat.txt stat -tech xilinx
write_verilog -noattr $O/net.v
Y
S0=$SECONDS; yosys -q -l $O/yosys.log $O/syn.ys > $O/out.txt 2>&1 || { tail -5 $O/out.txt; exit 1; }; echo "sec $((SECONDS-S0))"
