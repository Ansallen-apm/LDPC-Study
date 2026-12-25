#!/usr/bin/env python3
"""Host side of the E10 test system: configures the cores, runs a planned number of frames, reads counters and failure records, logs everything.
  host.py --dev DEV --log run.jsonl --code P20 --rber 0.0075 --frames 9.2e10 [--key-seed N | new random key] [--soft pwc:pwe:pse] [--chunk 1e10]
DEV:  serial:/dev/ttyUSB0:115200 (needs pyserial) | mem:0xA0000000 (AXI4-Lite through /dev/mem, e.g. Zynq) | pipe:COMMAND (UART protocol on stdin/stdout; sw/fakecore)
The run is cut into chunks. Before the first and after every chunk a fixed set of --golden frames is run on every core and its signature is compared with the
software twin (sw/mc, path in --mc). A chunk whose surrounding checks or weight statistics fail is marked bad and must be repeated; it is never judged by its failures.
Log: one JSON line per event. Refuses to run a (key, core, frame range) that the log already contains, or one key at two channel settings."""
import argparse, json, math, os, subprocess, sys, time
from decimal import Decimal, getcontext, ROUND_HALF_UP
getcontext().prec = 60; M64 = (1 << 64)-1
def splitmix(s):
    while True:
        s = (s+0x9E3779B97F4A7C15) & M64; z = s; z = ((z ^ z >> 30)*0xBF58476D1CE4E5B9) & M64; z = ((z ^ z >> 27)*0x94D049BB133111EB) & M64; yield z ^ z >> 31
def key_from_seed(s): g = splitmix(s ^ 0x4531300000000000); a, b = next(g), next(g); return [a & 0xffffffff, a >> 32, b & 0xffffffff, b >> 32]
q32 = lambda x: min(0xffffffff, int((x*(1 << 32)).to_integral_value(ROUND_HALF_UP)))
def tables(ch): # ch = (P weak correct, P weak wrong, P strong wrong) as decimal strings
    wc, we, se = map(Decimal, ch); p = wc+we+se; Q = [q32((1-p)**k) for k in range(257)]; return Q, (q32(wc/p), q32((wc+we)/p)) if wc+we else (0, 0), float(we+se)
class Uart:
    def __init__(s, w, r): s.w, s.r = w, r
    def wr(s, a, x): s.w(b'W'+a.to_bytes(2, 'big')+(x & 0xffffffff).to_bytes(4, 'big'))
    def rd(s, a):
        s.w(b'R'+a.to_bytes(2, 'big')); b = s.r(4); assert len(b) == 4, 'no answer from the board'; return int.from_bytes(b, 'big')
class Mem:
    def __init__(s, base): import mmap; f = os.open('/dev/mem', os.O_RDWR | os.O_SYNC); s.m = memoryview(mmap.mmap(f, 1 << 18, offset=base)).cast('I')
    def wr(s, a, x): s.m[a] = x & 0xffffffff
    def rd(s, a): return s.m[a]
