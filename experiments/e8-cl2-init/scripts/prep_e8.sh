#!/bin/bash
# prep_e8.sh E6WORK WORK CODE : links the E6 tools and libraries read-only, adds latch models to the simulation library, makes the tables
set -e; E=$(realpath $1); W=$2; mkdir -p $W/{lib/asap7,gen,dump,sim,res,log}; for x in dl mamba vroot; do ln -sfn $E/$x $W/$x; done; cp $E/vcdcount $W/
ln -sf $E/lib/asap7/sta.lib $E/lib/asap7/syn.lib $W/lib/asap7/; cp $E/lib/asap7/cells.v $W/lib/asap7/cells.v
for k in 1 2 3; do echo "module DHLx${k}_ASAP7_75t_R(CLK, D, Q); input CLK; input D; output Q; reg l; initial l = 0; always @(*) if (CLK) l = D; assign Q = l; specify (CLK => Q) = 1; (D => Q) = 1; endspecify endmodule"; done >> $W/lib/asap7/cells.v
${PY:-python3} "$(dirname "$0")/gen_e8.py" $3 $E/gen/C4_D4.svh $W/gen
