// E12 additions (included by bf12.cpp just before main)
namespace refm {
#include "refmodel.h"
}
struct T12{vector<double> tps,tw,tl;int F,block,resample,fixhw,refchk;double tmax,zacc;string out,luts;vector<int> mut;
  T12(Args&a){tps=a.v("t12ps","");tw=a.v("t12w","");tl=a.v("t12lam","");F=a.i("t12frames",6000);block=a.i("t12block",400);resample=a.i("t12resample",300);fixhw=a.i("fixhw",1);tmax=a.f("t12max",600);zacc=a.f("zacc",1.0);out=a.s("t12out","");luts=a.s("luts","");refchk=a.i("refchk",0);}};
// cost of a frame at RBER point k: tw[k]*(groups/G + tl[k]*(0.5+0.5*min(1,weight/600)) if unsolved). Paired racing: a candidate is dropped as soon as
// its summed difference to the incumbent is above +1 standard errors, and accepted only if the full-set difference is below -zacc standard errors.
static void tune12(const Code&c,const Cfg&g,Prog p,const T12&t,int pc,int lat,u64 seed){
  int K=t.tps.size(),F=t.F;vector<vector<u8>> S(F);mt19937_64 m(seed*1009+5);long base=0;auto now=[]{return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();};double t0=now(),G=(c.nb+pc-1)/pc;
  auto sample=[&]{for(int f=0;f<F;f++){Rng r(seed*1000003ull*0x9E3779B1ull+(base+f+(1ull<<40))*0xD1342543DE82EF95ull);/*not the seeding of tuneMain: there frame f+1 is frame f shifted by one draw*/const auto&x=c.pool[r.next()&63];double P=t.tps[f%K];S[f].assign(x.begin(),x.end());/*geometric skips: tuning frames need not match the simulator's*/double L=log1p(-P);for(double i=0;;i++){i+=floor(log(1-(r.next()>>11)*0x1p-53)/L);if(i>=c.N)break;S[f][(int)i]^=1;}}base+=F;};
  auto cost=[&](LB&d,int f,int*fail){Res o=d.run(S[f].data(),0);int k=f%K;if(fail&&!o.ok)fail[k]++;return t.tw[k]*(d.gcl/G+(o.ok?0:t.tl[k]*(.5+.5*min(1.,d.lastw/600.))));};
  vector<double> cb(F);double best;auto full=[&]{LB d(c,g,p,pc,lat);vector<int> fl(K,0);vector<double> ck(K,0);best=0;for(int f=0;f<F;f++){cb[f]=cost(d,f,fl.data());best+=cb[f];ck[f%K]+=cb[f]/t.tw[f%K];}best/=F;fprintf(stderr,"t %.0f base %ld cost %.5f |",now()-t0,base,best);for(int k=0;k<K;k++)fprintf(stderr," %g: %.4f f%d",t.tps[k],ck[k]*K/F,fl[k]);fprintf(stderr,"\n");};
  auto save=[&]{FILE*o=fopen((t.out+".tmp").c_str(),"w");fprintf(o,"%s",p.dump(false).c_str());fclose(o);rename((t.out+".tmp").c_str(),t.out.c_str());};
  vector<int> use;for(int l=0;l<p.nl;l++)if(!t.fixhw||l==p.nl-1||l<(int)p.thr.size()+1-(p.thr.size()&&p.thr.back()==0))use.push_back(l);
  sample();full();long st=0,acc=0;vector<double> cn(F);
  while(now()-t0<t.tmax){st++;Prog n=p;int nm=1+(m()%3==0)+(m()%6==0);
    for(int j=0;j<nm;j++){int r=m()%12;if(r<2&&!t.fixhw){if(r==0){int i=m()%n.thr.size();n.thr[i]=max(0,(int)(n.thr[i]*(0.7+(m()%61)/100.))+(n.thr[i]==0?(int)(m()%30):0));sort(n.thr.rbegin(),n.thr.rend());}else if(m()&1)n.kick=max(2,n.kick+(int)(m()%5)-2);else n.kper=max(2,n.kper+(int)(m()%3)-1);continue;}
      int l=use[m()%use.size()],i=(m()&1)*16+(m()&1)*8+m()%5,a=(n.act[l][i]+1+m()%3)&3;n.act[l][i]=n.act[l][i+32]=a;}
    LB d(c,g,n,pc,lat);double s=0,s2=0;int f=0;bool drop=false;for(;f<F&&!drop;f++){cn[f]=cost(d,f,0);double x=cn[f]-cb[f];s+=x;s2+=x*x;if(f+1<F&&(f+1)%t.block==0){double se=sqrt(s2+1e-12);drop=s>1.0*se||s2==0&&f+1>=2000;}}
    if(!drop&&s<-t.zacc*sqrt(s2)&&s<0){p=n;swap(cb,cn);best+=s/F;acc++;}
    if(st%t.resample==0){sample();full();save();}}
  save();fprintf(stderr,"steps %ld accepted %ld\n",st,acc);full();printf("%s",p.dump(false).c_str());}
