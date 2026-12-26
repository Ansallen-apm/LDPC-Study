// QC-LDPC simulator for NAND-style high-rate codes.
// Every channel is a DMC P(s|x) with per-symbol LLR, so hard/soft/TLC/shifted reads share one path.
// Random (non-zero) codewords are used: quantised decoders break ties, so all-zero words would bias results.
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <vector>
using namespace std;
typedef uint64_t u64; typedef uint8_t u8; typedef int8_t i8; typedef int16_t i16;
static const int MAXZ=2048;

struct Args{ map<string,string> m;
  Args(int c,char**v){ for(int i=2;i<c;i++){ string a=v[i]; if(a.rfind("--",0)){fprintf(stderr,"bad arg %s\n",v[i]);exit(2);} 
      if(i+1>=c){fprintf(stderr,"missing value for %s\n",v[i]);exit(2);} m[a.substr(2)]=v[++i]; } }
  string s(string k,string d){auto i=m.find(k);string r=i==m.end()?d:i->second; used[k]=1; return r;}
  double f(string k,double d){string r=s(k,"");return r.empty()?d:stod(r);}
  int i(string k,int d){return (int)llround(f(k,d));}
  vector<double> v(string k,string d){vector<double>o;stringstream ss(s(k,d));string t;while(getline(ss,t,','))if(!t.empty())o.push_back(stod(t));return o;}
  void check(){for(auto&k:m)if(!used.count(k.first)){fprintf(stderr,"unknown option --%s\n",k.first.c_str());exit(2);}}
  map<string,int> used; };

// ---------- code ----------
struct Edge{int r,c,s;};           // check z of layer r connects to bit (z+s)%Z of column c
struct Code{ int mb,nb,Z,N,M,rank=0; vector<Edge> e; vector<vector<int>> row,col; vector<vector<u8>> pool;
  void index(){N=nb*Z;M=mb*Z;row.assign(mb,{});col.assign(nb,{});for(size_t i=0;i<e.size();i++){row[e[i].r].push_back(i);col[e[i].c].push_back(i);} }
  void load(const string&f){FILE*p=fopen(f.c_str(),"r");if(!p){perror(f.c_str());exit(1);} if(fscanf(p,"%d %d %d",&mb,&nb,&Z)!=3)exit(1);
    if(Z>MAXZ){fprintf(stderr,"Z too large\n");exit(1);}
    for(int r=0;r<mb;r++)for(int c=0;c<nb;c++){int s;if(fscanf(p,"%d",&s)!=1){fprintf(stderr,"short file\n");exit(1);}if(s>=0)e.push_back({r,c,s%Z});}fclose(p);index();}
  // Gaussian elimination -> rank and a pool of uniformly random codewords
  void encoder(int npool,u64 seed){ int W=(N+63)/64; vector<u64> A((size_t)M*W);
    for(auto&x:e)for(int z=0;z<Z;z++){int c=x.c*Z+(z+x.s)%Z;A[(size_t)(x.r*Z+z)*W+c/64]^=1ull<<(c%64);}
    vector<int> piv; int r=0;
    for(int c=N-1;c>=0&&r<M;c--){int p=-1;for(int i=r;i<M;i++)if(A[(size_t)i*W+c/64]>>(c%64)&1){p=i;break;} if(p<0)continue;
      u64*R=&A[(size_t)r*W]; if(p!=r)swap_ranges(R,R+W,&A[(size_t)p*W]);
      for(int i=0;i<M;i++)if(i!=r&&(A[(size_t)i*W+c/64]>>(c%64)&1)){u64*T=&A[(size_t)i*W];for(int w=0;w<W;w++)T[w]^=R[w];}
      piv.push_back(c);r++;}
    rank=r; mt19937_64 g(seed); vector<char> isp(N);for(int c:piv)isp[c]=1;
    for(int k=0;k<npool;k++){vector<u64>x(W);for(int c=0;c<N;c++)if(!isp[c]&&(g()>>63))x[c/64]|=1ull<<(c%64);
      vector<u8> cw(N);for(int c=0;c<N;c++)cw[c]=x[c/64]>>(c%64)&1;
      for(int i=0;i<r;i++){u64 a=0;u64*R=&A[(size_t)i*W];for(int w=0;w<W;w++)a^=R[w]&x[w];cw[piv[i]]=__builtin_parityll(a);}
      for(int a=0;a<mb;a++)for(int z=0;z<Z;z++){int p=0;for(int i:row[a])p^=cw[e[i].c*Z+(z+e[i].s)%Z];if(p){fprintf(stderr,"encoder bug\n");exit(1);}}
      pool.push_back(cw);} } };

