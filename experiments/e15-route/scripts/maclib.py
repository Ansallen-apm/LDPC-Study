"""maclib.py: Liberty model of the macros of one floorplan from the measured tables of the routed units (unitlib.py), for a given clock period.
Setup and hold: tables over clock slew and data slew. Outputs: two clock arcs per pin (latest and earliest arrival), tables over clock slew and load, measured
output slew. Paths through a unit: combinational arcs over input slew and load. bf_flane is transparent in the low clock phase: its clock-to-output arrival and
the setup of its enable move with half the period, and d/sh/sel must arrive before the latch closes."""
import json, re, os
SEQ = lambda v: ', '.join(f'{x:.2f}' for x in v)
def write(W, cfg, d, T, path):
    I = json.load(open(f'{d}/info.json')); lef = open(f'{d}/macros.lef').read(); types = set(); cells = ''; tpl = {}
    HD = 'library (macros) {\n technology (cmos); delay_model : table_lookup; time_unit : "1ps"; voltage_unit : "1V"; current_unit : "1mA"; capacitive_load_unit (1, ff); pulling_resistance_unit : "1kohm"; leakage_power_unit : "1pW"; nom_process : 1; nom_voltage : 0.7; nom_temperature : 25;\n default_max_transition : 320; slew_lower_threshold_pct_rise : 10; slew_upper_threshold_pct_rise : 90; slew_lower_threshold_pct_fall : 10; slew_upper_threshold_pct_fall : 90; input_threshold_pct_rise : 50; input_threshold_pct_fall : 50; output_threshold_pct_rise : 50; output_threshold_pct_fall : 50;\n'
    for mm in re.finditer(r'MACRO (\S+)\n(.*?)END \1\n', lef, re.S):
        nm, body = mm[1], mm[2]; u = I['masters'][nm]['unit']; B = json.load(open(f'{W}/impl/{cfg}/{u}/bnd.json')); DS, CS, LD = B['DS'], B['CS'], B['LD']; fl = u.startswith('bf_flane'); dT = T/2-500
        HDR = f' lu_table_template (tc) {{ variable_1 : input_net_transition; variable_2 : total_output_net_capacitance; index_1 ("{SEQ(CS)}"); index_2 ("{SEQ(LD)}"); }}\n lu_table_template (td) {{ variable_1 : input_net_transition; variable_2 : total_output_net_capacitance; index_1 ("{SEQ(DS)}"); index_2 ("{SEQ(LD)}"); }}\n lu_table_template (tk) {{ variable_1 : related_pin_transition; variable_2 : constrained_pin_transition; index_1 ("{SEQ(CS)}"); index_2 ("{SEQ(DS)}"); }}\n'
        bus = {}; base = lambda p: p.split('[')[0]
        for pm in re.finditer(r' PIN (\S+)\n  DIRECTION (\w+)', body): bus.setdefault(base(pm[1]), []).append((pm[1], pm[2]))
        worst = {}  # for the pins of wider siblings: worst value of the bus
        for k, v in B['inp'].items():
            q = worst.setdefault(base(k), [[[-1e9]*len(DS) for _ in CS] for _ in (0, 1)])
            for a in (0, 1):
                for i in range(len(CS)):
                    for j in range(len(DS)):
                        if v[a][i][j] is not None: q[a][i][j] = max(q[a][i][j], v[a][i][j])
        wout = {b: max((v for k, v in B['out'].items() if base(k) == b), key=lambda v: v[0][0][0]) for b in {base(k) for k in B['out']}}; wtr = {b: B['tr'][next(k for k in B['tr'] if base(k) == b)] for b in wout}
        wmin = {b: min(v[1][0][0] for k, v in B['out'].items() if base(k) == b and v[1][0][0] is not None) for b in wout}
        thru = {}
        for b, v in B['thru'].items():
            if b == 'lut': continue  # static
            for o, x in v.items(): q = thru.setdefault(base(o), {}).setdefault(b, x[:]); thru[base(o)][b] = [max(s, t) for s, t in zip(q, x)]
        cells += f' cell ({nm}) {{ area : {I["masters"][nm]["cell"]:.1f}; is_macro_cell : true; interface_timing : true;\n'
        tab = lambda n, t, rows: f'{n} ({t}) {{ values ({", ".join(chr(34)+SEQ(r)+chr(34) for r in rows)}); }} '
        for b, l in bus.items():
            isb = '[' in l[0][0]; n = len(l)
            if isb: types.add(n); cells += f'  bus ({b}) {{ bus_type : b{n}; direction : {l[0][1].lower()};\n'
            for pn, dr in l:
                if dr == 'OUTPUT':
                    v = B['out'].get(pn, wout[b]); tr = B['tr'].get(pn, wtr[b]); mx, mn = v; mn = [[x if x is not None else mx[i][j] for j, x in enumerate(r)] for i, r in enumerate(mn)] if pn in B['out'] else [[wmin[b]+(y-mx[0][0]) for y in r] for r in mx]
                    if fl: mx = [[x+dT for x in r] for r in mx]; mn = [[x+dT for x in r] for r in mn]
                    cells += f'   pin ({pn}) {{ direction : output; max_capacitance : {LD[-1]};\n'
                    for q in (mx, mn): cells += '    timing () { related_pin : "clk"; timing_type : rising_edge; '+tab('cell_rise', 'tc', q)+tab('cell_fall', 'tc', q)+tab('rise_transition', 'tc', [tr]*len(CS))+tab('fall_transition', 'tc', [tr]*len(CS))+'}\n'
                    k = int(pn.split('[')[1][:-1]) if isb else 0; dl = [x-v[0][0][0] for x in v[0][0]]
                    for i, x in thru.get(b, {}).items():
                        ip = [i] if '[' in i else [q[0] for q in bus[i]]
                        if fl: rel = [f'd[{k%256}]'] if i == 'd' else [ip[k//256]] if i == 'sel' else ip
                        elif u.startswith('ms_col'): m = n//(len(ip)//4); rel = [f'sel[{k//m*4+f}]' for f in range(4)]
                        else: rel = ip
                        for r in rel: q = [[s+z for z in dl] for s in x]; cells += f'    timing () {{ related_pin : "{r}"; timing_type : combinational; '+tab('cell_rise', 'td', q)+tab('cell_fall', 'td', q)+tab('rise_transition', 'td', [tr]*len(DS))+tab('fall_transition', 'td', [tr]*len(DS))+'}\n'
                    cells += '   }\n'
                elif pn == 'clk': cells += f'   pin (clk) {{ direction : input; clock : true; capacitance : {B["cap"].get("clk", 2):.2f}; }}\n'
                else:
                    v = B['inp'].get(pn); v = v if v and all(x is not None for r in v[0]+v[1] for x in r) else worst.get(b); v = v if v and all(x is not None for r in v[0]+v[1] for x in r) else None; cells += f'   pin ({pn}) {{ direction : input; max_transition : 320; capacitance : {B["cap"].get(pn, 1.5):.2f}; '
                    if v and min(x for r in v[0]+v[1] for x in r) > -1e8 and not (u.startswith('bf_synd') and b == 'iso'):  # E15: iso has no flop behind it, only the arcs to q and nz
                        ad = (dT if b == 'en' else -500) if fl else 0
                        for ty, q, z in (('setup_rising', v[0], ad), ('hold_rising', v[1], 0)): q = [[max(x, -1e4)+z for x in r] for r in q]; cells += f'timing () {{ related_pin : "clk"; timing_type : {ty}; '+tab('rise_constraint', 'tk', q)+tab('fall_constraint', 'tk', q)+'} '
                    cells += '}\n'
            if isb: cells += '  }\n'
        cells += ' }\n'
    open(path, 'w').write(HD+HDR+''.join(f' type (b{n}) {{ base_type : array; data_type : bit; bit_width : {n}; bit_from : {n-1}; bit_to : 0; downto : true; }}\n' for n in sorted(types))+cells+'}\n')
