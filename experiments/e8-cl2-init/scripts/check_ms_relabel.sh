#!/bin/bash
# check_ms_relabel.sh WORK E6DIR : the E6 min-sum RTL (fallback) with tables of the relabelled matrix C4z.txt against its reference model, on
# relabelled random codewords. Also reports which min-sum tables changed (only the first-iteration shifts are expected to).
set -e; W=$1; E=$2; R=$(cd "$(dirname "$0")/../../.."; pwd); PY=${PY:-python3}; mkdir -p $W/ms
$PY $E/scripts/gen_pkg.py $W/gen/C4z.txt $W/gen/C4z_D4.svh --D 4 > /dev/null
$PY - $W $R <<'P'
import sys, re, numpy as np
W, R = sys.argv[1:]; off = list(map(int, open(f'{W}/gen/offs.txt').read().split())); Z = 256; b = open(f'{R}/experiments/e1-fast-bf/raw/pool_C4.txt.bin', 'rb').read(); x = np.frombuffer(b[4:], np.uint8).reshape(-1, len(off), Z)
open(f'{W}/ms/pool_z.bin', 'wb').write(b[:4]+np.stack([np.roll(x[:, c], -off[c], axis=1) for c in range(len(off))], 1).tobytes())
T = lambda f: dict(re.findall(r'(?m)^localparam (.*?) = (.*);$', open(f).read())); a, z = T(f'{W}/gen/C4_b.svh'), T(f'{W}/gen/C4z_D4.svh'); print('min-sum tables that differ:', [k.split()[-1] for k in z if 'MS_' in k and a[k] != z[k]])
P
PARAMS="" $E/scripts/build_sim.sh ms $W/gen/C4z_D4.svh $W/sim/ms_z >&2
for x in 0.004:20 0.006:20; do $W/sim/ms_z/obj/sim $W/gen/C4z.txt $W/ms/pool_z.bin ${x%:*} 2026 ${x#*:} 7 0 4 6 12 1 0 0 -; done
