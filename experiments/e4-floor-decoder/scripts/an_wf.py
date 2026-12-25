# RBER at FER target by log-linear interpolation; loss versus a7 on the same frames. usage: an_wf.py file [target]
import sys,json,math,collections
def cross(pts,t):
    pts=sorted(pts);lo=None
    for (a,x),(b,y) in zip(pts,pts[1:]):
        if x<=t<=y and x>0: return a+(b-a)*(math.log(t/x)/math.log(y/x)) if y>x else a
    return None
if __name__=='__main__':
    T=float(sys.argv[2]) if len(sys.argv)>2 else 1e-2;D=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0,0,0,0.]))
    for f in sys.argv[1].split(','):
        for l in open(f):
            j=json.loads(l);ch=j['chan'].split('_r3_')[0];q=D[j['code'],ch][j['spec'],j['rber']];q[0]+=j['frames'];q[1]+=j['ferr'];q[2]+=j['und'];q[3]+=j['big'];q[4]+=j['avgit']*j['frames']
    for k,d in sorted(D.items()):
        R=sorted({r for _,r in d});names=list(dict.fromkeys(s for s,_ in d));c={s:cross([(r,d[s,r][1]/d[s,r][0]) for r in R if (s,r) in d],T) for s in names};b=c.get('a7')
        print(k,'spec | RBER@%g | loss%% vs a7 | FER (non-waterfall, undetected) at'%T,R)
        for s in sorted(names,key=lambda s:-(c[s] or 0)):
            print('  %-10s %s %s '%(s,'%.5f'%c[s] if c[s] else '  -   ','%+6.2f'%(100*(1-c[s]/b)) if c[s] and b else '   -  '),' '.join('%.2e(%d,%d)'%(d[s,r][1]/d[s,r][0],d[s,r][1]-d[s,r][3],d[s,r][2]) for r in R if (s,r) in d))
