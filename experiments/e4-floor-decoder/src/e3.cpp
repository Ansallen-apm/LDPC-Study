#include "fast.h"
#include "mix.h"
static double now(){return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();}
static vector<int> bitsOf(const vector<u64>&h,const vector<u64>&x){vector<int>o;for(size_t i=0;i<h.size();i++){u64 d=h[i]^x[i];while(d){o.push_back(i*64+__builtin_ctzll(d));d&=d-1;}}return o;}
static string js(const vector<int>&v){string s;for(size_t i=0;i<v.size();i++)s+=(i?" ":"")+to_string(v[i]);return s;}
struct Fail{vector<int> fin,un,bs;};
static Fail analyse(FastMS&d,Sampler&S,int tail){vector<vector<u64>>tr;S.loadL(d);d.trace=&tr;d.run();d.trace=0;vector<u64>un(S.NW),z(S.NW);int T=tr.size();size_t mn=1e9;Fail F;for(int t=max(1,T-tail);t<T;t++){for(int i=0;i<S.NW;i++)un[i]|=tr[t][i]^S.x[i];auto b=bitsOf(tr[t],S.x);if(b.size()<=mn){mn=b.size();F.bs=b;}}F.fin=bitsOf(tr[T-1],S.x);F.un=bitsOf(un,z);return F;}
int main(int ac,char**av){string cmd=av[1];Args a(ac,av);Code c;c.load(a.s("code",""));int amp=a.i("amp",7),num=a.i("num",12),iters=a.i("iters",20),qp=a.i("qp",6),qm=a.i("qm",4);
  FChan f(makeChan(a),amp,(1<<(qm-1))-1);c.encoder(64,123);FastMS d(c,qp,qm,num,iters);Sampler S(c,f);
  if(cmd=="verify"){ // same frames, RNG and sampling as ldpcsim sim; compares both decoders bit by bit
    long F=a.f("frames",20000);u64 seed=a.f("seed",7);a.check();Cfg g{};g.dec="nms";g.iters=iters;g.qp=qp;g.qm=qm;g.num=num;g.llr=f.llr;MS m(c,g);
    uint32_t cdf[2][16];for(int x=0;x<2;x++){double u=0;for(int i=0;i<f.q;i++){u+=f.ch.P[x][i];cdf[x][i]=(uint32_t)min(4294967295.0,u*4294967296.0);}cdf[x][f.q-1]=0xFFFFFFFFu;}
    long mism=0,fe=0,its=0;vector<u8>sym(c.N);for(long fr=0;fr<F;fr++){Rng r(seed*1000003ull*0x9E3779B1ull+fr*0xD1342543DE82EF95ull);const vector<u8>&x=c.pool[r.next()&63];
      for(int i=0;i<c.N;i+=2){u64 v=r.next();for(int k=0;k<2&&i+k<c.N;k++){uint32_t u=k?v>>32:(uint32_t)v;const uint32_t*Fx=cdf[x[i+k]];int s=0;while(s<f.q-1&&u>=Fx[s])s++;sym[i+k]=s;}}
      Res o=m.run(sym.data(),0);i8*L=(i8*)d.L.data();for(int i=0;i<c.N;i++)L[i]=f.llr[sym[i]];Res p=d.run();bool bad=o.it!=p.it||o.ok!=p.ok,w=false;for(int i=0;i<c.N;i++){int h=d.hd[i/64]>>(i%64)&1;bad|=h!=m.hd[i];w|=h!=x[i];}mism+=bad;fe+=w||!p.ok;its+=p.it;}
    printf("{\"frames\":%ld,\"mismatch\":%ld,\"ferr\":%ld,\"avgit\":%.3f}\n",F,mism,fe,(double)its/F);return 0;}
  if(cmd=="mc"){ long F=a.f("frames",1e6);int maxe=a.i("errs",1000000000);u64 seed=a.f("seed",7);double tmax=a.f("tmax",1e9);string out=a.s("out",""),tag=a.s("tag","");int tail=a.i("tail",10);Mix*mx=0;string lst=a.s("list","");double al0=a.f("a0",.1),um=a.f("umix",.1);auto shv=a.v("share","0.5");if(!lst.empty())mx=new Mix(c,f,lst,al0,shv,um);a.check();FILE*fo=out.empty()?0:fopen(out.c_str(),"w");
    double t0=now();long fr=0,fe=0,und=0,its=0,herr=0,big=0;Xo g(seed,999);
    while(fr<F&&fe<maxe){if((fr&1023)==0&&now()-t0>tmax)break;S.word(g);S.noise(g);S.loadL(d);Res r=d.run();fr++;its+=r.it;herr+=f.q==2?S.ev.size():0;if(r.ok&&!S.wrong(d))continue;fe++;und+=r.ok;
      Fail X=analyse(d,S,tail);auto&fin=X.fin,&U=X.un,&bs=X.bs;double w=mx?mx->weight(S):0;big+=bs.size()>20;
      if(fo)fprintf(fo,"%ld;%d;%d;%s;%s;%s;%.5g\n",fr-1,(int)r.ok,S.herr(),fin.size()>60?"-":js(fin).c_str(),U.size()>60?"-":js(U).c_str(),bs.size()>60?"-":js(bs).c_str(),w);}
    printf("{\"tag\":\"%s\",\"rber\":%.6g,\"seed\":%lu,\"frames\":%ld,\"ferr\":%ld,\"fer\":%.4g,\"undetected\":%ld,\"big\":%ld,\"avgit\":%.3f,\"sec\":%.1f,\"kfps\":%.1f}\n",tag.c_str(),f.ch.rber,seed,fr,fe,(double)fe/fr,und,big,(double)its/fr,now()-t0,fr/1e3/(now()-t0));if(fo)fclose(fo);return 0;}

  if(cmd=="crit"){ // noise-free: smallest number of strong-wrong bits inside the set that makes the decoder fail (over several codewords)
    string in=a.s("list",""),out=a.s("out","");int nc=a.i("cw",4),kmax=a.i("kmax",5);u64 seed=a.f("seed",7);a.check();Mix M(c,f,in,.1,f.q==2?vector<double>{.5}:vector<double>{.1,.3,.1},.1);FILE*fo=fopen(out.c_str(),"w");Xo g(seed,5);map<string,map<int,long>> H;double t0=now();
    for(auto&t:M.t){int kc=99;long nf=0;for(int k=1;k<=min(kmax,t.a)&&kc==99;k++){for(int m=0;m<1<<t.a;m++)if(__builtin_popcount(m)==k)for(int r=0;r<nc;r++){S.word(g);S.ev.clear();for(int j=0;j<t.a;j++)if(m>>j&1)S.ev.push_back({t.b[j],(u8)f.good[1-S.bit(t.b[j])]});S.loadL(d);Res o=d.run();if(!o.ok||S.wrong(d))nf++;}if(nf)kc=k;}
      H["("+to_string(t.a)+","+to_string(t.bv)+")"][kc]++;fprintf(fo,"%d %d %s %d %.4f\n",t.a,t.bv,js(t.b).c_str(),kc,(double)nf/nc);}
    fclose(fo);for(auto&h:H){printf("%s",h.first.c_str());for(auto&x:h.second)printf("  crit%d:%ld",x.first,x.second);printf("\n");}fprintf(stderr,"%.0fs\n",now()-t0);return 0;}
  if(cmd=="pilot"){ // per-set failure contribution with only that set biased; used ONLY to choose mixture weights
    string in=a.s("list",""),out=a.s("out","");int n=a.i("n",32);u64 seed=a.f("seed",7);auto sh=a.v("share","0.5");double tmax=a.f("tmax",1e9);a.check();Mix M(c,f,in,.1,sh,.1);FILE*fo=fopen(out.c_str(),"w");Xo g(seed,77);double t0=now(),tot=0;long done=0;
    for(size_t i=0;i<M.t.size();i++){auto&t=M.t[i];double s1=0,s2=0;int nf=0;for(int r=0;r<n;r++){S.word(g);S.noise(g);int sf=g.next()%c.Z;double l=M.bias(S,g,i,sf);S.loadL(d);Res o=d.run();if(!o.ok||S.wrong(d)){Fail X=analyse(d,S,10);bool sup=true;for(int b:t.b)sup&=binary_search(X.bs.begin(),X.bs.end(),b/c.Z*c.Z+(b+sf)%c.Z);if(!sup)continue;double w=exp(-l);s1+=w;s2+=w*w;nf++;}}
      tot+=c.Z*s1/n;fprintf(fo,"%d %d %s %.4g %.4g\n",t.a,t.bv,js(t.b).c_str(),sqrt(s2/n)*c.Z,s1/n*c.Z);done++;if(now()-t0>tmax){fprintf(stderr,"pilot timeout at %ld of %zu\n",done,M.t.size());break;}}
    fclose(fo);printf("{\"sets\":%ld,\"naive_union\":%.4g,\"sec\":%.0f}\n",done,tot,now()-t0);return 0;}
  if(cmd=="is"){ string in=a.s("list",""),out=a.s("out",""),tag=a.s("tag","");long n=a.f("frames",1e6);u64 seed=a.f("seed",7);double a0=a.f("a0",.1),um=a.f("umix",.1),tmax=a.f("tmax",1e9);auto sh=a.v("share","0.5");a.check();Mix M(c,f,in,a0,sh,um);Xo g(seed,4242);double t0=now();FILE*fo=out.empty()?0:fopen(out.c_str(),"w");
    long i=0,nf=0,nb=0;double s1=0,s2=0,mxw=0,sb=0,sb2=0,wall=0,wn=0;
    for(;i<n;i++){if((i&255)==0&&now()-t0>tmax)break;S.word(g);S.noise(g);double u=g.u()-a0;int k=-1;if(u>=0){k=M.pick(u);M.bias(S,g,k,g.next()%c.Z);}bool chk=(i&63)==0;S.loadL(d);Res o=d.run();bool bad=!o.ok||S.wrong(d);if(!bad&&!chk)continue;double w=M.weight(S);if(chk){wall+=w;wn++;}if(!bad)continue;
      nf++;s1+=w;s2+=w*w;mxw=max(mxw,w);Fail X=analyse(d,S,10);if(X.bs.size()>20){nb++;sb+=w;sb2+=w*w;}
      if(fo)fprintf(fo,"%d;%.6g;%d;%d;%d;%s\n",k,w,S.herr(),(int)X.bs.size(),X.bs.size()>40?-1:M.odd(X.bs),X.bs.size()>20?"-":js(X.bs).c_str());}
    double m=s1/i,se=sqrt((s2/i-m*m)/i),mf=(s1-sb)/i,sef=sqrt(((s2-sb2)/i-mf*mf)/i);
    printf("{\"tag\":\"%s\",\"rber\":%.6g,\"seed\":%lu,\"samples\":%ld,\"fails\":%ld,\"fer\":%.4g,\"se\":%.3g,\"rel\":%.3f,\"floor_fer\":%.4g,\"floor_se\":%.3g,\"big_fails\":%ld,\"maxshare\":%.4f,\"ess\":%.1f,\"meanw\":%.3f,\"sets\":%zu,\"sec\":%.0f}\n",tag.c_str(),f.ch.rber,seed,i,nf,m,se,se/m,mf,sef,nb,mxw/s1,s1*s1/s2,wall/wn,M.t.size(),now()-t0);if(fo)fclose(fo);return 0;}
  fprintf(stderr,"unknown command\n");return 2;}
