// E9a: copy of E4's e4.cpp; adds the iteration histogram to the output and --errs to mc; residuals up to 400 bits are written to --out.
#include "dec.h"
typedef unsigned __int128 u128_;
static double now(){return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();}
static vector<int> bitsOf(const vector<u64>&h,const vector<u64>&x){vector<int>o;for(size_t i=0;i<h.size();i++){u64 d=h[i]^x[i];while(d){o.push_back(i*64+__builtin_ctzll(d));d&=d-1;}}return o;}
static string js(const vector<int>&v){string s;for(size_t i=0;i<v.size();i++)s+=(i?" ":"")+to_string(v[i]);return s;}
// smallest residual over the last 10 iterations of the last stage that ran
static vector<int> residual(Dec2&d,const Spec&s,int stage,Sampler&S){vector<vector<u64>>tr;d.trace=&tr;d.stage(s.st[stage],S);d.trace=0;int T=tr.size();vector<int> best;size_t mn=1e9;for(int t=max(1,T-10);t<T;t++){auto b=bitsOf(tr[t],S.x);if(b.size()<=mn){mn=b.size();best=b;}}return best;}
struct Stat{long n=0,fe=0,und=0,big=0,its=0,retry=0,save=0;int mxit=0;vector<long> hist;double s1=0,s2=0,mx=0,sb=0;};
int main(int ac,char**av){if(ac<2)return 2;string cmd=av[1];Args a(ac,av);Code c;string cf=a.s("code","");c.load(cf);Chan ch=makeChan(a);
  double eps=a.f("eps",0); // extra probability that a cell reads as a strong wrong symbol (outliers); decoder LLRs stay those of the channel file
  if(eps>0)for(int x=0;x<2;x++){int g=x?0:ch.q-1;if(ch.q==2)g=1-x;for(int s=0;s<ch.q;s++)ch.P[x][s]*=1-eps;ch.P[x][g]+=eps;}
  if(eps>0){ch.rber=0;for(int i=0;i<ch.q;i++)ch.rber+=.5*(ch.llr[i]>0?ch.P[1][i]:ch.P[0][i]);}
  vector<Spec> sp;{string f=a.s("specs",""),only=a.s("only","");FILE*p=fopen(f.c_str(),"r");if(!p){perror(f.c_str());return 1;}char n[256],t[1024],ln[1500];auto keep=split(only,',');while(fgets(ln,1500,p)){if(ln[0]=='#'||sscanf(ln,"%255s %1023s",n,t)!=2)continue;if(only.empty()||find(keep.begin(),keep.end(),string(n))!=keep.end())sp.push_back(parseSpec(n,t,ch));}fclose(p);
    for(auto&k:keep){bool ok=false;for(auto&s:sp)ok|=s.name==k;if(!ok){fprintf(stderr,"no spec %s\n",k.c_str());return 2;}}}
  c.encoder(64,123);FChan f(ch,7,7);Dec2 d(c);Sampler S(c,f);string tag=a.s("tag",""),out=a.s("out","");u64 seed=a.f("seed",7);int ns=sp.size();double tmax=a.f("tmax",1e9);string code=cf.substr(cf.rfind('/')+1);code=code.substr(0,code.rfind('.'));
  string cname=ch.q==2?"bsc":a.s("dmc","");cname=cname.substr(cname.rfind('/')+1);double t0=now();vector<Stat> st(ns);for(auto&s:st)s.hist.resize(400);
  auto run=[&](int i,Stat&s,FILE*fo,long id,const u64*state,double w)->bool{Out o=d.decode(sp[i],S);s.n++;s.its+=o.it;s.retry+=o.stages>1;s.save+=o.stages>1&&o.ok;s.hist[min(o.it,399)]++;s.mxit=max(s.mxit,o.it);if(o.ok&&!S.wrong(d))return false;s.fe++;s.und+=o.ok;auto b=residual(d,sp[i],o.stages-1,S);s.big+=b.size()>20;
    if(w>0){s.s1+=w;s.s2+=w*w;s.mx=max(s.mx,w);if(b.size()>20)s.sb+=w;}
    if(fo){fprintf(fo,"%s;%ld;%d;%d;%zu;%.5g;%s",sp[i].name.c_str(),id,(int)o.ok,S.herr(),b.size(),w,b.size()>400?"-":js(b).c_str());if(state)fprintf(fo,";%lu:%lu:%lu:%lu",state[0],state[1],state[2],state[3]);fprintf(fo,"\n");}return true;};
  auto pr=[&](long n,const char*mode){for(int i=0;i<ns;i++){auto&s=st[i];printf("{\"mode\":\"%s\",\"tag\":\"%s\",\"code\":\"%s\",\"chan\":\"%s\",\"rber\":%.6g,\"mi\":%.6f,\"eps\":%g,\"spec\":\"%s\",\"txt\":\"%s\",\"seed\":%lu,\"frames\":%ld,\"ferr\":%ld,\"fer\":%.4g,\"und\":%ld,\"big\":%ld,",mode,tag.c_str(),code.c_str(),cname.c_str(),ch.rber,ch.mi(),eps,sp[i].name.c_str(),sp[i].txt.c_str(),seed,n,s.fe,(double)s.fe/n,s.und,s.big);
      long acc=0;int p=0;for(;p<399;p++){acc+=s.hist[p];if(acc>=.999*n)break;}
      if(!strcmp(mode,"is")){double m=s.s1/n,se=sqrt(max(0.,(s.s2/n-m*m)/n));printf("\"is\":%.4g,\"se\":%.3g,\"rel\":%.3f,\"maxshare\":%.4f,\"ess\":%.1f,\"bigshare\":%.4f,",m,se,m>0?se/m:0,s.s1>0?s.mx/s.s1:0,s.s2>0?s.s1*s.s1/s.s2:0,s.s1>0?s.sb/s.s1:0);}
      else printf("\"avgit\":%.4f,\"it999\":%d,\"maxit\":%d,\"retry\":%ld,\"saved\":%ld,",(double)s.its/n,p,s.mxit,s.retry,s.save);printf("\"hist\":[");int top=399;while(top>0&&!s.hist[top])top--;for(int h=0;h<=top;h++)printf("%s%ld",h?",":"",s.hist[h]);printf("],\"sec\":%.0f}\n",now()-t0);}};
  FILE*fo=out.empty()?0:fopen(out.c_str(),"w");
  if(cmd=="verify"){ // compare single-stage, single-phase specs with the frozen simulator's MS decoder, bit by bit
    long F=a.f("frames",2000);a.check();for(auto&s:sp){if(s.st.size()>1||s.st[0].ph.size()>1)continue;auto&T=s.st[0];Cfg g{};g.dec="nms";g.iters=T.iters;g.qp=T.qp;g.qm=T.qm;g.num=T.ph[0].num;g.off=T.ph[0].off;g.llr=T.ph[0].llr;g.thr=T.ph[0].thr;g.rec=T.ph[0].rec;if(g.thr.size())g.qm=8;MS m(c,g);Xo x(seed,999);long mis=0,fe=0;vector<u8> sym(c.N);
      for(long k=0;k<F;k++){S.word(x);S.noise(x);for(int i=0;i<c.N;i++)sym[i]=f.good[S.bit(i)];for(auto&e:S.ev)sym[e.first]=e.second;Res o=m.run(sym.data(),0);Out p=d.decode(s,S);bool bad=o.it!=p.it||o.ok!=p.ok;for(int i=0;i<c.N;i++)bad|=(d.hd[i/64]>>(i%64)&1)!=m.hd[i];mis+=bad;fe+=!p.ok;}
      printf("{\"mode\":\"verify\",\"code\":\"%s\",\"chan\":\"%s\",\"rber\":%g,\"spec\":\"%s\",\"frames\":%ld,\"mismatch\":%ld,\"ferr\":%ld}\n",code.c_str(),cname.c_str(),ch.rber,s.name.c_str(),F,mis,fe);}return 0;}
  if(cmd=="wf"){ // every spec on the same frames
    long F=a.f("frames",1e5),emin=a.f("errs",1e9);a.check();Xo g(seed,999);long n=0;for(;n<F;n++){if((n&255)==0){if(now()-t0>tmax)break;long m=1e18;for(auto&s:st)m=min(m,s.fe);if(m>=emin)break;}u64 q[4];memcpy(q,g.s,32);S.word(g);S.noise(g);for(int i=0;i<ns;i++)run(i,st[i],fo,n,q,0);}pr(n,"wf");return 0;}
  if(cmd=="mc"){ // spec 0 = single-stage base decoder. Others must share its first kmin iterations, so they are evaluated only on frames base has not finished by then: exact, not approximate.
    long F=a.f("frames",1e6),emin=a.f("errs",1e9);a.check();int kmin=1000;for(int i=1;i<ns;i++){int k=sharedPrefix(sp[0].st[0],sp[i].st[0]);if(k<4){fprintf(stderr,"%s shares only %d iterations with base\n",sp[i].name.c_str(),k);return 2;}kmin=min(kmin,k);}
    Xo g(seed,999);long n=0;vector<long> h(400);for(;n<F;n++){if((n&1023)==0&&(now()-t0>tmax||st[0].fe>=emin))break;u64 q[4];memcpy(q,g.s,32);S.word(g);S.noise(g);Out o=d.decode(sp[0],S);bool bad=!o.ok||S.wrong(d);
      if(bad)run(0,st[0],fo,n,q,0);else{st[0].its+=o.it;st[0].hist[o.it]++;st[0].mxit=max(st[0].mxit,o.it);}
      for(int i=1;i<ns;i++){if(bad||o.it>kmin)run(i,st[i],fo,n,q,0);else{st[i].its+=o.it;st[i].hist[o.it]++;st[i].mxit=max(st[i].mxit,o.it);}}
      if(fo&&(n&0xFFFFF)==0){fflush(fo);FILE*pf=fopen((out+".progress").c_str(),"w");fprintf(pf,"%ld %.0f",n,now()-t0);for(auto&s:st)fprintf(pf," %ld",s.fe);fprintf(pf,"\n");fclose(pf);}}
    pr(n,"mc");return 0;}
  if(cmd=="fw"){ // E9a, BSC only: P(fail | exactly w channel errors), positions uniform. FER(p)=sum_w Binomial(w;N,p) P(fail|w) holds exactly on a BSC.
    if(ch.q!=2)return 2;long F=a.f("frames",1e6),emin=a.f("errs",1e9);int w=a.i("w",0);a.check();Xo g(seed,555);long n=0;vector<char> mk(c.N);for(;n<F;n++){if((n&255)==0&&(now()-t0>tmax||st[0].fe>=emin))break;u64 q[4];memcpy(q,g.s,32);S.word(g);S.ev.clear();
      while((int)S.ev.size()<w){int i=((u128_)g.next()*c.N)>>64;if(!mk[i]){mk[i]=1;S.ev.push_back({i,(u8)(1-f.good[S.bit(i)])});}}for(auto&e:S.ev)mk[e.first]=0;
      Out o=d.decode(sp[0],S);bool bad=!o.ok||S.wrong(d);if(bad)run(0,st[0],fo,n,q,0);else{st[0].its+=o.it;st[0].hist[o.it]++;st[0].mxit=max(st[0].mxit,o.it);}
      for(int i=1;i<ns;i++)if(bad)run(i,st[i],0,n,q,0);else{st[i].its+=o.it;st[i].hist[o.it]++;}}pr(n,"fw");return 0;}
  if(cmd=="replay"){ // rerun other specs on failures saved by wf/mc (same channel options!)
    string in=a.s("in",""),sel=a.s("sel","");int small=a.i("small",0);a.check();FILE*p=fopen(in.c_str(),"r");char*ln=0;size_t cap=0;long n=0;while(getline(&ln,&cap,p)>0){auto v=split(ln,';');if(v[0]!=sel||(small&&v[6]=="-"))continue;Xo g(0);auto q=split(v[7],':');for(int i=0;i<4;i++)g.s[i]=stoull(q[i]);S.word(g);S.noise(g);if(S.herr()!=stoi(v[3])){fprintf(stderr,"replay mismatch\n");return 1;}for(int i=0;i<ns;i++)run(i,st[i],fo,n,g.s,0);n++;}pr(n,"replay");return 0;}
  // ---- list-based tools
  auto sh=a.v("share",ch.q==2?"0.8":"0.02,0.2,0.7");string lst=a.s("list","");double al0=a.f("a0",.1),um=a.f("umix",.1);Mix M(c,f,lst,al0,sh,um);
  if(cmd=="crit"){ // noise-free: smallest number of strong wrong bits inside a listed set that fails; union = sum over sets of Z*#patterns*p^k at p=ref
    int kmax=a.i("kmax",9),nc=a.i("cw",1),amax=a.i("amax",9);double p=a.f("ref",.005);a.check();for(int i=0;i<ns;i++){Xo g(seed,5);map<string,map<int,long>>H;double un=0;map<int,double> byk;FILE*fc=out.empty()?0:fopen((out+"."+sp[i].name).c_str(),"w");
      for(auto&t:M.t){int kc=99;long nf=0;if(t.a<=amax)for(int k=2;k<=min(kmax,t.a)&&kc==99;k++){for(int m=0;m<1<<t.a;m++)if(__builtin_popcount(m)==k)for(int r=0;r<nc;r++){S.word(g);S.ev.clear();for(int j=0;j<t.a;j++)if(m>>j&1)S.ev.push_back({t.b[j],(u8)f.good[1-S.bit(t.b[j])]});Out o=d.decode(sp[i],S);nf+=!o.ok||S.wrong(d);}if(nf)kc=k;}
        H["("+to_string(t.a)+" "+to_string(t.bv)+")"][kc]++;if(kc<99){double u=c.Z*(double)nf/nc*pow(p,kc);un+=u;byk[kc]+=u;}if(fc)fprintf(fc,"%d %d %s %d %.4f\n",t.a,t.bv,js(t.b).c_str(),kc,(double)nf/nc);}
      if(fc)fclose(fc);map<int,long> tot;for(auto&h:H)for(auto&x:h.second)tot[x.first]+=x.second;printf("{\"mode\":\"crit\",\"code\":\"%s\",\"spec\":\"%s\",\"txt\":\"%s\",\"union\":%.4g,\"ref\":%g,\"sets\":{",code.c_str(),sp[i].name.c_str(),sp[i].txt.c_str(),un,p);bool z=0;for(auto&x:tot){printf("%s\"%d\":%ld",z?",":"",x.first,x.second);z=1;}printf("},\"mincls\":\"");for(auto&h:H)for(auto&x:h.second)if(x.first<=tot.begin()->first)printf("%s:%ld ",h.first.c_str(),x.second);printf("\",\"sec\":%.0f}\n",now()-t0);fflush(stdout);}return 0;}
  if(cmd=="pilot"){ // spec 0 only; as E3
    int n=a.i("n",16);a.check();Xo g(seed,77);double tot=0;for(size_t i=0;i<M.t.size();i++){auto&t=M.t[i];double s1=0,s2=0;for(int r=0;r<n;r++){S.word(g);S.noise(g);int sf=g.next()%c.Z;double l=M.bias(S,g,i,sf);Out o=d.decode(sp[0],S);if(!o.ok||S.wrong(d)){auto b=residual(d,sp[0],o.stages-1,S);bool sup=true;for(int v:t.b)sup&=binary_search(b.begin(),b.end(),v/c.Z*c.Z+(v+sf)%c.Z);if(!sup)continue;double w=exp(-l);s1+=w;s2+=w*w;}}tot+=c.Z*s1/n;fprintf(fo,"%d %d %s %.4g %.4g\n",t.a,t.bv,js(t.b).c_str(),sqrt(s2/n)*c.Z,s1/n*c.Z);}
    fclose(fo);printf("{\"mode\":\"pilot\",\"spec\":\"%s\",\"union\":%.4g,\"sec\":%.0f}\n",sp[0].name.c_str(),tot,now()-t0);return 0;}
  if(cmd=="is"){ // all specs on the same samples from the mixture; exact mixture weights
    long F=a.f("frames",1e5);a.check();Xo g(seed,4242);long n=0;for(;n<F;n++){if((n&255)==0&&now()-t0>tmax)break;S.word(g);S.noise(g);double u=g.u()-al0;if(u>=0){int k=M.pick(u);M.bias(S,g,k,g.next()%c.Z);}
      double w=0;for(int i=0;i<ns;i++){Out o=d.decode(sp[i],S);if(o.ok&&!S.wrong(d))continue;if(w==0)w=M.weight(S);run(i,st[i],fo,n,0,w);}}pr(n,"is");return 0;}
  fprintf(stderr,"unknown command\n");return 2;}
