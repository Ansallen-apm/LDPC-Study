#!/bin/bash
# units.sh WORK [LIST]: route all units of the list (default below), resumable (finished units are skipped). Thread count: file WORK/threads (default 1).
W=$1; H=$(cd "$(dirname "$0")"; pwd); PY=${PY:-$W/../venv/bin/python}
while read x; do [ -z "$x" ] && continue
  [ -f $W/impl/${x%:*}/${x#*:}/done ] || $PY $H/pnr.py $W $x --thr $(cat $W/threads 2>/dev/null || echo 1) $(grep "^$x " $H/unit_opts.txt 2>/dev/null | cut -d' ' -f2-); done < ${2:-$H/unit_list.txt}
