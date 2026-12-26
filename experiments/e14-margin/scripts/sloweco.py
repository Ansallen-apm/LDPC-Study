#!/usr/bin/env python3
"""sloweco.py WORK CFG TAG IN.odb OUTSUFFIX [--rc 1.1] [--sm 20] [--n 8] [--T 1000]: slew-only repair of a finished placement with explicit max-slew limits on every pin, macro
inputs included (E14, p4f4d run 5, extra after the limit). Only repair_design and legalisation; no setup, hold or clock-tree step. Reuses the header of the topsta.py script of IN."""
import argparse, os, re, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import maclib
a = argparse.ArgumentParser()
for x in ('work', 'cfg', 'tag', 'odb', 'out'): a.add_argument(x)
a.add_argument('--rc', default='1.1'); a.add_argument('--sm', type=int, default=20); a.add_argument('--n', type=int, default=8); a.add_argument('--T', type=float, default=1000); a = a.parse_args(); W = os.path.abspath(a.work)
d = f'{W}/top/{a.cfg}/{a.tag}'; o = f'{d}/sta{a.out}'; b = f'{d}/{a.odb}'[:-4]; assert o != b
maclib.write(W, a.cfg, d, a.T, o+'.lib'); s = open(b+'.tcl').read(); h = s[:s.index('read_verilog ')].replace(b+'.', o+'.'); h = '\n'.join(l for l in h.split('\n') if not l.startswith('read_lef'))
sdc = s[s.index('create_clock '):s.index('initialize_floorplan')]; tail = s[s.index('puts "=== CHECK"'):].replace(b+'.odb', o+'.odb')
t = h+f'read_db {b}.odb\n'+sdc+f'''set_max_transition 320 [current_design]
set_propagated_clock [get_clocks c]
use {{BUFx12f}}
rc {a.rc}; estimate_parasitics -placement; rep "S before"
for {{set k 0}} {{$k < {a.n}}} {{incr k}} {{ if {{$::viol == 0}} break; catch {{rsz::repair_design_cmd 0 {a.sm} {a.sm} 0}} e; puts $e; own_legal; estimate_parasitics -placement; rep "S.$k" }}
'''+tail
open(o+'.tcl', 'w').write(t); sys.exit(subprocess.run([f'{W}/or.sh', o+'.tcl', o+'.log']).returncode)
