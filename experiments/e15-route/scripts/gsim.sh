# gsim.sh CFG DIR SEED "rber:frames.." OUT
. $W/env.sh; cd $X/scripts; eval "$($PY units.py $1 $OLDPWD)"; export PARAMS THR REC CF OFFS; cd - >/dev/null
for x in $4; do if [ $KIND = ms ]; then $2/obj/sim $CODE $POOL ${x%:*} $3 ${x#*:} 7 $QM $QP 0 1 0 -; else $2/obj/sim $CODE $POOL ${x%:*} $3 ${x#*:} 20 ${LUT:-$X/../e9b-dse-hw/CL2_pc8.lut} 0 0 -; fi | sed "s/^{/{\"config\":\"$1\",\"netlist\":\"placed top\",/" | grep -v '^TG' | tee -a $5; done
