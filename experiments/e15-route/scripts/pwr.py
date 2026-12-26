#!/usr/bin/env python3
"""pwr.py WORK CONFIG UNIT [--neg]: power of a routed unit with the recorded RTL stimulus of E9b. The gate-level simulation of the routed netlist (clock tree
included, SDF from the extracted parasitics) is compared with the RTL outputs; OpenSTA power uses the SPEF. --neg: negative control, one cell of the
netlist is replaced by a wrong function and the comparison must fail. Results in WORK/rt/CONFIG/UNIT (same files as flow.py)."""
import sys, os, re, subprocess, shutil, glob
W = os.path.abspath(sys.argv[1]); cfg, unit = sys.argv[2:4]; H = os.path.dirname(os.path.abspath(__file__)); neg = '--neg' in sys.argv
src = f'{W}/impl/{cfg}/{unit}'; base = 'rt_neg' if neg else 'rt'; d = f'{W}/{base}/{cfg}/{unit}'; os.makedirs(d, exist_ok=True)
from units import *
def ln(a, b): (os.path.lexists(b) and os.remove(b)); os.symlink(a, b)
ln(f'{src}/route.odb', f'{d}/unit.odb'); ln(f'{src}/route.sdf', f'{d}/unit.sdf'); ln(f'{src}/route.spef', f'{d}/unit.spef')
v = open(f'{src}/route.v').read(); v = re.sub(r'(?m)^\s*(FILLER|DECAP|TAPCELL)\w*\s[^;]*;\n', '', v)
if neg:  # swap one 2-input gate in the middle of the netlist: AND2 -> OR2, NAND2 -> NOR2 or AO22 -> OA22
    for a_, b_ in ((r'\bAO22x1_', 'OA22x2_'), (r'\bAND2x2_', 'OR2x2_'), (r'\bNAND2x1_', 'NOR2x1_')):
        m = list(re.finditer(a_, v))
        if m: q = m[len(m)//2]; v = v[:q.start()]+b_+v[q.end():]; print('negative control:', a_, '->', b_, v[q.start():q.start()+90].replace('\n', ' ')); break
open(f'{d}/unit.v', 'w').write(v); shutil.copy(f'{src}/rcx.log', f'{d}/place.log')
C9 = {'bp8d': 'bp8', 'p4f4d': 'p4f4'}.get(cfg, cfg); U = units(CFG[cfg], W)[0]; names = [n for n, u in U.items() if u.get('same', n) == unit or (os.path.exists(f'{W}/../e9b/impl/asap7/{C9}/{n}/syn.v') and os.path.exists(f'{W}/../e9b/impl/asap7/{C9}/{unit}/syn.v') and open(f'{W}/../e9b/impl/asap7/{C9}/{n}/syn.v').read() == open(f'{W}/../e9b/impl/asap7/{C9}/{unit}/syn.v').read())]
for n in names:  # units with identical netlists but their own stimulus use the same layout
    b = U[n].get('same', n)
    if b != unit:
        os.makedirs(f'{W}/{base}/{cfg}/{b}', exist_ok=True)
        for x in ('unit.odb', 'unit.sdf', 'unit.spef'): ln(f'{src}/route.{x.split(".")[1]}', f'{W}/{base}/{cfg}/{b}/{x}')
        shutil.copy(f'{d}/unit.v', f'{W}/{base}/{cfg}/{b}/unit.v'); shutil.copy(f'{src}/rcx.log', f'{W}/{base}/{cfg}/{b}/place.log')
if neg: names = names[:1]
sys.exit(subprocess.run([sys.executable, f'{H}/flow.py', 'asap7', cfg, W, '--rber', '0.004', '--dir', base, '--units', ','.join(names)], env=dict(os.environ, ORFS=f'{W}/../git/orfs')).returncode)
