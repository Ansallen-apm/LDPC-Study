"""One long direct-MC point with failure classification. usage: floor.py code ch rber frames seed dec(u8|a7) [tmax]"""
import sys;from lib import *;from classify import classify
code,ch,r,n,seed,dec=sys.argv[1:7];tmax=float(sys.argv[7]) if len(sys.argv)>7 else 1e9;f=f'{W}/out/{code}_{ch}_{r}_{seed}_{dec}.txt'
sp='u8,u8i40,u8i200' if dec=='u8' else 'a7,a7i200'
o=mc(code,ch,float(r),float(n),int(seed),sp,tmax=tmax,file='floor_raw.jsonl',grp='floor',out=f)[dec];C,S=classify(code,f,dec)
x=dict(name=code,chan=ch,rber=o['rber'],mi=o['mi'],dec=dec,seed=int(seed),frames=o['frames'],ferr=o['ferr'],avgit=o['avgit'],maxit=o['maxit'],und=o['und'],sec=o['sec'],cls=C);add('floor.jsonl',x);print(json.dumps(x),flush=True)
for s in S: s.update(name=code,chan=ch,rber=o['rber'],seed=int(seed),dec=dec);add('small_sets.jsonl',s)
