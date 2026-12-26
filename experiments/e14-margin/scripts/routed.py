"""routed.py: parasitics of the placed top level from the routed lengths of gr.cpp (E14). A macro net and its repeaters form a family. Every segment gets a rectilinear
spanning tree over its real pin positions; tree lengths are multiplied with f = max(1, routed length of the family / spanning tree of its macro pins), i.e. the detours
of the router are added to the detours of the legalised repeaters. Clock nets (own RC) and nets of the ports are annotated with f = 1. Writes SPEF for f = 1 (check of the method) and f = routed."""
import re, collections
import numpy as np
DUMP = '''set f [open %s w]; set b [[[ord::get_db] getChip] getBlock]
foreach n [$b getNets] { if {[$n getSigType] in {POWER GROUND}} continue; set o {}; foreach t [$n getBTerms] { lassign [$t getFirstPinLocation] ok x y; lappend o "@P [$t getName] [expr {[$t getIoType] eq {INPUT} ? 1 : 0}] $x $y PORT" }; foreach t [$n getITerms] { set i [$t getInst]; lassign [$t getAvgXY] ok x y; lappend o "[$i getName] [[$t getMTerm] getName] [expr {[$t isOutputSignal] ? 1 : 0}] $x $y [[$i getMaster] getName]" }; if {[llength $o] > 1} { puts $f "[expr {[$n getSigType] eq {CLOCK} ? {@C} : {}}][$n getName] [join $o " "]" } }
close $f
'''
def mst(P, al=.5):
    """edges (parent, child, length), grown from pin 0; Prim-Dijkstra trade-off: attach cost = edge + al * path length of the parent (al = 0: minimum spanning tree, whose
    detours to single pins made the first version much too pessimistic). al = 0.5 was fixed before looking at results."""
    n = len(P); D = np.abs(P-P[0]).sum(1).astype(float); K = D.copy(); par = np.zeros(n, int); inn = np.zeros(n, bool); inn[0] = True; e = []; pl = np.zeros(n)
    for _ in range(n-1): j = int(np.where(inn, 1e30, K).argmin()); L = float(np.abs(P[j]-P[par[j]]).sum()); pl[j] = pl[par[j]]+L; e.append((int(par[j]), j, L)); inn[j] = True; q = np.abs(P-P[j]).sum(1)+al*pl[j]; u = q < K; K = np.where(u, q, K); par = np.where(u & ~inn, j, par)
    return e
def spef(nets, pins, lens, base, ks):
    fam = {}; r_ = []
    for l, o in zip(open(pins), open(lens)):
        q = l.split(); P = np.array(q[2:]).reshape(-1, 5)[:, 3:].astype(float); L = float(o.split()[0])
        if L > 0: t = sum(x[2] for x in mst(P, 0.)); fam[q[0]] = max(1., L/max(t, 8.64)); r_.append((L, t, fam[q[0]], q[1]))
    S = {}; drv = {}; CK = set()
    for l in open(nets):
        q = l.split(); ck = q[0].startswith('@C'); q[0] = q[0].removeprefix('@C'); CK.add(q[0]) if ck else None; T = [q[1+6*i:7+6*i] for i in range((len(q)-1)//6)]; T.sort(key=lambda x: -int(x[2])); S[q[0]] = T
        for x in T:
            if x[2] == '1': drv[q[0]] = x
    inp = {}
    for n, T in S.items():
        for x in T:
            if x[2] == '0' and x[1] == 'A' and re.match('BUFx|HB', x[5]): inp[x[0]] = n
    def root(n):
        k = 0
        while n not in fam and n in drv and drv[n][0] in inp and not re.match(r'c\d+$|ki|sk', drv[n][0]) and k < 60: n = inp[drv[n][0]]; k += 1
        return n if n in fam else re.sub(r'(_k\d+)?(_b\d+)?$', '', n)
    esc = lambda s: s.replace('[', '\\[').replace(']', '\\]'); pin = lambda x: esc(x[1]) if x[0] == '@P' else f'{esc(x[0])}:{x[1]}'  # names are escaped, bus bits of macro pins are not
    tr = {n: mst(np.array([[int(x[3])/1e3, int(x[4])/1e3] for x in T])) for n, T in S.items() if T[0][2] == '1'}; F = {n: None if n in CK else fam.get(root(n), None) for n in tr}; un = sum(v is None for v in F.values()); lt = sum(e[2] for n in tr for e in tr[n]); lr = sum(e[2]*(F[n] or 1.) for n in tr for e in tr[n])
    for tag in ('tree', 'routed'):
        for k in ks:
            with open(f'{base}_{tag}_{k}.spef', 'w') as f:
                f.write('*SPEF "IEEE 1481-1998"\n*DESIGN "top"\n*DATE "x"\n*VENDOR "x"\n*PROGRAM "routed.py"\n*VERSION "1"\n*DESIGN_FLOW ""\n*DIVIDER /\n*DELIMITER :\n*BUS_DELIMITER []\n*T_UNIT 1 PS\n*C_UNIT 1 FF\n*R_UNIT 1 KOHM\n*L_UNIT 1 HENRY\n\n')
                for n, E in tr.items():
                    T = S[n]; z = (F[n] or 1.) if tag == 'routed' else 1.; c = [0.]*len(T); R = []; rr, cc = (.0122, .175) if n in CK else (.0107*k, .144*k)
                    for i, (a, b, L) in enumerate(E): L = max(L*z, .05); c[a] += cc*L/2; c[b] += cc*L/2; R.append(f'{i+1} {pin(T[a])} {pin(T[b])} {rr*L:.6f}')
                    f.write(f'*D_NET {esc(n)} {sum(c):.5f}\n*CONN\n'+''.join(f'*{"P" if x[0] == "@P" else "I"} {pin(x)} {"I" if (x[0] == "@P") == (x[2] == "1") else "O"}\n' for x in T)+'*CAP\n'+''.join(f'{i+1} {pin(x)} {v:.6f}\n' for i, (x, v) in enumerate(zip(T, c)))+'*RES\n'+'\n'.join(R)+'\n*END\n\n')
    g = collections.defaultdict(list); [g[x[3]].append(x) for x in r_]
    return dict(nets=len(tr), without_routed_length=un, tree_mm=round(lt/1e3, 1), routed_mm=round(lr/1e3, 1), ratio={k: [round(float(np.mean([x[2] for x in v])), 3), round(float(np.percentile([x[2] for x in v], 99)), 3)] for k, v in g.items() if not k.startswith('ext.') or len(v) > 200})
