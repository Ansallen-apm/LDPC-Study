#!/usr/bin/env python3
"""rspef.py WORK CFG TAG BASE K [31/21]: route BASE.nets and write BASE_K.spef (called inside the tool run)"""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import segroute as G
W, cfg, tag, b, k = sys.argv[1:6]; I = json.load(open(f'{W}/top/{cfg}/{tag}/info.json')); N = G.load(b+'.nets'); u = ((.31, .21),) if len(sys.argv) > 6 else ((.2, .15),)
R = G.route(W, N, I, b, uses=u); Tr = G.trees(b); G.spef(N, Tr, b, [k and float(k)]); os.remove(b+'.tree'); open(b+'.long', 'w').write(''.join(n+'\n' for (n, ck, T), (nn, E) in zip(N, Tr) if len(T) == 2 and not G.isck(n, ck) and T[0][0] != '@P' and T[1][0] != '@P' and sum(e[2] for e in E) > 250)); v = list(R.items())[0]; print('ROUTED', v[0], 'overflow', v[1]['overflow_pct'], 'iters', v[1]['iters'], 'wire mm', round(v[1]['wl_um']/1e3), 'detour um p50/90/99/99.9/max', G.detours(N, Tr))
