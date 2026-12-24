# pooled IS (round 2 / soft) vs MC. se_W uses mean(W) over MC failures: Var_f*[1 W] = E_f[1 W] - FER^2, an independent check of the IS error bar
import csv,collections
from math import sqrt
from scipy.stats import beta
R=list(csv.DictReader(open('results.csv')));G=collections.defaultdict(lambda:dict(i=[],m=[]))
for r in R:
    k=(r['code'],r['decoder'][-4:],r['channel'],'%.4f'%float(r['rber']))
    if r['method']=='IS' and not(r['code']=='F1' and r['channel']=='BSC' and r['round']=='1'): G[k]['i'].append(r)
    if r['method']=='MC': G[k]['m'].append(r)
out=[]
for k,g in sorted(G.items()):
    n=sum(int(r['frames']) for r in g['i'])
    if not n: continue
    f=sum(float(r['fer'])*int(r['frames']) for r in g['i'])/n;se=sqrt(sum((float(r['rel_se'])*float(r['fer'])*int(r['frames']))**2 for r in g['i']))/n
    s=f'{" ".join(k):34s} IS {f:.3e} [{f-1.96*se:.3e},{f+1.96*se:.3e}]'
    if g['m']:
        F=sum(int(r['frames']) for r in g['m']);E=sum(int(r['failures']) for r in g['m']);lo=beta.ppf(.025,E,F-E+1) if E else 0;hi=beta.ppf(.975,E+1,F-E);s+=f' | MC {E}/{F:.3g} = {E/F:.3e} [{lo:.3e},{hi:.3e}] ratio {f/(E/F) if E else float("nan"):.2f} selfCI {"overlap" if f-1.96*se<=hi and f+1.96*se>=lo else "NO overlap"}'
        if E:
            W=sum(float(r['mean_W'])*int(r['failures']) for r in g['m'])/E;sw=sqrt(W*E/F/n);s+=f' | W-based SE {sw/f:.1%} (self {se/f:.1%}) {"overlap" if f-1.96*sw<=hi and f+1.96*sw>=lo else "NO overlap"}'
    print(s)
