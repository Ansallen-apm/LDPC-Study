#!/usr/bin/env python3
"""fer_compare.py MC OUT.jsonl : FER of the generator + decoder model (sw/mc, bit-exact with the RTL) against the frozen sim/ldpcsim, independent seeds and
independent random numbers. Both with the simulator's stop rule; the hardware rule is reported on the same frames of mc. One thread each."""
import json, math, subprocess, sys, os, tempfile
R = os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../../..'); mc, out = sys.argv[1:3]
U8 = '--dec nms --qm 8 --llrmax 7 --qp 6 --amp 7 --iters 20 --thr 1,3,4,5,6,7,11 --rec 0,1,2,3,3,4,5,8'.split()
CODE = {'P20': R+'/experiments/e9b-dse-hw/codes/P20.txt', 'C4-orth': R+'/sim/codes/C4-orth.txt'}
# soft: symmetrised 3-read channel (weak correct, weak wrong, strong wrong), LLR levels 7 and 2
PTS = [('P20', '0.0110', None, 6000), ('P20', '0.0104', None, 40000), ('P20', '0.0100', None, 100000), ('C4-orth', '0.0084', None, 6000), ('C4-orth', '0.0079', None, 30000), ('C4-orth', '0.0075', None, 100000),
       ('P20', None, sys.argv[3] if len(sys.argv) > 3 else '', 40000)]
f = open(out, 'a')
for i, (c, p, s, n) in enumerate(PTS):
    if s == '': continue
    a = json.loads(subprocess.check_output([mc, R, c, 'soft='+s if s else 'p='+p, f'frames={n}', f'seed={50500+i}', 'sim=1']))
    if s:
        wc, we, se = map(float, s.split(':')); st = 1-wc-we-se; d = tempfile.NamedTemporaryFile('w', suffix='.dmc', delete=False); L1, L2 = math.log(st/se), math.log(wc/we); [d.write('%.12g %.12g %.8g\n' % t) for t in ((st, se, L1), (wc, we, L2), (we, wc, -L2), (se, st, -L1))]; d.close(); ch = ['--chan', 'file', '--dmc', d.name]; assert round(7*L2/L1) == 2
    else: ch = ['--chan', 'bsc', '--p', p]
    b = json.loads(subprocess.check_output([R+'/sim/ldpcsim', 'sim', '--code', CODE[c], *ch, *U8, '--frames', str(n), '--errs', '1000000', '--seed', str(60500+i), '--threads', '1']))
    x, y, m = a['sim_fail'], b['ferr'], b['frames']; q = (x+y)/(n+m); z = (x/n-y/m)/math.sqrt(q*(1-q)*(1/n+1/m)); r = dict(code=c, p=p, soft=s, frames_model=n, fail_model=x, frames_ldpcsim=m, fail_ldpcsim=y, fer_model=x/n, fer_ldpcsim=y/m, ratio=x/n/(y/m), z=z, pval=math.erfc(abs(z)/2**.5),
        avgit_model=a['sim_avgit'], avgit_ldpcsim=b['avgit'], fail_hw_rule=a['fail'], fail_hw_res0=a['fail_res0'], both=a['both'], undetected=a['undetected'], mean_w=a['mean_w'], var_w=a['var_w'], seed_model=50500+i, seed_ldpcsim=60500+i)
    f.write(json.dumps(r)+'\n'); f.flush(); print(r)