// Greedy QC construction: balanced rows, no 4-cycles, minimum 6-cycles over many trials.
struct Gen{ int mb,nb,Z; vector<int> cnt; vector<vector<int>> D; // D[a*mb+b]: differences s_a-s_b used
  int& C(int a,int b,int d){return cnt[(a*mb+b)*Z+d];}
  long count6(){long t=0;for(int a=0;a<mb;a++)for(int b=a+1;b<mb;b++)for(int c=b+1;c<mb;c++)for(int x:D[a*mb+b])for(int y:D[b*mb+c])t+=C(c,a,((-(x+y))%Z+2*Z)%Z);
    return t-tri;} long tri=0; // tri = degenerate same-column triples
  Code run(vector<int> w,int trials,u64 seed){mt19937_64 g(seed);cnt.assign(mb*mb*Z,0);D.assign(mb*mb,{});Code cd;cd.mb=mb;cd.nb=nb;cd.Z=Z;vector<int>deg(mb);long six=0;
    for(int c=0;c<nb;c++){long best=1L<<60;vector<int>bR,bS;
      for(int t=0;t<trials&&best>0;t++){vector<pair<double,int>>o;for(int r=0;r<mb;r++)o.push_back({deg[r]+(g()%1000)/1001.0,r});sort(o.begin(),o.end());
        vector<int>R,S;for(int i=0;i<w[c];i++){R.push_back(o[i].second);S.push_back(g()%Z);}
        bool bad=false;long k=0;
        for(int i=0;i<w[c]&&!bad;i++)for(int j=i+1;j<w[c]&&!bad;j++){int a=R[i],b=R[j],d=(S[i]-S[j]+Z)%Z;if(C(a,b,d)||C(b,a,(Z-d)%Z)){bad=true;break;}
          for(int q=0;q<mb;q++)if(q!=a&&q!=b)for(int x:D[b*mb+q])k+=C(q,a,((-(d+x))%Z+2*Z)%Z);}
        if(bad)continue; if(k<best){best=k;bR=R;bS=S;}}
      if(bR.empty()){fprintf(stderr,"no 4-cycle-free column at %d\n",c);exit(1);}
      six+=best;int W=bR.size();tri+=W*(W-1)*(W-2)/6;
      for(int i=0;i<W;i++){deg[bR[i]]++;cd.e.push_back({bR[i],c,bS[i]});for(int j=0;j<W;j++)if(i!=j){int d=(bS[i]-bS[j]+Z)%Z;C(bR[i],bR[j],d)++;D[bR[i]*mb+bR[j]].push_back(d);}}}
    fprintf(stderr,"mb=%d nb=%d Z=%d base 6-cycles: greedy=%ld recount=%ld (0 => girth>=8)\n",mb,nb,Z,six,count6());cd.index();return cd;}};
static void save(const Code&c,const string&f){vector<int>B(c.mb*c.nb,-1);for(auto&x:c.e)B[x.r*c.nb+x.c]=x.s;FILE*p=fopen(f.c_str(),"w");fprintf(p,"%d %d %d\n",c.mb,c.nb,c.Z);
  for(int r=0;r<c.mb;r++){for(int k=0;k<c.nb;k++)fprintf(p,"%d%c",B[r*c.nb+k],k+1==c.nb?'\n':' ');}fclose(p);}

// ---------- channel ----------
static double Qf(double x){return .5*erfc(x/sqrt(2));}
static double Qinv(double p){double a=-10,b=10;for(int i=0;i<100;i++){double m=(a+b)/2;(Qf(m)>p?a:b)=m;}return (a+b)/2;}
struct Chan{ int q=0; vector<double> P[2],llr,truellr; double rber=0;
  void add(double p0,double p1){P[0].push_back(p0);P[1].push_back(p1);q++;}
  void finish(){for(int i=0;i<q;i++){truellr.push_back(log(max(P[0][i],1e-300)/max(P[1][i],1e-300)));} if(llr.empty())llr=truellr;
    rber=0;for(int i=0;i<q;i++)rber+=.5*(llr[i]>0?P[1][i]:P[0][i]);}
  double mi()const{double c=0;for(int i=0;i<q;i++){double a=(P[0][i]+P[1][i])/2;for(int x=0;x<2;x++)if(P[x][i]>0)c+=.5*P[x][i]*log2(P[x][i]/a);}return c;}
  double disp()const{double c=mi(),v=0;for(int i=0;i<q;i++){double a=(P[0][i]+P[1][i])/2;for(int x=0;x<2;x++)if(P[x][i]>0){double l=log2(P[x][i]/a);v+=.5*P[x][i]*(l-c)*(l-c);}}return v;} };
