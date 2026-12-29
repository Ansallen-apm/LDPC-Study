# r.sh CFG "rber:frames" SEED ; env RL IR RS
S=/tmp/claude-0/s/274633766428/scratchpad; . $S/e15/env.sh; cd $X/scripts; eval "$($PY units.py $1 $S/e15)"; export PARAMS THR REC CF OFFS; x=$2; O=$S/rstchk/s_$1/obj/sim
if [ $KIND = ms ]; then $O $CODE $POOL ${x%:*} $3 ${x#*:} 7 $QM $QP 0 1 0 -; else $O $CODE $POOL ${x%:*} $3 ${x#*:} 20 $X/../e12-p20-cl2-qlc/luts/CL2_P20_pc8.lut 0 0 -; fi | grep -v '^TG' | sed "s/^/$1 RL=$RL IR=$IR RS=$RS $x /" | grep -oE '.*"frame_errors":[0-9]+'
