"""segroute.py: routes every signal and clock net of a finished database (each macro net segment, repeater, control and load net on its own, real pin positions) with gr.cpp
and writes SPEF from the contracted routed trees (E15). RC per um as in E14: signal 10.7 ohm, 0.144 fF (times k), clock 12.2 ohm, 0.175 fF. Router settings: SET."""
import os, re, json, subprocess, collections
SET = dict(GRMG='1', GRPD='0.25', GRAB='1', GRCW='0.3'); IT = 40; GC = 8.64; TR = {2: 1/.039, 3: 1/.036, 4: 1/.048, 5: 1/.048, 6: 1/.064, 7: 1/.064, 8: 1/.08, 9: 1/.08}; M = .25
DUMP = '''set f [open %s w]; set b [[[ord::get_db] getChip] getBlock]
foreach n [$b getNets] { if {[$n getSigType] in {POWER GROUND}} continue; set o {}; foreach t [$n getBTerms] { lassign [$t getFirstPinLocation] ok x y; lappend o "@P [$t getName] [expr {[$t getIoType] eq {INPUT} ? 1 : 0}] $x $y PORT" }; foreach t [$n getITerms] { set i [$t getInst]; lassign [$t getAvgXY] ok x y; lappend o "[$i getName] [[$t getMTerm] getName] [expr {[$t isOutputSignal] ? 1 : 0}] $x $y [[$i getMaster] getName]" }; if {[llength $o] > 1} { puts $f "[expr {[$n getSigType] eq {CLOCK} ? {@C} : {}}][$n getName] [join $o " "]" } }
close $f
'''
isck = lambda n, ck: int(ck or re.match(r'clk$|clknet|sk\d', n) is not None)
def load(f):
    N = []
    for l in open(f):
        q = l.split(); ck = q[0].startswith('@C'); T = [(q[i], q[i+1], q[i+2] == '1', int(q[i+3])/1e3, int(q[i+4])/1e3, q[i+5]) for i in range(1, len(q), 6)]; T.sort(key=lambda x: not x[2])
        if T[0][2]: N.append((q[0].removeprefix('@C'), ck, T))
    return N
def route(W, N, I, base, uses=((.2, .15), (.31, .21)), env={}, cache=False):
    """routes at each unit usage in parallel; returns the summaries; the trees of the first usage are in base.tree"""
    ps = []; own = 'GRATT' not in env; env = dict(env)
    if own:  # clock nets have priority (short, direct routes)
        env['GRATT'] = base+'.att'; open(base+'.att', 'w').write(''.join('1 1 1 %d%s\n' % (isck(n, ck), ' 0'*(len(T)-1)) for n, ck, T in N))
    for i, (u4, u5) in enumerate(uses):
        top = [(TR[6]+TR[8])*(1-M), (TR[7]+TR[9])*(1-M)]; ch = [top[0]+TR[2]*.5+TR[4]*(1-M), top[1]+TR[3]*.5+TR[5]*(1-M)]; mc = [top[0]+TR[4]*(1-M-u4), top[1]+TR[5]*(1-M-u5)]
        with open(f'{base}.gin{i}', 'w') as f:
            f.write(f"{I['W']} {I['H']} {GC} {IT} {len(I['items'])} {len(N)} {ch[0]:.3f} {ch[1]:.3f} {mc[0]:.3f} {mc[1]:.3f}\n"+''.join(f"{m['x']:.2f} {m['y']:.2f} {m['w']:.2f} {m['h']:.2f}\n" for m in I['items']))
            for n, ck, T in N: f.write(f'{len(T)} '+' '.join(f'{t[3]:.3f} {t[4]:.3f}' for t in T)+'\n')
        if cache: import hashlib; os.makedirs(f'{W}/rcache', exist_ok=True); env['GRCACHE'] = f"{W}/rcache/{hashlib.md5(open(f'{base}.gin{i}', 'rb').read()+json.dumps([SET, env.get('GRPDC'), os.environ.get('GRCWL')]).encode()+(b'' if 'GRATT' not in env else b''.join(l.split()[3] for l in open(env['GRATT'], 'rb')))).hexdigest()}"
        ps.append(subprocess.Popen([os.environ.get('GRBIN', f'{W}/gr')], stdin=open(f'{base}.gin{i}'), stdout=subprocess.DEVNULL, stderr=open(f'{base}.gr{i}.log', 'w'), env=dict(os.environ, **SET, **env, **({'GRTREE': base+'.tree'} if i == 0 else {}))))
    R = {}
    for i, p in enumerate(ps): assert p.wait() == 0, base; r = re.search(r'RESULT (.*)', open(f'{base}.gr{i}.log').read())[1].split(); R['%g/%g' % (100*uses[i][0], 100*uses[i][1])] = dict(zip(r[::2], map(float, r[1::2]))); os.remove(f'{base}.gin{i}')
    if own: os.remove(base+'.att')
    return R
def trees(base): return [(lambda v: (int(v[0]), [(int(v[i]), int(v[i+1]), float(v[i+2])) for i in range(2, len(v), 3)]))(l.split()) for l in open(base+'.tree')]
def spef(N, Tr, base, ks):
    esc = lambda s: s; pin = lambda x: esc(x[1]) if x[0] == '@P' else f'{esc(x[0])}:{x[1]}'
    for k in ks:
        with open(f'{base}_{k}.spef', 'w') as f:
            f.write('*SPEF "IEEE 1481-1998"\n*DESIGN "top"\n*DATE "x"\n*VENDOR "x"\n*PROGRAM "segroute.py"\n*VERSION "1"\n*DESIGN_FLOW ""\n*DIVIDER /\n*DELIMITER :\n*BUS_DELIMITER []\n*T_UNIT 1 PS\n*C_UNIT 1 FF\n*R_UNIT 1 KOHM\n*L_UNIT 1 HENRY\n\n')
            for (n, ck, T), (nn, E) in zip(N, Tr):
                rr, cc = (.0122, .175) if ck else (.0107*k, .144*k); c = [0.]*nn; e = esc(n); nm = lambda i: pin(T[i]) if i < len(T) else f'{e}:{1000+i}'; R = []
                for i, (a, b, L) in enumerate(E): L = max(L, .05); c[a] += cc*L/2; c[b] += cc*L/2; R.append(f'{i+1} {nm(a)} {nm(b)} {rr*L:.6f}')
                f.write(f'*D_NET {e} {sum(c):.5f}\n*CONN\n'+''.join(f'*{"P" if x[0] == "@P" else "I"} {pin(x)} {"I" if (x[0] == "@P") == x[2] else "O"}\n' for x in T)+'*CAP\n'+''.join(f'{i+1} {nm(i)} {v:.6f}\n' for i, v in enumerate(c))+'*RES\n'+'\n'.join(R)+'\n*END\n\n')
def detours(N, Tr):
    import numpy as np; r = []
    for (n, ck, T), (nn, E) in zip(N, Tr):
        if len(T) == 2: r.append(sum(e[2] for e in E)-abs(T[0][3]-T[1][3])-abs(T[0][4]-T[1][4]))
    return [round(float(x), 1) for x in np.percentile(r, [50, 90, 99, 99.9, 100])]
