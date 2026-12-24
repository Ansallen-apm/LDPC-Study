import pickle,sys,numpy as np
from scipy import stats
D=sys.argv[1]; Z=[]
for w in(10,11,12):
    o=dict(pickle.load(open(f'{D}/vth_states_wl{w}.xlsx.pkl','rb')))
    a=o['Index_wise Vth'][1:];st=np.array([r[1] for r in a]);v=np.array([np.nan if r[2] is None else r[2] for r in a],float)
    R=np.array([r[-1] for r in o['Reference Positions'][1:]],float)
    miss=[int(np.isnan(v[st==s]).sum()) for s in range(16)]
    mu=np.array([np.nanmean(v[st==s]) for s in range(16)]);sd=np.array([np.nanstd(v[st==s]) for s in range(16)])
    med=np.array([np.nanmedian(v[st==s]) for s in range(16)]);rs=np.array([(np.nanpercentile(v[st==s],84.13)-np.nanpercentile(v[st==s],15.87))/2 for s in range(16)])
    sk=[stats.skew(v[st==s],nan_policy='omit') for s in range(16)];ku=[stats.kurtosis(v[st==s],nan_policy='omit') for s in range(16)]
    print(f'== WL{w} n={len(v)} missing/state {miss} refs',R)
    print(' mu',np.round(mu,2));print(' sd',np.round(sd,3));print(' robust sd',np.round(rs,3));print(' skew',np.round(sk,1));print(' exkurt',np.round(ku,1))
    gap=np.diff(mu);print(' sd/gap',np.round(sd[1:15]/((gap[:-1]+gap[1:])/2),3), 'robust',np.round(np.mean(rs[2:15]/gap[1:14]),3))
    # missing: state-0 below / state-15 above measurement range => treated as correctly read
    x=v.copy();x[np.isnan(v)&(st<=7)]=-9;x[np.isnan(v)&(st>7)]=99
    def errs(b,t): return (np.sum((st<=b)&(x>=t))+np.sum((st>b)&(x<t)))
    opt=[];best=[]
    for b in range(15):
        g=np.arange(mu[b],mu[b+1],.01)+.005;e=[errs(b,t) for t in g];i=int(np.argmin(e));opt.append(g[i]);best.append(e[i])
    print(' errs/boundary default',[int(errs(b,R[b]-.005)) for b in range(15)]);print(' errs/boundary opt',[int(b) for b in best],'shift',np.round(np.array(opt)-R,2))
    n=len(v);grp={'LSB(1)':[7],'CSB(2)':[3,11],'MSB(4)':[1,5,9,13],'TSB(8)':[0,2,4,6,8,10,12,14]}
    print(' page RBER opt',{k:f'{sum(best[i] for i in g)/n:.2e}' for k,g in grp.items()},'default',{k:f'{sum(errs(i,R[i]-.005) for i in g)/n:.2e}' for k,g in grp.items()})
    for s in range(1,15): Z.append((v[st==s]-med[s])/rs[s])
z=np.concatenate(Z);z=z[~np.isnan(z)];print('pooled n',len(z))
for t in(2,3,4,5,6,8):
    f=lambda nu:stats.t.sf(t*stats.t.ppf(.8413,nu),nu)
    print(t,'left %.2e right %.2e | gauss %.2e t6 %.2e t4 %.2e'%(np.mean(z<-t),np.mean(z>t),stats.norm.sf(t),f(6),f(4)))
