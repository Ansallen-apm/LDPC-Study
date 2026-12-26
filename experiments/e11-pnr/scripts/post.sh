#!/bin/bash
# post.sh WORK: boundary timing (unitlib.py) and power with gate/RTL comparison (pwr.py) of every routed unit that does not have them yet
W=$1; H=$(cd "$(dirname "$0")"; pwd); PY=${PY:-$W/../venv/bin/python}; cd $W
for x in $(cat $H/unit_list.txt) p4:ms_cnu0 p4f4q:ms_lane4 p4f4q:ms_col37 p4f4q:ms_col35 p4f4q:ms_cmem0 p4r:ms_cnu0 p4r:ms_cmem0 p4f4r:ms_cnu0 p4f4r:ms_cmem0; do c=${x%:*}; u=${x#*:}; [ -f impl/$c/$u/done ] || continue
  [ impl/$c/$u/bnd.json -nt impl/$c/$u/route.odb ] || $PY $H/unitlib.py . $c $u; ls rt/$c/$u/*_pwr.log >/dev/null 2>&1 || $PY $H/pwr.py . $c $u; done
