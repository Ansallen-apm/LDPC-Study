// ================= E1 additions =================
#include <immintrin.h>
// LUT bit-flipping. Bit state = (strength, mismatch-with-channel, channel reliability); u = # unsatisfied checks (0..dv<=7).
// LUT index = u | weak<<3 | mismatch<<4 | chWeak<<5. Action: 0 keep/strong 1 keep/weak 2 flip/weak 3 flip/strong.
// Columns are processed in groups of pc (all columns of a group see the same syndrome); syndrome updates become visible
// lat groups later than the next one. pc=nb is flooding, pc=1,lat=0 ideal column-layered.
// Phase (which LUT) is selected by syndrome weight at iteration start: phase=#{thr_i : w<=thr_i}; from iteration
// kick on, every kper-th iteration uses the last LUT instead (deterministic trap breaker). kick=0 disables it.
// cache of encoder(64,123): Gaussian elimination dominates short runs. Bit-identical to the original pool.
static void loadPool(Code&c,const string&f){string b=f.substr(f.rfind('/')+1);string n="raw/pool_"+b+".bin";FILE*p=fopen(n.c_str(),"rb");
  if(p){vector<u8>v(c.N);if(fread(&c.rank,4,1,p)==1)while(fread(v.data(),1,c.N,p)==(size_t)c.N)c.pool.push_back(v);fclose(p);if(c.pool.size()==64)return;c.pool.clear();}
  c.encoder(64,123);n+=".tmp"+to_string((long)time(0))+to_string((size_t)&c);p=fopen(n.c_str(),"wb");if(p){fwrite(&c.rank,4,1,p);for(auto&v:c.pool)fwrite(v.data(),1,c.N,p);fclose(p);rename(n.c_str(),("raw/pool_"+b+".bin").c_str());}}
struct Prog{ int nl=0; vector<array<u8,64>> act; vector<int> thr; int dyn=0; /* dyn=1: phase follows the running syndrome weight every group instead of once per iteration */ int kick=0,kper=3,rst=0,rk=2; // from iteration rst on, each requested transition is suppressed with prob 2^-rk (LFSR); rst=0: never
  void load(const string&f){FILE*p=fopen(f.c_str(),"r");if(!p){perror(f.c_str());exit(1);}char b[256];
    while(fgets(b,256,p)){if(b[0]=='#'||b[0]=='\n')continue;string k(b,strcspn(b," "));char*v=b+k.size();
      if(k=="lut"){array<u8,64>a;a.fill(0);int n=0;for(char*q=v;*q;q++)if(*q>='0'&&*q<='3'){if(n<40)a[n/5*8+n%5]=*q-'0';n++;}if(n!=20&&n!=40){fprintf(stderr,"lut len %d\n",n);exit(1);}
        if(n==20)for(int i=0;i<32;i++)a[32+i]=a[i];act.push_back(a);nl++;}
      else if(k=="thr"){stringstream s(v);int x;while(s>>x)thr.push_back(x);}
      else if(k=="kick"){stringstream s(v);s>>kick>>kper;}
      else if(k=="dyn")dyn=atoi(v);
      else if(k=="rnd"){stringstream s(v);s>>rst>>rk;}
      else{fprintf(stderr,"bad prog key %s\n",k.c_str());exit(1);}}
    fclose(p);if(nl<(int)thr.size()+1+(kick>0)){fprintf(stderr,"too few luts\n");exit(1);}}
  string dump(bool soft)const{string o;for(auto&a:act){o+="lut ";for(int n=0;n<(soft?40:20);n++){if(n&&n%5==0)o+=' ';o+=char('0'+a[n/5*8+n%5]);}o+="\n";}
    o+="thr";for(int t:thr)o+=" "+to_string(t);o+="\nkick "+to_string(kick)+" "+to_string(kper)+"\nrnd "+to_string(rst)+" "+to_string(rk)+"\ndyn "+to_string(dyn)+"\n";return o;}
  void compile(vector<array<u8,64>>&T)const{T.assign(nl,{});for(int l=0;l<nl;l++)for(int i=0;i<64;i++){int a=act[l][(i&7)>4?(i&~7)|4:i],flip=a>=2,weak=a==1||a==2,mis=(i>>4&1)^flip;T[l][i]=(i&32)|mis<<4|weak<<3|flip;}} };
