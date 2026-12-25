import sys,json
for f in sys.argv[1:]:
    for l in open(f):
        j=json.loads(l);b=j['mode']
        if b=='is': print(j['code'],j['chan'][:20],'%.4g'%j['rber'],j['spec'],'n',j['frames'],'fails',j['ferr'],'IS %.3g rel %.2f maxshare %.3f big %.2f und %d s%d %ss'%(j['is'],j['rel'],j['maxshare'],j['bigshare'],j['und'],j['seed'],j['sec']))
        elif b=='crit': print(j['code'],j['spec'],'union %.3g'%j['union'],j['sets'],j['mincls'] if len(j['mincls'])<90 else '')
        else: print(j['mode'],j['code'],j['chan'][:20],'%.4g'%j['rber'],j['spec'],'n',j['frames'],'fe',j['ferr'],'fer %.3g big %d und %d it %.3f it999 %d max %d retry %d s%d %ss'%(j['fer'],j['big'],j['und'],j['avgit'],j['it999'],j['maxit'],j['retry'],j['seed'],j['sec']))
