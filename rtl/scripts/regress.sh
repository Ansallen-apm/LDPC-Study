#!/bin/bash
# regress.sh BUILD [JOBS]: builds the benches that are missing in BUILD and runs tb/regress.txt. Exit 0 only if every design run is clean and every negative control
# is caught. m1: the reset gating of the CL2 pipeline removed; m2: min-sum read-out with a fixed rotation. Delete BUILD/<config> to rebuild after an RTL change.
H=$(cd "$(dirname "$0")/.."; pwd); mkdir -p $1; B=$(realpath $1); P=${2:-4}; cd $H; [ -f $B/pool.bin ] || python3 scripts/gen_pool.py tables/P20z.txt $B/pool.bin
mut() { rm -rf $B/$1_src; mkdir -p $B/$1_src; cp -r $H $B/$1_src/rtl; sed -i "$3" $B/$1_src/rtl/src/$2; cmp -s src/$2 $B/$1_src/rtl/src/$2 && { echo "mutant $1 did not apply"; exit 1; }; N=1 NC=1 J=1 bash $B/$1_src/rtl/scripts/sim.sh ldpc_dec $B/$1; }
bld() { [ -x $B/$1/obj/sim ] || case $1 in 11|62) N=${1:0:1} NC=${1:1} bash scripts/sim.sh ldpc_dec $B/$1;; enc) bash scripts/sim.sh ldpc_enc $B/enc;;
  m1) mut m1 bf_top.sv 's/(v2 | ld2) & ~rst/(v2 | ld2)/g';; m2) mut m2 ms_top.sv "s/ lsl <= (lsl == 5'(NS-1)) ? 5'd0 : lsl + 5'd1;//";; esac; }
export J=2; bld 11 & bld 62 & wait; bld m1 & bld m2 & bld enc & wait; export B; L=../experiments/e12-p20-cl2-qlc/luts/CL2_P20_pc8.lut; export L
one() { local o; if [ $1 = enc ]; then o=$(timeout 600 $B/enc/obj/sim tables/P20z.txt $4 $3 $5); else o=$(timeout 600 $B/$1/obj/sim tables/P20z.txt $B/pool.bin $L $2 $3 $4 $5); fi; r=$?
  case $1 in m*) [ $r = 1 ] && s="CAUGHT" || s="NOT-CAUGHT";; *) [ $r = 0 ] && s=PASS || s="FAIL($r)";; esac; echo "$s $1 $(echo "$o" | grep '^{')"; }; export -f one
grep -v '^#' tb/regress.txt | xargs -P$P -L1 bash -c 'one $0 "$@"' | sort -k2,2 -k1,1 > $B/regression.txt; cat $B/regression.txt
n=$(grep -vc '^#' tb/regress.txt); g=$(grep -cE '^(PASS|CAUGHT) ' $B/regression.txt); echo "$g of $n as expected"; [ $g = $n ]