// symmetric AWGN read with levels +-t_i ; hard RBER p fixes sigma
static Chan awgnReads(double p,vector<double> t){double sg=1/Qinv(p);vector<double>b;for(double x:t){b.push_back(x);if(x>0)b.push_back(-x);}sort(b.rbegin(),b.rend());Chan c;
  double u0=0,u1=0;for(size_t i=0;i<=b.size();i++){double a0=i<b.size()?Qf((b[i]-1)/sg):1,a1=i<b.size()?Qf((b[i]+1)/sg):1;c.add(a0-u0,a1-u1);u0=a0;u1=a1;}return c;}
static Chan makeChan(Args&a){ string t=a.s("chan","bsc");double p=a.f("p",.005);Chan c;
  if(t=="bsc"){c.add(1-p,p);c.add(p,1-p);}
  else if(t=="soft2"||t=="soft3"){ // 3 or 7 reads, thresholds maximise mutual information
    int k=t=="soft2"?1:3;double sg=1/Qinv(p);vector<double>b;double best=-1;
    if(k==1){for(double x=.01;x<1.5;x+=.01){double m=awgnReads(p,{0,x*sg}).mi();if(m>best){best=m;b={0,x*sg};}}}
    else for(double d=.02;d<1.2;d+=.01)for(double g=1;g<1.6;g+=.1){double m=awgnReads(p,{0,d*sg,2*d*g*sg,3*d*g*g*sg}).mi();if(m>best){best=m;b={0,d*sg,2*d*g*sg,3*d*g*g*sg};}}
    c=awgnReads(p,b);}
  else if(t=="tlc"){ // synthetic 8-level Gaussian model. page: 0 lower(1 read) 1 middle(2) 2 upper(4) for 1-2-4 Gray
    int page=a.i("page",2);double sg=a.f("sigma",.17),e=a.f("esig",1.8),shift=a.f("shift",0),ret=a.f("ret",0),delta=a.f("delta",0);int soft=a.i("softreads",1);
    static const int G[8]={7,6,4,5,1,0,2,3}; // bit0 upper(4 transitions), bit1 middle(2), bit2 lower(1)
    int bit=page==0?2:page==1?1:0; vector<double>mu(8),s(8);for(int i=0;i<8;i++){mu[i]=i-ret*i/7.0;s[i]=sg*(i==0?e:1)*(1+ret*i/7.0*.5);}
    vector<double> th;for(int i=0;i<7;i++)if((G[i]^G[i+1])>>bit&1){double lo=mu[i],hi=mu[i+1];for(int k=0;k<60;k++){double m=(lo+hi)/2;double f=exp(-.5*pow((m-mu[i])/s[i],2))/s[i]-exp(-.5*pow((m-mu[i+1])/s[i+1],2))/s[i+1];(f>0?lo:hi)=m;}th.push_back((lo+hi)/2);}
    if(delta<=0)delta=.45*sg;
    auto build=[&](double sh){int H=soft==1?0:soft==3?1:3;vector<vector<double>>lv; // symbol = (hard bit, reliability region)
      Chan o;int R=2*H+2;int Q2=R; vector<double>P0(Q2),P1(Q2);
      for(int i=0;i<8;i++){int b=G[i]>>bit&1;vector<double>&P=b?P1:P0;vector<double>bd;for(double x:th)for(int h=-H;h<=H;h++)bd.push_back(x+sh+h*delta);sort(bd.begin(),bd.end());
        int hb=G[0]>>bit&1;double u=0;for(size_t k=0;k<=bd.size();k++){double F=k<bd.size()?1-Qf((bd[k]-mu[i])/s[i]):1;
          // region k: position within the 2H+1 comb gives signed reliability
          int comb=2*H+1,ti=k/comb,pos=k%comb;int before=(hb+ti)&1; // bit value left of threshold ti
          int rel;int bv; if(pos==0){bv=before;rel=H;} else {bool right=pos>H;bv=right?before^1:before;rel=right?pos-H-1:H-pos;}
          P[bv*(H+1)+rel]+=(F-u)/4;u=F;}}
      for(int k=0;k<Q2;k++)o.add(P0[k],P1[k]);return o;};
    c=build(shift); if(a.i("llrmatched",1)==0){Chan r=build(0);r.finish();c.llr=r.truellr;} }
  else if(t=="file"){ // frozen DMC: one "P(s|0) P(s|1) LLR" line per symbol, '#' comments; written by channels.py
    string fn=a.s("dmc","");FILE*fp=fopen(fn.c_str(),"r");if(!fp){perror(fn.c_str());exit(1);}char ln[512];
    while(fgets(ln,512,fp)){double x,y,l;if(ln[0]!='#'&&sscanf(ln,"%lf %lf %lf",&x,&y,&l)==3){c.add(x,y);c.llr.push_back(l);}}fclose(fp);if(c.q<2||c.q>16){fprintf(stderr,"bad dmc\n");exit(1);}}
  else {fprintf(stderr,"unknown chan\n");exit(2);}
  double as=a.f("asllr",0); if(as>0){ // LLRs designed for a different RBER (mismatch test, bsc only)
    c.llr={log((1-as)/as),-log((1-as)/as)};}
  c.finish(); return c;}

