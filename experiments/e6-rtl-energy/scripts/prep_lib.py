#!/usr/bin/env python3
"""prep_lib.py asap7|nangate45 PLATFORM_DIR OUTDIR: merge the platform's typical NLDM libraries into sta.lib (all cells), syn.lib (cells
yosys may use) and cells.v (functional Verilog with specify paths, generated from the Liberty functions, for gate-level simulation)."""
import sys, re, gzip, glob, os
plat, P, O = sys.argv[1:4]; os.makedirs(O, exist_ok=True)
vt = os.environ.get('VT', 'RVT'); cor = os.environ.get('CORNER', 'TT')
if plat == 'asap7':
    fs = []
    for k in ('SIMPLE', 'INVBUF', 'AO', 'OA', 'SEQ'): fs.append(sorted(f for f in glob.glob(f'{P}/lib/NLDM/asap7sc7p5t_{k}_{vt}_{cor}_nldm_*') if '250407' not in f)[0])
    bad = re.compile(r'x1p|xp|SDF|ICG|DLL|DHL|ASR|DFFL|TIE|FILL|DECAP|TAP|CK|x1[0-9]|x2[0-9]|DFFHQNx[23]|DFFHQx4|HB\dx|FAx1|HAxp')
else:
    fs = [f'{P}/lib/NangateOpenCellLibrary_typical.lib']
    bad = re.compile(r'SDFF|CLKGATE|DLL|DLH|DFF[RS]|TINV|TBUF|ANTENNA|FILL|LOGIC|CLKBUF|DFF_X2|_X16|_X32|TAPCELL|TLAT|FA_X1|HA_X1')
def blocks(t):
    """split a library into header and top-level cell groups"""
    i = [m.start() for m in re.finditer(r'(?m)^\s*cell\s*\(', t)]; out = []
    for s in i:
        d = 0; j = t.index('{', s)
        for m in re.finditer(r'[{}]', t[j:]):
            d += 1 if m.group() == '{' else -1
            if d == 0: out.append(t[s:j+m.end()]); break
    return t[:i[0]], out
hd = ''; cells = []; tmpl = set()
for f in fs:
    t = (gzip.open(f, 'rt') if f.endswith('gz') else open(f)).read(); t = re.sub(r'/\*.*?\*/', '', t, flags=re.S); h, c = blocks(t)
    if not hd: hd = h; tmpl = set(re.findall(r'(\w+_template)\s*\((.*?)\)', h))
    else:
        for m in re.finditer(r'(?ms)^\s*(\w+_template)\s*\((.*?)\)\s*\{.*?\n\s*\}', h):
            if (m[1], m[2]) not in tmpl: tmpl.add((m[1], m[2])); hd += m[0] + '\n'
    cells += c
name = lambda c: re.match(r'\s*cell\s*\(\s*"?(\w+)"?', c)[1]
open(f'{O}/sta.lib', 'w').write(hd + '\n'.join(cells) + '\n}\n'); good = [c for c in cells if not bad.search(name(c))]
open(f'{O}/syn.lib', 'w').write(hd + '\n'.join(good) + '\n}\n')
def fn(s): return s.replace('!', '~').replace('*', '&').replace('+', '|')
v = ['`timescale 1ps/1fs']
for c in cells:
    n = name(c); pins = []
    for m in re.finditer(r'(?m)^\s*pin\s*\(\s*"?(\w+)"?\s*\)', c):
        d = 0; j = c.index('{', m.start())
        for q in re.finditer(r'[{}]', c[j:]):
            d += 1 if q.group() == '{' else -1
            if d == 0: b = c[j:j+q.end()]; break
        dr = re.search(r'direction\s*:\s*"?(\w+)', b); f = re.search(r'(?m)^\s*function\s*:\s*"(.*?)"', b); pins.append((m[1], dr[1] if dr else '?', f[1] if f else None))
    I = [p[0] for p in pins if p[1] == 'input']; Q = [p for p in pins if p[1] == 'output']
    if not Q: continue
    ck = {'CLK', 'CK'} & set(I); s = f"module {n}({', '.join(I+[q[0] for q in Q])}); " + ''.join(f'input {i}; ' for i in I) + ''.join(f'output {q[0]}; ' for q in Q)
    if 'ICG' in n or 'CLKGATE' in n:
        k = list(ck)[0]; e = '|'.join(i for i in I if i != k); s += f"reg l; initial l = 0; always @(*) if (!{k}) l = {e}; assign {Q[0][0]} = l & {k}; "
    elif re.search(r'(?m)^\s*ff\s*\(', c):
        nx = re.search(r'next_state\s*:\s*"(.*?)"', c)[1]; co = re.search(r'clocked_on\s*:\s*"(.*?)"', c)[1]
        st, sn = re.search(r'(?m)^\s*ff\s*\(\s*"?(\w+)"?\s*,\s*"?(\w+)"?', c).groups()
        s += f"reg {st}; initial {st} = {1 if '!' in nx else 0}; wire {sn} = ~{st}; always @({'negedge' if '!' in co else 'posedge'} {list(ck)[0]}) {st} <= {fn(nx)}; " + ''.join(f'assign {q[0]} = {fn(q[2])}; ' for q in Q)
        if re.search(r'clear|preset', c): continue
    elif re.search(r'(?m)^\s*latch\s*\(', c) or any(q[2] is None for q in Q): continue
    else: s += ''.join(f'assign {q[0]} = {fn(q[2])}; ' if q[2] not in '01' else f"assign {q[0]} = 1'b{q[2]}; " for q in Q)
    if I:
        s += 'specify ' + ''.join(f'({i} => {q[0]}) = 1; ' for q in Q for i in I if not (re.search(r'(?m)^\s*ff\s*\(', c) or 'ICG' in n or 'CLKGATE' in n) or i in ck) + 'endspecify '
    v.append(s + 'endmodule')
open(f'{O}/cells.v', 'w').write('\n'.join(v) + '\n'); print(plat, len(cells), 'cells', len(good), 'for synthesis', ' '.join(name(c) for c in good)[:3000])
