#!/usr/bin/env python3
"""sens.py WORK : init and decode energy ratio to bf0 under other wire and clock assumptions (0.2%), and load-path terms that E6 leaves out."""
import sys; from collect import collect, frames, steiner
W = sys.argv[1]
def e(c, ph, tag='', r='0.002', **k): R = collect(W, 'asap7', c, tag=tag, **k)[0][(r, ph)]; return sum(v for x, v in R.items() if x != 'leak_mW')/frames(W, c, r)['frames']/1e3
for name, k in (('nominal', {}), ('inter-unit wires 0', dict(wl=0.)), ('wires x0.5', dict(wl=.25)), ('wires x2', dict(wl=1.)), ('clock tree x5', dict(tree=5.)), ('no glitches (settled)', dict(tag='_set'))):
    b = [e('bf0', p, **k) for p in (2, 1)]; print(f'{name:24s} bf0 init {b[0]:.2f} decode {b[1]:.2f} |', '  '.join(f"{c} {e(c, 2, **k)/b[0]:.3f}/{e(c, 1, **k)/b[1]:.3f}" for c in sys.argv[2:]))
# modelled, both decoders: input register (CL2 only: 1024 flops) and the load bus to the storage; one of six posterior bits toggles on a BSC
tg = 37*1024*.5; w = lambda area, k: steiner(k)*area**.5*.5*1.3*.1658*.49*.5*1e-3
print(f'left out by E6 [modelled], nJ/frame: CL2 load register {37*1024*(1.8e-3+.5*1.5e-3)/1e3:.2f}, CL2 load bus {tg*w(149900, 1)/1e3:.2f}; min-sum load bus (1 to 37 columns) {tg*w(588000/.65, 37)/1e3:.2f}')
