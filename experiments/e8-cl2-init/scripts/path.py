#!/usr/bin/env python3
"""path.py WORK : timing of the register-to-register paths that cross sampled units (rtl/bf_path.sv), synthesis and placement estimate only.
Wires between units are not included. Prints slack at a 1 ns clock with 50% duty for several abc delay targets."""
import sys, os, re, subprocess
W = os.path.abspath(sys.argv[1]); ab = [float(x) for x in (sys.argv[2] if len(sys.argv) > 2 else '.55,.3').split(',')]; pick = sys.argv[3].split(',') if len(sys.argv) > 3 else None; orfs = os.environ.get('ORFS', W+'/../git/orfs')
sys.argv = ['flow.py', 'asap7', 'bf0', W, '--orfs', orfs]; import flow
P = {'wr_e6': ('path_wr', dict(LATCH=0)), 'wr_g': ('path_wr', dict(LATCH=1, ISO=1)), 'wr_r': ('path_wr', dict(LATCH=1, ISO=1, ORD=2)), 'wr_d': ('path_wr', dict(LATCH=1, DMX=1, ISO=1, ORD=2, OM=1)),
     'rd_e6': ('path_rd', dict(ISO=0)), 'rd_g': ('path_rd', dict(ISO=1)), 'rd_r': ('path_rd', dict(ISO=1, ORD=2))}
for n, (m, par) in P.items():
    if pick and n not in pick: continue
    for x in ab:
        d = f'{W}/impl/path/{n}_{x}'; os.makedirs(d, exist_ok=True); u = dict(mod=m, par=dict(Z=256, N=7, **par), abcd=x)
        if not os.path.exists(f'{d}/unit.sdf'): flow.synth(u, d); flow.place(u, d)
        s = re.findall(r'worst slack (\S+)', open(f'{d}/place.log').read()); lat = ''
        if par.get('LATCH'): # register-to-register slack through the transparent latches (the worst slack above may be a latch setup, which can borrow)
            open(f'{d}/s.tcl', 'w').write(f"{flow.loadlef()}read_liberty {flow.L}/sta.lib\nread_db {d}/unit.odb\ncreate_clock -name c -period 1000 [get_ports clk]\nsource {flow.PL}/setRC.tcl\nestimate_parasitics -placement\n"
                "foreach k {CLK D} {report_checks -path_delay max -digits 1 -format full -through [get_pins *u_l.*/$k] -through [get_pins *u_l.*/Q]}\nexit\n")
            flow.run([flow.OR, '-no_splash', '-exit', f'{d}/s.tcl'], f'{d}/s.log', env=flow.env); lat = re.findall(r'(\S+)\s+slack', open(f'{d}/s.log').read())
        print(n, 'abc target', x, 'worst_slack_ps', s, 'slack_through_latch', lat, 'area', re.findall(r'Design area (\S+)', open(f'{d}/place.log').read())[-1], flush=True)
