"""Re-run every waterfall point that had a stuck residual <=20 bits (or an undetected error), this time keeping the residuals -> data/small_sets.jsonl"""
import sys;from lib import *;from classify import classify
seen={(o['name'],o['chan'],round(o['rber'],7)) for o in load('small_sets.jsonl')}
for o in load('wf.jsonl'):
    if o['spec']!='u8i200' or (o['big']==o['ferr'] and not o['und']) or (o['name'],o['chan'],round(o['rber'],7)) in seen: continue
    f=W+'/out/res.txt';mc(o['name'],o['chan'],o['r'],o['frames'],o['seed'],out=f);C,S=classify(o['name'],f,'u8');print(o['name'],o['chan'],o['rber'],C,flush=True)
    for s in S:
        if s['cls']=='stuck_small': s.update(name=o['name'],chan=o['chan'],rber=o['rber'],seed=o['seed'],dec='u8');add('small_sets.jsonl',s);print({k:v for k,v in s.items() if k!='bits'},flush=True)
