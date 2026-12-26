#!/bin/bash
# exploratory items (PREREG change 2); starts after the waterfalls
cd "$(dirname "$0")"; export E12W=${E12W:-/tmp/claude-0/s/274633766428/scratchpad/e12}; PY=${PY:-/tmp/claude-0/s/274633766428/scratchpad/venv/bin/python}; H=$(cd ..; pwd); L=$E12W/log; E=$(cd ../../e9b-dse-hw; pwd)
until grep -q WFEND $L/qwf.out; do sleep 5; done
$PY - <<'P'
from cl2_12 import *
N=H+'/luts/CL2_P20_pc8.lut';multi('refchk',[OLD[8],N],8,.008,12000,4303,refchk=200)
P
for t in $E/CL2_pc8.lut $H/luts/CL2_P20_pc8.lut; do o=$H/data/sweep1_$(basename $t .lut).jsonl; [ -s $o ] || (cd $E12W; bin/bf12 sweep1 --code $E/codes/P20.txt --dec lut --lut $t --pc 8 --lat 2 --iters 20 --chan bsc --p .006 --t12ps .002,.004,.006 --t12frames 3000 --seed 7401 > $o.tmp && mv $o.tmp $o); done
./tune.sh p8_free_78 8 $H/luts/cand/p8_free_77.lut 78 low 480 0
$PY - <<'P'
from cl2_12 import *
L=[OLD[8]]+[f'{H}/luts/cand/p8_free_{k}.lut' for k in(77,78)];rows=[]
for r in(.002,.004,.006,.008): rows+=multi('screenfree',L,8,r,20000,4101)
t=table(rows,'CL2_pc8.lut');b=[x for x in t][0];print('free winner',b,flush=True)
for r,n in((.002,1e5),(.004,1e5),(.006,2e5),(.007,5e4),(.008,5e4)): multi('finalfree',[OLD[8],f'{H}/luts/cand/{b}'],8,r,int(n),4301,chunk=100000)
P
echo Q3END
