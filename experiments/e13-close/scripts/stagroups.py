#!/usr/bin/env python3
"""stagroups.py WORK CONFIG TAG: worst setup slack per endpoint port type; writes sta.json
(wns/tns/hold/skew/buffers/tree capacitance if reported)."""
import sys, re, json, collections
W, cfg, tag = sys.argv[1:4]; out = sys.argv[4] if len(sys.argv) > 4 else ''; d = f'{W}/top/{cfg}/{tag}'; L = open(f'{d}/sta{out}.log').read(); I = json.load(open(f'{d}/info.json'))['items']
def name(x): m = re.match(r'm(\d+)/(\w+)', x); return I[int(m[1])]['type']+'.'+m[2] if m else 'control flop'
o = dict(cfg=cfg, tag=tag)
for k in 'ABC':
    s = re.search(rf'=== {k} .*?(?===={""}|=== )', L[L.index(f'=== {k}'):], re.S); s = s[0] if s else ''; ws = re.findall(r'worst slack (\S+)', s); t = re.search(r'tns (\S+)', s); o[k] = dict(setup=float(ws[0]), hold=float(ws[1]) if len(ws) > 1 else None, tns=float(t[1]) if t else None)
sk = re.search(r'=== C.*?Skew\n\S+ \^\s*\n\s*(\S+)\n\S+ \^\s*\n\s*(\S+)\s+(\S+)\s+(\S+)', L, re.S)
if sk: o['skew'] = dict(lat_max=float(sk[1]), lat_min=float(sk[2]), skew=float(sk[4]))
o['worst_endpoints'] = {m[1]: dict(slack=float(m[2]), start=name(m[3])) for m in re.finditer(r'GRP (\S+) (\S+) (\S+)', L)}; o['worst_endpoints'] = dict(sorted(o['worst_endpoints'].items(), key=lambda x: x[1]['slack']))
o['fmax'] = round(1e6/(1000-o['C']['setup'])); m = re.search(r'Inserted (\d+) buffers in', L); o['repeaters'] = int(m[1]) if m else None
m = re.search(r'TREE_fF (\S+)', L)
if m: o['tree_fF'] = float(m[1])
H = o['worst_endpoints'].get('bf_flane.en', {}).get('slack', 0); o['T_min'] = round(max(1000-o['C']['setup'], 1000-2*H), 1); o['fmax'] = round(1e6/o['T_min'])  # flane.en is a half-cycle path
json.dump(o, open(f'{d}/sta{out}.json', 'w'), indent=1); print(json.dumps(o))