static atomic<long> grpSum{0}; // total column groups processed until syndrome==0 (or cap)
struct LB:Dec{ const Prog&p;int pc,lat;vector<u8> s2,meta,fl;vector<u8> y; vector<array<u8,64>> T;long flips=0;int lastw=0,rw=0;vector<int> tr;bool trace=false;vector<vector<int>> grp;
  LB(const Code&c,const Cfg&g,const Prog&p,int pc,int lat):Dec(c,g),p(p),pc(pc),lat(lat),s2(2*c.M+64),meta(c.N),fl(2*c.N+64),y(c.N){if(Z%64){fprintf(stderr,"Z%%64\n");exit(1);}for(auto&x:c.col)if(x.size()>7)exit(1);
    for(int j=0;j<c.nb;j+=pc){grp.push_back({});for(int k=j;k<min(c.nb,j+pc);k++)grp.back().push_back(k);} p.compile(T);}
  void apply(int j){u8*F=&fl[2*j*Z];for(int i:c.col[j]){const Edge&e=c.e[i];u8*q=&s2[2*e.r*Z];const u8*f=F+e.s;for(int z=0;z<Z;z+=64){__m512i qv=_mm512_loadu_si512(q+z),fv=_mm512_loadu_si512(f+z),v=_mm512_xor_si512(qv,fv);rw+=_mm_popcnt_u64(_mm512_test_epi8_mask(v,v))-_mm_popcnt_u64(_mm512_test_epi8_mask(qv,qv));_mm512_storeu_si512(q+z,v);_mm512_storeu_si512(q+Z+z,v);}}}
  bool compute(int j,__m512i L,Rng*rg){__m512i any=_mm512_setzero_si512();u8*F=&fl[2*j*Z];u8*M=&meta[j*Z];const u8*q[8];int d=0;for(int i:c.col[j])q[d++]=&s2[2*c.e[i].r*Z]+(Z-c.e[i].s);
    for(int z=0;z<Z;z+=64){__m512i a=_mm512_loadu_si512(M+z),a0=a;for(int k=0;k<d;k++)a=_mm512_add_epi8(a,_mm512_loadu_si512(q[k]+z));
      __m512i o=_mm512_permutexvar_epi8(a,L);if(rg){u64 m=~0ull;for(int k=0;k<p.rk;k++)m&=rg->next();o=_mm512_mask_mov_epi8(o,m,a0);}__m512i f=_mm512_and_si512(o,_mm512_set1_epi8(1));_mm512_storeu_si512(M+z,_mm512_and_si512(o,_mm512_set1_epi8(0x38)));any=_mm512_or_si512(any,f);_mm512_storeu_si512(F+z,f);_mm512_storeu_si512(F+Z+z,f);}
    return _mm512_test_epi8_mask(any,any);}
  int weight(){int w=0;for(int r=0;r<c.mb;r++){const u8*q=&s2[2*r*Z];for(int z=0;z<Z;z++)w+=q[z];}return w;}
  Res run(const u8*sym,u64 sd)override{ Rng rg(sd^0x5bd1e995);for(int i=0;i<c.N;i++){y[i]=g.llr[sym[i]]<0;bool wk=g.bfw[sym[i]]==0;meta[i]=wk?0x28:0;}
    for(int r=0;r<c.mb;r++){u8*q=&s2[2*r*Z];memset(q,0,Z);for(int i:c.row[r]){const Edge&e=c.e[i];const u8*h=&y[e.c*Z];int a=Z-e.s;for(int z=0;z<a;z++)q[z]^=h[z+e.s];for(int z=0;z<e.s;z++)q[a+z]^=h[z];}memcpy(q+Z,q,Z);}
    int it=0;rw=weight();if(trace)tr.assign(1,rw);vector<pair<int,int>> pend; // (group due, column)
    int G=grp.size();long gc=0;bool done=rw==0;
    while(!done&&it<g.iters){it++;int base=0;for(int t:p.thr)base+=rw<=t;bool kick=p.kick&&it>=p.kick&&(it-p.kick)%p.kper==0;if(kick)base=p.nl-1;__m512i L=_mm512_loadu_si512(T[base].data());
      for(int k=0;k<G;k++){ size_t n=0;for(;n<pend.size()&&pend[n].first<=k;n++)apply(pend[n].second);if(n)pend.erase(pend.begin(),pend.begin()+n);
        if(rw==0&&pend.empty()){done=true;break;}
        if(p.dyn&&!kick){int ph=0;for(int t:p.thr)ph+=rw<=t;L=_mm512_loadu_si512(T[ph].data());}
        gc++;for(int j:grp[k])if(compute(j,L,p.rst&&it>=p.rst?&rg:nullptr)){pend.push_back({k+1+lat,j});}}
      for(auto&x:pend)apply(x.second);pend.clear(); // pipeline drained at iteration end (lat cycles, charged in the cycle model)
      if(rw==0)done=true;if(trace)tr.push_back(rw);}
    grpSum+=gc;int w=rw;
    lastw=w;for(int i=0;i<c.N;i++)hd[i]=y[i]^(meta[i]>>4&1);
    return{it,w==0};} };
