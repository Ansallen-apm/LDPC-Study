#!/usr/bin/env python3
"""params.py CONFIG : shell assignments used by dump.sh and verify.sh (RTL parameter list, table for the reference model, geometry)."""
import sys; from units import *
c = CFG[sys.argv[1]]; t = tabpar(c); P = c['PIPE']; I = dict(QM=c['QM'], QP=c['QP'], NUM=c['NUM'], SM=c['SM'], PIPE_P=P[0], PIPE_Q=P[1], PIPE_M=P[2], NT=t['NT'], RB=t.get('RB', c['QM']-1), PTREE=t.get('PTREE', 0), TREE=t.get('TREE', 0), PIPE_X=t.get('PIPE_X', 0))
s = ', '.join(f'{k} = {v}' for k, v in I.items()) + f", parameter [39:0] THR = {t.get('THR', 0)}, parameter [31:0] REC = {t.get('REC', 0)}"
th, rc = TABLES.get(c.get('TAB'), ([], []))
print(f'PARAMS="{s}"; TAB={c["tab"]}; QM={c["QM"]}; QP={c["QP"]}; NUM={c["NUM"]}; SM={c["SM"]}; DEPTH={1+sum(P)+I["PIPE_X"]}; THR={",".join(map(str, th))}; REC={",".join(map(str, rc))}')
