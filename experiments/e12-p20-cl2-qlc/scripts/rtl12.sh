#!/bin/bash
# rtl12.sh NEWLUT : optional. E9b's RTL of bp8 (its existing Verilator build) with the new table loaded through the lut port, against BfRef
W=${E9BW:-/tmp/claude-0/s/274633766428/scratchpad/e9b}; E=$(cd "$(dirname "$0")/../../e9b-dse-hw"; pwd); O=$(cd "$(dirname "$0")/.."; pwd)/data/rtl_bp8.jsonl; [ -s $O ] && exit; ulimit -s unlimited
export OFFS=$W/gen/P20_pc8.offs; cp -r $W/sim/bp8/obj/sim ${E12W:-/tmp/claude-0/s/274633766428/scratchpad/e12}/bin/rtl_bp8; for x in 0.002:60 0.004:60 0.006:80 0.008:300; do ${E12W:-/tmp/claude-0/s/274633766428/scratchpad/e12}/bin/rtl_bp8 $E/codes/P20.txt $W/raw/pool_P20.txt.bin ${x%:*} 4302 ${x#*:} 20 $1 0 0 - >> $O; done; echo RTLEND