def connect(d):
    k, x = d.split(':', 1)
    if k == 'serial': import serial; p, b = x.rsplit(':', 1); h = serial.Serial(p, int(b), timeout=2); return Uart(h.write, h.read)
    if k == 'mem': return Mem(int(x, 0))
    h = subprocess.Popen(x, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    def r(n):
        b = b''
        while len(b) < n:
            c = h.stdout.read(n-len(b))
            if not c: break
            b += c
        return b
    return Uart(h.stdin.write, r)
class Board:
    def __init__(s, bus):
        s.b = bus; s.cores = []
        for c in range(64):
            i = bus.rd(c << 10 | 0x10)
            if i >> 12 != 0x45313: break
            s.cores.append((c, i & 0xfff))   # bus position, core id used in the frame index
        g = bus.rd(0x11); n = bus.rd(0x12); s.geo = dict(NL=g >> 24, NS=g >> 16 & 255, FO=g >> 8 & 255, CX=g & 255, N=n >> 16, SEG=n >> 8 & 255); assert s.cores, 'no core found'
    def w(s, c, a, x): s.b.wr(c << 10 | a, x)
    def r(s, c, a): return s.b.rd(c << 10 | a)
    def config(s, key, ch, maxit, lst=7, lwk=2, cap=0xffff):
        Q, (twc, twe), _ = tables(ch)
        for c, _i in s.cores:
            s.w(c, 0, 4)
            for k in range(1, 257): s.w(c, 0x200 | k, Q[k])
            for i in range(4): s.w(c, 1+i, key[i])
            s.w(c, 9, twc); s.w(c, 10, twe); s.w(c, 11, maxit << 16 | lwk << 8 | lst); s.w(c, 12, 0); s.w(c, 13, cap)
    def run(s, base, n, halt=True, poll=1.0, tick=None): # n frames per core
        for c, _ in s.cores: [s.w(c, 5+i, v) for i, v in enumerate((base & 0xffffffff, base >> 32, n & 0xffffffff, n >> 32))]; s.w(c, 0, 1 | 2*halt)
        rec = {c: [] for c, _ in s.cores}; live = {c for c, _ in s.cores}
        while live:
            time.sleep(poll)
            for c in list(live):
                st = s.r(c, 0)
                for _ in range(st >> 16):
                    w = [s.r(c, 0x14+i) for i in range(4)]; s.w(c, 14, 1); rec[c].append(dict(frame=(w[1] & 0x7fff) << 32 | w[0], ok=w[3] >> 16 & 1, slots=w[3] & 0xffff, res=w[2] >> 16, w=w[2] & 0xffff))
                if not st & 1 and not s.r(c, 0) >> 16: live.discard(c)
            if tick: tick()
        out = []
        for c, i in s.cores:
            s.w(c, 15, 1); v = [s.r(c, 0x20+k) for k in range(18)]; v = [v[2*k] | v[2*k+1] << 32 for k in range(9)]; h = [s.r(c, 0x40+2*k) | s.r(c, 0x41+2*k) << 32 for k in range(32)]
            out.append(dict(core=i, base=base, n=n, records=rec[c], hist=h, **dict(zip('frames detected detected_res0 undetected sum_slots sum_w sum_w2 sig lost'.split(), v))))
        return out
def upper(k, n): # exact one-sided 95% Poisson bounds by bisection
    def cdf(m, k): return sum(math.exp(-m+i*math.log(m)-math.lgamma(i+1)) for i in range(k+1)) if m > 0 else 1.
    a, b = 0., k+10*math.sqrt(k+1)+20
    for _ in range(100): m = (a+b)/2; a, b = (m, b) if cdf(m, k) > .05 else (a, m)
    return b/n
if __name__ == '__main__':
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A = P.add_argument
    A('--dev', required=True); A('--log', required=True); A('--code', required=True); A('--rber'); A('--soft'); A('--frames', type=float, required=True); A('--chunk', type=float, default=1e10); A('--key-seed', type=int); A('--base', type=int, default=1 << 32)
    A('--maxit', type=int, default=20); A('--golden', type=float, default=1e6); A('--mc', default='mc'); A('--root', default=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../../..')); A('--poll', type=float, default=1.0); a = P.parse_args()
    ch = a.soft.split(':') if a.soft else ['0', '0', a.rber]; _, _, rber = tables(ch); key = key_from_seed(a.key_seed) if a.key_seed is not None else [int.from_bytes(os.urandom(4), 'big') for _ in range(4)]
    B = Board(connect(a.dev)); nc = len(B.cores); old = [json.loads(l) for l in open(a.log)] if os.path.exists(a.log) else []; N = B.geo['N']; assert N == dict(P20=38400).get(a.code, 37376), 'the bitstream holds another code'
    chunks = max(1, math.ceil(a.frames/a.chunk)); per = math.ceil(a.frames/chunks/nc); end = a.base+per*chunks; assert end < 1 << 41 and a.base >= a.golden
    for o in old:
        if o['ev'] == 'plan' and o['key'] == key and (o['channel'] != ch or not (end <= o['base'] or a.base >= o['end'])): sys.exit('this key was already used for these frames or at another channel setting; choose another key')
    L = open(a.log, 'a')
    def log(**k): L.write(json.dumps(k)+'\n'); L.flush()
    log(ev='plan', t=time.time(), code=a.code, channel=ch, rber=rber, key=key, base=a.base, end=end, per_core=per, chunks=chunks, cores=[i for _, i in B.cores], geo=B.geo, maxit=a.maxit)
    B.config(key, ch, a.maxit); g = int(a.golden); cs = ('soft='+a.soft) if a.soft else 'p='+a.rber
    if a.key_seed is None: sys.exit('software golden signatures need --key-seed (record it); random keys are not supported by sw/mc')
    gold = {i: json.loads(subprocess.check_output([a.mc, a.root, a.code, cs, f'seed={a.key_seed}', f'frames={g}', 'base=0', f'core={i}', f'maxit={a.maxit}']))['sig'] for _, i in B.cores}
    def golden(): r = B.run(0, g, poll=min(a.poll, .2)); bad = [x['core'] for x in r if '%016x' % x['sig'] != gold[x['core']]]; log(ev='golden', t=time.time(), bad=bad); return not bad
    ok0 = golden(); T = K = und = 0; nbad = 0
    for c in range(chunks):
        t0 = time.time(); r = B.run(a.base+c*per, per, poll=a.poll); dt = time.time()-t0; ok1 = golden(); n = sum(x['frames'] for x in r); z = (sum(x['sum_w'] for x in r)-n*N*rber)/math.sqrt(n*N*rber*(1-rber))
        m = sum(x['sum_w'] for x in r)/n; v = sum(x['sum_w2'] for x in r)/n-m*m; zv = (v/(N*rber*(1-rber))-1)/math.sqrt(2/n); good = ok0 and ok1 and abs(z) < 4 and abs(zv) < 4 and n == per*nc and all(sum(x['hist']) == x['frames'] for x in r)
        k = sum(x['detected']+x['detected_res0']+x['undetected'] for x in r); log(ev='chunk', i=c, t=time.time(), sec=dt, good=good, z_weight=z, z_var=zv, failures=k, cores=r); ok0 = ok1
        if good: T += n; K += k; und += sum(x['undetected'] for x in r)
        else: nbad += 1
        print(f'chunk {c+1}/{chunks} {"good" if good else "BAD: repeat this range"} {n/dt:.3g} frames/s z {z:.2f} {zv:.2f} | total {T:.4g} frames, {K} failures ({und} undetected), FER 95% upper bound {upper(K, T) if T else 1:.3g}', flush=True)
    log(ev='end', t=time.time(), frames=T, failures=K, undetected=und, upper95=upper(K, T) if T else None, bad_chunks=nbad); sys.exit(nbad != 0)