// every table on the simulator's frames (identical to `sim` with the same seed). Table 0 is the reference of the paired statistics.
static void multi(const Code&c,const Cfg&g,const Chan&ch,double big,uint32_t cdf[2][16],const T12&t,int pc,int lat,long F,u64 seed){
  vector<string> nm;{stringstream s(t.luts);string x;while(getline(s,x,','))nm.push_back(x);}int n=nm.size();vector<Prog> P(n);vector<LB*> D;for(int i=0;i<n;i++){P[i].load(nm[i]);}for(int i=0;i<n;i++)D.push_back(new LB(c,g,P[i],pc,lat));
  Cfg g2=g;g2.dec="nms";g2.iters=20;g2.qm=8;g2.qp=6;g2.num=12;g2.off=0;g2.flood=g2.single=g2.scms=0;g2.thr={1,3,4,5,6,7,11};g2.rec={0,1,2,3,3,4,5,8};for(int i=0;i<ch.q;i++){int v=lround(ch.llr[i]*7/big);if(!v)v=ch.llr[i]>=0?1:-1;g2.llr[i]=max(-7,min(7,v));}MS ms(c,g2);
  struct St{long f=0,u=0,it=0,gr=0,both=0,rf=0,rm=0,rfail=0;long b01=0,b10=0;double di=0,di2=0,dg=0,dg2=0;vector<long> h;};vector<St> s(n);for(auto&x:s)x.h.assign(g.iters+1,0);
  refm::Code rc;vector<refm::BfRef*> R;if(t.refchk){rc.mb=c.mb;rc.nb=c.nb;rc.Z=c.Z;rc.N=c.N;rc.M=c.M;for(auto&e:c.e)rc.e.push_back({e.r,e.c,e.s});rc.row=c.row;rc.col=c.col;for(int i=0;i<n;i++)R.push_back(new refm::BfRef(rc,nm[i].c_str(),pc,lat));}
  vector<u8> sym(c.N);long w=0,w1=0;for(long f=0;f<F;f++){Rng r(seed*1000003ull*0x9E3779B1ull+f*0xD1342543DE82EF95ull);const vector<u8>&x=c.pool[r.next()&63];
    for(int i=0;i<c.N;i+=2){u64 v=r.next();for(int k=0;k<2&&i+k<c.N;k++){uint32_t u=k?v>>32:(uint32_t)v;const uint32_t*Q=cdf[x[i+k]];int z=0;while(z<ch.q-1&&u>=Q[z])z++;sym[i+k]=z;int e=(g.llr[z]<0)!=x[i+k];w+=e;w1+=e&&x[i+k];}}
    u64 ds=r.next();int ms0=-1;bool f0=false;int i0=0;long gr0=0;
    for(int i=0;i<n;i++){Res o=D[i]->run(sym.data(),ds);long gc=D[i]->gcl;bool wr=D[i]->hd!=x,bad=!o.ok||wr;auto&q=s[i];q.f+=bad;q.u+=o.ok&&wr;q.it+=o.it;q.gr+=gc;q.h[o.it]++;
      if(bad){if(ms0<0){Res z=ms.run(sym.data(),ds);ms0=!z.ok||ms.hd!=x;}q.both+=ms0;}
      if(!i)f0=bad,i0=o.it,gr0=gc;else{q.b01+=bad&&!f0;q.b10+=!bad&&f0;double a=o.it-i0,b=gc-gr0;q.di+=a;q.di2+=a*a;q.dg+=b;q.dg2+=b*b;}
      if(t.refchk&&(f<t.refchk||bad&&q.rfail<t.refchk)){vector<u8> y(c.N);for(int k=0;k<c.N;k++)y[k]=g.llr[sym[k]]<0;R[i]->run(y,g.iters);q.rf++;q.rfail+=bad;q.rm+=R[i]->h!=D[i]->hd||R[i]->ok!=o.ok||R[i]->it!=o.it||R[i]->gc!=gc;}}}
  for(int i=0;i<n;i++){auto&q=s[i];string b=nm[i].substr(nm[i].rfind('/')+1);printf("{\"lut\":\"%s\",\"pc\":%d,\"cap\":%d,\"rber\":%.6g,\"p01\":%.5g,\"p10\":%.5g,\"seed\":%lu,\"frames\":%ld,\"ferr\":%ld,\"undetected\":%ld,\"u8_also_fails\":%ld,\"avgit\":%.4f,\"avggrp\":%.3f,\"err_per_frame\":%.3f,\"err_1to0_share\":%.4f,\"hist\":[",b.c_str(),pc,g.iters,ch.rber,ch.q==2?ch.P[0][1]:-1,ch.q==2?ch.P[1][0]:-1,seed,F,q.f,q.u,q.both,(double)q.it/F,(double)q.gr/F,(double)w/F,w?(double)w1/w:0);
    for(size_t k=0;k<q.h.size();k++)printf("%s%ld",k?",":"",q.h[k]);printf("]");if(i){auto se=[&](double a,double a2){return sqrt(max(0.,a2/F-a/F*a/F)/F);};printf(",\"vs\":\"%s\",\"dit\":%.5f,\"dit_se\":%.5f,\"dgrp\":%.4f,\"dgrp_se\":%.4f,\"only_new_fails\":%ld,\"only_ref_fails\":%ld",nm[0].substr(nm[0].rfind('/')+1).c_str(),q.di/F,se(q.di,q.di2),q.dg/F,se(q.dg,q.dg2),q.b01,q.b10);}
    if(t.refchk)printf(",\"ref_checked\":%ld,\"ref_checked_failing\":%ld,\"ref_mismatch\":%ld",q.rf,q.rfail,q.rm);printf("}\n");}}
