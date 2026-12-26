#!/bin/bash
# tune.sh NAME PC START SEED OBJ SECONDS [fixhw=1] : one tuning run -> luts/cand/NAME.lut (skipped if finished)
H=$(cd "$(dirname "$0")/.."; pwd); W=${E12W:-/tmp/claude-0/s/274633766428/scratchpad/e12}; mkdir -p $H/luts/cand; n=$1; [ -e $W/log/$n.done ] && exit; cd $W
case $5 in # RBER points; weights (1/typical iterations, x importance); penalty of an unsolved frame in iterations
 bal) O="--t12ps .002,.004,.006,.008 --t12w .4,.27,.17,.07 --t12lam 30,30,30,30";;
 low) O="--t12ps .002,.004,.006,.0065 --t12w .4,.27,.17,.05 --t12lam 60,60,60,30";;
 esc) O="--t12ps .002,.004,.006,.0075,.0085 --t12w .4,.27,.17,.2,.1 --t12lam 60,60,60,40,40";;
esac
bin/bf12 tune12 --code $H/../e9b-dse-hw/codes/P20.txt --dec lut --lut $3 --pc $2 --lat 2 --iters 20 --chan bsc --p .006 --seed $4 $O --t12frames 4800 --t12resample 250 --t12block 240 --t12max $6 --fixhw ${7:-1} --t12out $W/out/$n.lut > /dev/null 2> $W/log/$n.log && cp $W/out/$n.lut $H/luts/cand/ && touch $W/log/$n.done