// ideal layer-granular stop for the MS engine: layers processed until the syndrome of the current hard decision is zero
struct TuneArg{int steps,F,onebit,nochan,soft;double lam;vector<double> ps;string out;int resample;double mg;
  TuneArg(Args&a){steps=a.i("steps",2000);F=a.i("tframes",400);onebit=a.i("onebit",0);nochan=a.i("nochan",0);soft=a.i("softin",0);lam=a.f("lam",30);out=a.s("out","");resample=a.i("resample",250);ps=a.v("tps","");mg=a.f("margin",0.004);}};
// random-mutation hill climbing on common random frames, frames resampled periodically (tuning seed only)
static void tuneMain(const Code&c,const Cfg&g,Prog p,const TuneArg&ta,int pc,int lat,const uint32_t*cdf,int q,u64 seed,int nth){
  vector<vector<u8>> S(ta.F);mt19937_64 m(seed);long base=0;
  auto sample=[&]{for(int f=0;f<ta.F;f++){Rng r(seed*77777+0x9E3779B97F4A7C15ull*(base+f+1));const auto&x=c.pool[r.next()&63];S[f].resize(c.N);for(int i=0;i<c.N;i++){uint32_t u=r.next()>>32;uint32_t cb[2];const uint32_t*F=cdf+16*x[i];if(ta.ps.size()){double P=ta.ps[f%ta.ps.size()];cb[0]=(uint32_t)((x[i]?P:1-P)*4294967295.0);cb[1]=~0u;F=cb;}int s=0;while(s<q-1&&u>=F[s])s++;S[f][i]=s;}}base+=ta.F;};
  auto eval=[&](const Prog&p,double&fail){vector<double> co(nth,0),fa(nth,0);vector<thread> th;for(int t=0;t<nth;t++)th.emplace_back([&,t]{LB d(c,g,p,pc,lat);for(int f=t;f<ta.F;f+=nth){Res o=d.run(S[f].data(),f+base);co[t]+=o.it+(o.ok?0:ta.lam*(.5+.5*min(1.,d.lastw/600.)));fa[t]+=!o.ok;}});for(auto&t:th)t.join();double s=0;fail=0;for(int t=0;t<nth;t++)s+=co[t],fail+=fa[t];fail/=ta.F;return s/ta.F;};
  sample();if(ta.steps==0){for(int f=0;f<ta.F;f++){LB d(c,g,p,pc,lat);d.trace=true;d.run(S[f].data(),0);for(int w:d.tr)printf("%d ",w);printf("\n");}return;}
  double fl,best=eval(p,fl);fprintf(stderr,"start cost %.4f fail %.4f\n",best,fl);
  for(int k=1;k<=ta.steps;k++){Prog n=p;int nm=1+(m()%3==0)+(m()%6==0);
    for(int j=0;j<nm;j++){int r=m()%12;if(r==0&&n.thr.size()){int i=m()%n.thr.size();n.thr[i]=max(0,(int)(n.thr[i]*(0.7+(m()%61)/100.)));}
      else if(r==1&&(n.kick||n.rst)){if(n.rst&&m()%2){if(m()&1)n.rst=max(1,n.rst+(int)(m()%5)-2);else n.rk=1+m()%4;}else if(m()&1)n.kick=max(2,n.kick+(int)(m()%5)-2);else n.kper=max(2,n.kper+(int)(m()%3)-1);}
      else{int l=m()%n.nl,i=(ta.soft?(m()&1)*32:0)+(m()&1)*16+(m()&1)*8+m()%5;int a=ta.onebit?(m()&1)*3:m()&3;n.act[l][i]=a;if(ta.onebit)n.act[l][i^8]=a;if(ta.nochan){n.act[l][i^16]=a;}
        if(!ta.soft){n.act[l][i+32]=n.act[l][i];n.act[l][(i^8)+32]=n.act[l][i^8];n.act[l][(i^16)+32]=n.act[l][i^16];}}}
    double f2,v=eval(n,f2);if(v<best-ta.mg){if(v<best)fprintf(stderr,"%d cost %.4f fail %.4f\n",k,v,f2);best=v;p=n;}
    if(k%ta.resample==0){sample();best=eval(p,fl);fprintf(stderr,"%d resample cost %.4f fail %.4f\n",k,best,fl);if(ta.out.size()){FILE*o=fopen(ta.out.c_str(),"w");fprintf(o,"%s",p.dump(ta.soft).c_str());fclose(o);}}}
  if(ta.out.size()){FILE*o=fopen(ta.out.c_str(),"w");fprintf(o,"%s",p.dump(ta.soft).c_str());fclose(o);}printf("%s",p.dump(ta.soft).c_str());}