struct Rng{u64 s;Rng(u64 x):s(x){} u64 next(){u64 z=(s+=0x9E3779B97F4A7C15ull);z=(z^z>>30)*0xBF58476D1CE4E5B9ull;z=(z^z>>27)*0x94D049BB133111EBull;return z^z>>31;}};

// ---------- decoders ----------
struct Cfg{ string dec; int iters; int qp,qm,num,off,gamma; bool flood,single,scms; vector<int> thr,rec; double alpha,pflip;vector<int> mom;int delta;int tmin;vector<int>w; vector<int> llr;vector<float> fl;vector<int> bfw;int relscale; };
struct Res{int it;bool ok;};static bool layerStat=false;static atomic<long> layerSum{0};

struct Dec{ const Code&c;const Cfg&g;int Z; vector<u8> hd; Dec(const Code&c,const Cfg&g):c(c),g(g),Z(c.Z),hd(c.N){} virtual ~Dec(){} virtual Res run(const u8*sym,u64 seed)=0;
  alignas(64) u8 sy[MAXZ];
  bool synd(){for(int r=0;r<c.mb;r++){memset(sy,0,Z);for(int i:c.row[r]){const Edge&e=c.e[i];const u8*h=&hd[e.c*Z];int a=Z-e.s;for(int z=0;z<a;z++)sy[z]^=h[z+e.s];for(int z=0;z<e.s;z++)sy[a+z]^=h[z];}
      u8 o=0;for(int z=0;z<Z;z++)o|=sy[z];if(o)return false;}return true;} };

template<class T> static inline void rotr(T*d,const T*s,int sh,int Z){memcpy(d,s+sh,(Z-sh)*sizeof(T));memcpy(d+Z-sh,s,sh*sizeof(T));}
template<class T> static inline void rotw(T*d,const T*s,int sh,int Z){memcpy(d+sh,s,(Z-sh)*sizeof(T));memcpy(d,s+Z-sh,sh*sizeof(T));}