// all single-entry changes of a table: paired change of the mean iterations per RBER point (t12frames frames each). One JSON line per change.
static void sweep1(const Code&c,const Cfg&g,Prog p,const T12&t,int pc,int lat,u64 seed){int K=t.tps.size(),F=t.F;vector<vector<vector<u8>>> S(K,vector<vector<u8>>(F));for(int k=0;k<K;k++)for(int f=0;f<F;f++){Rng r(seed*1000003ull*0x9E3779B1ull+(f+k*(1ll<<32))*0xD1342543DE82EF95ull);const auto&x=c.pool[r.next()&63];auto&s=S[k][f];s=x;for(auto&b:s)b^=(r.next()>>11)*0x1p-53<t.tps[k];}
  vector<vector<int>> b(K,vector<int>(F));vector<double> m0(K);{LB d(c,g,p,pc,lat);for(int k=0;k<K;k++){for(int f=0;f<F;f++)m0[k]+=b[k][f]=d.run(S[k][f].data(),0).it;m0[k]/=F;}}printf("{\"base\":[");for(int k=0;k<K;k++)printf("%s%.4f",k?",":"",m0[k]);printf("]}\n");
  for(int l:{0,1,2,4})for(int st:{0,8,16,24})for(int u=0;u<5;u++)for(int a=0;a<4;a++){int i=st+u,o=p.act[l][i];if(a==o)continue;Prog n=p;n.act[l][i]=n.act[l][i+32]=a;LB d(c,g,n,pc,lat);printf("{\"lut\":%d,\"mis\":%d,\"weak\":%d,\"u\":%d,\"from\":%d,\"to\":%d,\"rel\":[",l,st>>4,st>>3&1,u,o,a);
    for(int k=0;k<K;k++){double s=0,s2=0;int f=0;for(;f<F;f++){double x=d.run(S[k][f].data(),0).it-b[k][f];s+=x;s2+=x*x;if(f==199&&s>100){f++;break;}}printf("%s[%.5f,%.5f]",k?",":"",s/f/m0[k],sqrt(max(0.,s2/f-s/f*s/f)/f)/m0[k]);}printf("]}\n");}}