// quantised min-sum (NMS/OMS/SCMS/single-min/RCQ), layered or flooding
struct MS:Dec{ vector<i16> L,Ln,ch;vector<i16> R,Qe;vector<i8> prev;int maxw=0;
  MS(const Code&c,const Cfg&g):Dec(c,g),L(c.N),Ln(c.N),ch(c.N),R(c.e.size()*c.Z),prev(c.e.size()*c.Z){for(auto&r:c.row)maxw=max(maxw,(int)r.size());Qe.resize(maxw*Z);}
  Res run(const u8*sym,u64)override{ const int P=(1<<(g.qp-1))-1,Mx=(1<<(g.qm-1))-1;const int nt=g.thr.size();
    for(int i=0;i<c.N;i++)ch[i]=g.llr[sym[i]];L=ch;fill(R.begin(),R.end(),0);fill(prev.begin(),prev.end(),0);
    for(int i=0;i<c.N;i++)hd[i]=L[i]<0; if(synd())return{0,true};
    alignas(64) i16 m1[MAXZ],m2[MAXZ],ix[MAXZ],sg[MAXZ],o1[MAXZ],o2[MAXZ],t[MAXZ];
    for(int it=1;it<=g.iters;it++){ if(g.flood)Ln=ch;
      for(int r=0;r<c.mb;r++){auto&row=c.row[r];int w=row.size();for(int z=0;z<Z;z++){m1[z]=m2[z]=9999;ix[z]=0;sg[z]=0;}
        for(int k=0;k<w;k++){const Edge&e=c.e[row[k]];i16*q=&Qe[k*Z],*rr=&R[(size_t)row[k]*Z];rotr(q,&L[e.c*Z],e.s,Z);
          for(int z=0;z<Z;z++){int v=q[z]-rr[z];q[z]=v>P?P:v<-P?-P:v;}
          if(g.scms){i8*pv=&prev[(size_t)row[k]*Z];for(int z=0;z<Z;z++){i8 s=q[z]<0?-1:1;t[z]=(pv[z]*s<0)?0:q[z];pv[z]=pv[z]*s<0?0:s;}}else memcpy(t,q,Z*2);
          for(int z=0;z<Z;z++){i16 a=t[z]<0?-t[z]:t[z];o1[z]=a>Mx?Mx:a;}
          if(nt){for(int z=0;z<Z;z++){i16 a=o1[z],l=0;for(int j=0;j<nt;j++)l+=a>=g.thr[j];o1[z]=l;}}
          for(int z=0;z<Z;z++){i16 a=o1[z];sg[z]^=(q[z]<0);bool lt=a<m1[z];m2[z]=lt?m1[z]:(a<m2[z]?a:m2[z]);ix[z]=lt?k:ix[z];m1[z]=lt?a:m1[z];}}
        if(g.single)for(int z=0;z<Z;z++){int v=m1[z]+g.gamma;m2[z]=v>Mx?Mx:v;}
        if(nt){for(int z=0;z<Z;z++){int a=g.rec[0],b=g.rec[0];for(int j=1;j<=nt;j++){a+=(m1[z]>=j)*(g.rec[j]-g.rec[j-1]);b+=(m2[z]>=j)*(g.rec[j]-g.rec[j-1]);}o1[z]=a;o2[z]=b;}}
        else for(int z=0;z<Z;z++){int a=((m1[z]*g.num+8)>>4)-g.off,b=((m2[z]*g.num+8)>>4)-g.off;o1[z]=a<0?0:a;o2[z]=b<0?0:b;}
        for(int k=0;k<w;k++){const Edge&e=c.e[row[k]];i16*q=&Qe[k*Z],*rr=&R[(size_t)row[k]*Z];
          for(int z=0;z<Z;z++){i16 a=ix[z]==k?o2[z]:o1[z];bool s=sg[z]^(q[z]<0);rr[z]=s?-a:a;}
          if(g.flood){i16*d=&Ln[e.c*Z];int a=Z-e.s;for(int z=0;z<a;z++)d[z+e.s]+=rr[z];for(int z=0;z<e.s;z++)d[z]+=rr[a+z];}
          else{for(int z=0;z<Z;z++){int v=q[z]+rr[z];t[z]=v>P?P:v<-P?-P:v;}rotw(&L[e.c*Z],t,e.s,Z);}} if(layerStat){for(int i=0;i<c.N;i++)hd[i]=L[i]<0;if(synd()){layerSum+=(it-1)*c.mb+r+1;return{it,true};}}}
      if(g.flood)for(int i=0;i<c.N;i++){int v=Ln[i];L[i]=v>P?P:v<-P?-P:v;}
      for(int i=0;i<c.N;i++)hd[i]=L[i]<0; if(synd())return{it,true};}
    return{g.iters,false};}};

// floating-point layered sum-product: the reference decoder
struct SPA:Dec{ vector<float>L,R,Qe;SPA(const Code&c,const Cfg&g):Dec(c,g),L(c.N),R(c.e.size()*c.Z){size_t m=0;for(auto&r:c.row)m=max(m,r.size());Qe.resize(m*Z);}
  static inline float phi(float x){x=x<1e-6f?1e-6f:x>30?30:x;float t=expf(-x);return logf((1+t)/(1-t+1e-12f));}
  Res run(const u8*sym,u64)override{for(int i=0;i<c.N;i++)L[i]=g.fl[sym[i]];fill(R.begin(),R.end(),0);for(int i=0;i<c.N;i++)hd[i]=L[i]<0;if(synd())return{0,true};
    alignas(64) float S[MAXZ],t[MAXZ];alignas(64) int sg[MAXZ];
    for(int it=1;it<=g.iters;it++){for(int r=0;r<c.mb;r++){auto&row=c.row[r];int w=row.size();memset(S,0,sizeof S);memset(sg,0,sizeof sg);
        for(int k=0;k<w;k++){const Edge&e=c.e[row[k]];float*q=&Qe[k*Z],*rr=&R[(size_t)row[k]*Z];rotr(q,&L[e.c*Z],e.s,Z);for(int z=0;z<Z;z++){q[z]-=rr[z];S[z]+=phi(fabsf(q[z]));sg[z]^=q[z]<0;}}
        for(int k=0;k<w;k++){const Edge&e=c.e[row[k]];float*q=&Qe[k*Z],*rr=&R[(size_t)row[k]*Z];for(int z=0;z<Z;z++){float m=phi(S[z]-phi(fabsf(q[z])));rr[z]=(sg[z]^(q[z]<0))?-m:m;t[z]=q[z]+rr[z];}rotw(&L[e.c*Z],t,e.s,Z);}}
      for(int i=0;i<c.N;i++)hd[i]=L[i]<0;if(synd())return{it,true};}
    return{g.iters,false};}};

// bit flipping. Energy E = penalty*(x!=y) + #unsatisfied - momentum. Integer arithmetic only.
struct BF:Dec{ vector<u8> s,y;vector<i8> pen;vector<u8> age;BF(const Code&c,const Cfg&g):Dec(c,g),s(c.M),y(c.N),pen(c.N),age(c.N){}
  void full(){for(int r=0;r<c.mb;r++){u8*q=&s[r*Z];memset(q,0,Z);for(int i:c.row[r]){const Edge&e=c.e[i];const u8*h=&hd[e.c*Z];int a=Z-e.s;for(int z=0;z<a;z++)q[z]^=h[z+e.s];for(int z=0;z<e.s;z++)q[a+z]^=h[z];}}}
  bool zero(){u8 o=0;for(int i=0;i<c.M;i++)o|=s[i];return!o;}
  void energy(int j,i8*E){for(int z=0;z<Z;z++)E[z]=(hd[j*Z+z]^y[j*Z+z])?pen[j*Z+z]:-pen[j*Z+z]; // symmetric form of the GDBF channel term
    for(int i:c.col[j]){const Edge&e=c.e[i];const u8*q=&s[e.r*Z];int a=Z-e.s;for(int z=0;z<a;z++)E[z+e.s]+=2*q[z];for(int z=0;z<e.s;z++)E[z]+=2*q[a+z];}}
  Res run(const u8*sym,u64 seed)override{ for(int i=0;i<c.N;i++){y[i]=hd[i]=g.llr[sym[i]]<0;pen[i]=g.bfw[sym[i]];}full();if(zero())return{0,true};
    Rng rg(seed^0xABCDEF);alignas(64) i8 E[MAXZ];alignas(64) u8 f[MAXZ];
    if(g.dec=="clbf"){ // column-layered threshold BF; syndrome updated immediately
      int W=0;for(auto&x:c.col)W=max(W,(int)x.size());int top=2*W,T=top,stall=0;
      for(int it=1;it<=g.iters;it++){long nf=0;
        for(int j=0;j<c.nb;j++){int d=c.col[j].size();energy(j,E);int Tj=T-2*(W-d);int any=0;u64 rnd=0;bool pr=g.pflip<1&&stall>0;
          for(int z=0;z<Z;z++){f[z]=E[z]>=Tj;any+=f[z];} if(!any)continue;
          if(pr)for(int z=0;z<Z;z++)if(f[z]){rnd=rg.next();if((rnd>>11)*0x1p-53>=g.pflip){f[z]=0;any--;}}
          if(!any)continue; nf+=any;for(int z=0;z<Z;z++)hd[j*Z+z]^=f[z];
          for(int i:c.col[j]){const Edge&e=c.e[i];u8*q=&s[e.r*Z];int a=Z-e.s;for(int z=0;z<a;z++)q[z]^=f[z+e.s];for(int z=0;z<e.s;z++)q[a+z]^=f[z];}}
        if(zero())return{it,true};
        // threshold schedule: relax when nothing flips, tighten after a relaxed pass
        if(nf==0){T--;if(T<g.tmin){T=top-1;stall++;}} else if(T<top-g.delta)T++; else if(it>=1&&T==top)T--; }
      return{g.iters,false};}
    fill(age.begin(),age.end(),100);bool mom=g.dec=="mgdbf";double p=(g.dec=="gdbf")?1:g.pflip;vector<i8> EE(c.N);u64 pth=(u64)(p*4294967296.0);
    for(int it=1;it<=g.iters;it++){int mx=-100;for(int j=0;j<c.nb;j++){i8*e=&EE[j*Z];energy(j,e);if(mom){int n=g.mom.size();for(int z=0;z<Z;z++){u8 a=age[j*Z+z];if(a<n)e[z]-=g.mom[a];}}i8 q=-100;for(int z=0;z<Z;z++)q=max(q,e[z]);mx=max(mx,(int)q);}
      int T=mx-g.delta;for(int i=0;i<c.N;i++){if(EE[i]>=T&&(p>=1||(rg.next()>>32)<pth)){hd[i]^=1;age[i]=0;}else if(age[i]<100)age[i]++;}
      full();if(zero())return{it,true};}
    return{g.iters,false};}};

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
struct LB:Dec{ const Prog&p;int pc,lat;vector<u8> s2,meta,fl;vector<u8> y; vector<array<u8,64>> T;long flips=0;int lastw=0,rw=0;vector<int> tr;bool trace=false;vector<vector<int>> grp;long gcl=0;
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
    grpSum+=gc;gcl=gc;int w=rw;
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

#include "bf12.inc"
int main(int ac,char**av){ if(ac<2){fprintf(stderr,"usage: ldpcsim gen|info|sim [--opt val]\n");return 2;} string cmd=av[1];Args a(ac,av);
  if(cmd=="gen"){Gen g;g.mb=a.i("mb",16);g.nb=a.i("nb",144);g.Z=a.i("z",256);vector<int>w(g.nb,a.i("w",4));string f=a.s("out","code.txt");int t=a.i("trials",20000);u64 s=a.i("seed",1);a.check();
    if(g.Z>MAXZ)return 2; save(g.run(w,t,s),f);return 0;}
  Code c;c.load(a.s("code","code.txt"));
  if(cmd=="info"){a.check();c.encoder(1,1);size_t rmin=1e9,rmax=0;for(auto&r:c.row){rmin=min(rmin,r.size());rmax=max(rmax,r.size());}
    printf("{\"N\":%d,\"M\":%d,\"rank\":%d,\"K\":%d,\"rate\":%.5f,\"edges\":%zu,\"rowdeg\":[%zu,%zu]}\n",c.N,c.M,c.rank,c.N-c.rank,1-(double)c.rank/c.N,c.e.size()*c.Z,rmin,rmax);return 0;}
  Chan ch=makeChan(a);Cfg g;g.dec=a.s("dec","nms");g.iters=a.i("iters",20);g.qp=a.i("qp",8);g.qm=a.i("qm",6);g.num=a.i("num",12);g.off=a.i("off",0);g.gamma=a.i("gamma",1);
  g.flood=a.i("flood",0);g.single=a.i("single",0);g.scms=a.i("scms",0);for(double x:a.v("thr",""))g.thr.push_back(x);for(double x:a.v("rec",""))g.rec.push_back(x);
  if(g.thr.size()&&g.rec.size()!=g.thr.size()+1){fprintf(stderr,"rec must have thr+1 entries\n");return 2;}
  g.pflip=a.f("pflip",.9);g.delta=a.i("delta2",0);g.tmin=a.i("tmin",5);for(double x:a.v("mom","4,3,2,1"))g.mom.push_back(x);
  double scale=a.f("scale",0);int amp=a.i("amp",0);int lm=a.i("llrmax",(1<<(g.qm-1))-1);double big=0;for(double l:ch.llr)big=max(big,fabs(l));
  if(amp>0)scale=amp/big; if(scale<=0)scale=1; vector<double> tab=a.v("llrtab","");
  for(int i=0;i<ch.q;i++){double l=ch.llr[i]*scale;int v=lround(l);if(v==0)v=l>=0?1:-1;v=max(-lm,min(lm,v));if(tab.size()){if((int)tab.size()!=ch.q){fprintf(stderr,"llrtab size\n");return 2;}v=tab[i];}g.llr.push_back(v);g.fl.push_back(ch.llr[i]);}
  vector<double> bw=a.v("bfw","1");double lmin=1e9;for(double l:ch.llr)lmin=min(lmin,fabs(l));for(int i=0;i<ch.q;i++)g.bfw.push_back((int)(fabs(ch.llr[i])>.5*big?bw[0]:bw.back()));
  // defect pattern: contiguous run of bits read as random; known => decoder is given an erasure
  int burst=a.i("burst",0),known=a.i("known",0);
  long maxf=(long)a.f("frames",1e5);int maxe=a.i("errs",100);u64 seed=(u64)a.f("seed",7);int nth=a.i("threads",3);string tag=a.s("tag","");
  layerStat=a.i("layerstat",0);Prog prog;string lf=a.s("lut","");if(lf.size())prog.load(lf);int pc=a.i("pc",1),lat=a.i("lat",0),pair=a.i("pair",0);
  T12 t12(a);TuneArg ta(a);a.check();
  loadPool(c,a.s("code","code.txt"));int er=-1;if(known){er=ch.q;g.llr.push_back(0);g.fl.push_back(0);g.bfw.push_back(0);}
  uint32_t cdf[2][16];for(int x=0;x<2;x++){double u=0;for(int i=0;i<ch.q;i++){u+=ch.P[x][i];cdf[x][i]=(uint32_t)min(4294967295.0,u*4294967296.0);}cdf[x][ch.q-1]=0xFFFFFFFFu;}
  if(cmd=="tune12"){tune12(c,g,prog,t12,pc,lat,seed);return 0;}
  if(cmd=="multi"){multi(c,g,ch,big,cdf,t12,pc,lat,maxf,seed);return 0;}
  if(cmd=="sweep1"){sweep1(c,g,prog,t12,pc,lat,seed);return 0;}
  if(cmd=="tune"){tuneMain(c,g,prog,ta,pc,lat,cdf[0],ch.q,seed,nth);return 0;}
  Cfg g2=g;g2.dec="nms";g2.iters=20;g2.qm=8;/*E9a: fallback is u8*/g2.qp=6;g2.num=12;g2.off=0;g2.flood=g2.single=g2.scms=0;g2.thr={1,3,4,5,6,7,11};g2.rec={0,1,2,3,3,4,5,8};for(int i=0;i<ch.q;i++){int v=lround(ch.llr[i]*7/big);if(!v)v=ch.llr[i]>=0?1:-1;g2.llr[i]=max(-7,min(7,v));}
  vector<atomic<long>> J(pair?(g.iters+2)*22:0);for(auto&h:J)h=0;
  atomic<long> next{0},ferr{0},berr{0},und{0},itsum{0};vector<atomic<long>> hist(g.iters+1);for(auto&h:hist)h=0;long done=0;long batch=max(48L,(long)a.i("batch",192));
  vector<Dec*> ds;for(int t=0;t<nth;t++){Dec*d;if(g.dec=="lut")d=new LB(c,g,prog,pc,lat);else if(g.dec=="spa")d=new SPA(c,g);else if(g.dec=="nms")d=new MS(c,g);else if(g.dec=="gdbf"||g.dec=="pgdbf"||g.dec=="mgdbf"||g.dec=="clbf")d=new BF(c,g);else{fprintf(stderr,"unknown decoder\n");return 2;}ds.push_back(d);} vector<Dec*> d2;if(pair)for(int t=0;t<nth;t++)d2.push_back(new MS(c,g2));
  while(done<maxf&&ferr<maxe){long end=min(maxf,done+batch);next=done;vector<thread>th;
    for(int t=0;t<nth;t++)th.emplace_back([&,t]{vector<u8> sym(c.N);while(true){long f=next++;if(f>=end)break;Rng r(seed*1000003ull*0x9E3779B1ull+f*0xD1342543DE82EF95ull);const vector<u8>&x=c.pool[r.next()&63];
        for(int i=0;i<c.N;i+=2){u64 v=r.next();for(int k=0;k<2&&i+k<c.N;k++){uint32_t u=k?v>>32:(uint32_t)v;const uint32_t*F=cdf[x[i+k]];int s=0;while(s<ch.q-1&&u>=F[s])s++;sym[i+k]=s;}}
        if(burst){int p=r.next()%(c.N-burst+1);for(int i=0;i<burst;i++)sym[p+i]=known?er:(r.next()>>63?0:ch.q-1);}
        u64 ds_=r.next();Res o=ds[t]->run(sym.data(),ds_);
        if(pair){Res q{0,true};bool bad2=false;if(!o.ok||o.it>pair){/*E9a: u8 only on frames CL2 has not finished after `pair` iterations*/q=d2[t]->run(sym.data(),ds_);bad2=!q.ok;for(int i=0;i<c.N&&!bad2;i++)bad2=d2[t]->hd[i]!=x[i];}J[(o.ok?o.it:g.iters+1)*22+(bad2?21:q.it)]++;}
        long b=0;for(int i=0;i<c.N;i++)b+=ds[t]->hd[i]!=x[i];itsum+=o.it;hist[o.it]++;if(b||!o.ok){ferr++;berr+=b;if(o.ok)und++;}}});
    for(auto&t:th)t.join();done=end;if(batch<20000)batch*=2;}
  long acc=0;int p99=g.iters;for(int i=0;i<=g.iters;i++){acc+=hist[i];if(acc>=.999*done){p99=i;break;}}
  int K=c.N-c.rank;double C=ch.mi(),V=ch.disp();double na=Qf((c.N*C-K+.5*log2(c.N))/sqrt(c.N*V));
  printf("{\"tag\":\"%s\",\"rber\":%.6g,\"frames\":%ld,\"ferr\":%ld,\"fer\":%.4g,\"ber\":%.4g,\"undetected\":%ld,\"avgit\":%.3f,\"it999\":%d,\"mi\":%.6f,\"rate\":%.5f,\"na_fer\":%.4g,\"llr\":[",tag.c_str(),ch.rber,done,ferr.load(),(double)ferr/done,(double)berr/done/c.N,und.load(),(double)itsum/done,p99,C,(double)K/c.N,na);
  for(size_t i=0;i<g.llr.size();i++)printf("%s%d",i?",":"",g.llr[i]);printf("],\"avggrp\":%.3f,\"avglay\":%.3f,\"hist\":[",(double)grpSum/done,(double)layerSum/done);for(int i=0;i<=g.iters;i++)printf("%s%ld",i?",":"",hist[i].load());printf("]");
  if(pair){printf(",\"joint\":[");bool f=1;for(size_t i=0;i<J.size();i++)if(J[i]){printf("%s[%zu,%zu,%ld]",f?"":",",i/22,i%22,J[i].load());f=0;}printf("]");} printf("}\n");}
