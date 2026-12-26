// Scalar reference models. ms_ref follows struct MS of sim/ldpcsim.cpp (quantisation, tie rule, rounding), bf_ref follows struct LB of
// experiments/e1-fast-bf/lutbf.inc. Written for clarity; frames(), Rng and the codeword pool reproduce the simulator's frames exactly.
#pragma once
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
using namespace std; typedef uint64_t u64; typedef uint8_t u8;
struct Edge{int r,c,s;};
struct Code{int mb,nb,Z,Z0,N,M;vector<Edge> e;vector<vector<int>> row,col;vector<vector<u8>> pool;
  void load(const char*f,int z){FILE*p=fopen(f,"r");if(!p||fscanf(p,"%d %d %d",&mb,&nb,&Z0)!=3)exit(1);Z=z?z:Z0;for(int r=0;r<mb;r++)for(int c=0;c<nb;c++){int s;if(fscanf(p,"%d",&s)!=1)exit(1);if(s>=0)e.push_back({r,c,s%Z});}fclose(p);
    N=nb*Z;M=mb*Z;row.assign(mb,{});col.assign(nb,{});for(size_t i=0;i<e.size();i++)row[e[i].r].push_back(i),col[e[i].c].push_back(i);}
  void loadpool(const char*f){FILE*p=fopen(f,"rb");int rk;if(!p||fread(&rk,4,1,p)!=1){fprintf(stderr,"no pool %s: all-zero codeword\n",f);pool.push_back(vector<u8>(N,0));return;}vector<u8>v(N);while(fread(v.data(),1,N,p)==(size_t)N)pool.push_back(v);fclose(p);}
  bool synd(const vector<u8>&h)const{for(auto&R:row)for(int z=0;z<Z;z++){int x=0;for(int i:R)x^=h[e[i].c*Z+(z+e[i].s)%Z];if(x)return false;}return true;}};
struct Rng{u64 s;Rng(u64 x):s(x){}u64 next(){u64 z=(s+=0x9E3779B97F4A7C15ull);z=(z^z>>30)*0xBF58476D1CE4E5B9ull;z=(z^z>>27)*0x94D049BB133111EBull;return z^z>>31;}};
// BSC frame f of the simulator (symbols: 0 = read 0, 1 = read 1)
static vector<u8> frame(const Code&c,double p,u64 seed,long f,const vector<u8>*&x){Rng r(seed*1000003ull*0x9E3779B1ull+f*0xD1342543DE82EF95ull);u64 pi=r.next()&63;x=&c.pool[pi%c.pool.size()];
  uint32_t t[2]={(uint32_t)min(4294967295.0,(1-p)*4294967296.0),(uint32_t)min(4294967295.0,p*4294967296.0)};vector<u8> s(c.N);
  for(int i=0;i<c.N;i+=2){u64 v=r.next();for(int k=0;k<2&&i+k<c.N;k++){uint32_t u=k?v>>32:(uint32_t)v;s[i+k]=u>=t[(*x)[i+k]];}}return s;}
struct MsRef{const Code&c;int qm,qp,num;vector<int> thr,rec; // thr non-empty: table output (ldpcsim --thr/--rec), |Q| not clipped first
 vector<int> L,R;int clean=0,cleanAt=0; // cleanAt: slots executed when mb consecutive clean slots are reached
  MsRef(const Code&c,int qm,int qp,int num,vector<int> thr={},vector<int> rec={}):c(c),qm(qm),qp(qp),num(num),thr(thr),rec(rec){}
  int out(int m)const{if(thr.empty())return (min(m,(1<<(qm-1))-1)*num+8)>>4;int i=0;for(int t:thr)i+=m>=t;return rec[i];}
  void init(const vector<int>&l){L=l;R.assign(c.e.size()*c.Z,0);clean=cleanAt=0;}
  bool layer(int r,int n){const int P=(1<<(qp-1))-1,Z=c.Z;auto&w=c.row[r];bool cl=true;vector<int> q(w.size());
    for(int z=0;z<Z;z++){int m1=9999,m2=9999,ix=0,sg=0,par=0;for(size_t k=0;k<w.size();k++){auto&e=c.e[w[k]];int l=L[e.c*Z+(z+e.s)%Z];par^=l<0;int v=l-R[w[k]*Z+z];v=v>P?P:v<-P?-P:v;q[k]=v;int a=abs(v);sg^=v<0;if(a<m1)m2=m1,m1=a,ix=k;else if(a<m2)m2=a;}
      int a1=out(m1),a2=out(m2);cl&=!par;
      for(size_t k=0;k<w.size();k++){auto&e=c.e[w[k]];int a=(int)k==ix?a2:a1;if(sg^(q[k]<0))a=-a;R[w[k]*Z+z]=a;int v=q[k]+a;v=v>P?P:v<-P?-P:v;int&l=L[e.c*Z+(z+e.s)%Z];cl&=(l<0)==(v<0);l=v;}}
    clean=cl?clean+1:0;if(clean>=c.mb&&!cleanAt)cleanAt=n+1;return cl;}
  vector<u8> hd()const{vector<u8> h(c.N);for(int i=0;i<c.N;i++)h[i]=L[i]<0;return h;}};
struct BfRef{const Code&c;int pc,lat;int lut[5][20],thr[3],kick,kper;vector<u8> h,st,s;int it=0;long gc=0;bool ok=false;
  BfRef(const Code&c,const char*f,int pc=4,int lat=2):c(c),pc(pc),lat(lat){FILE*p=fopen(f,"r");char b[256];int n=0;if(!p)exit(1);while(fgets(b,256,p)){string k(b,strcspn(b," "));char*v=b+k.size();if(k=="lut"){int j=0;for(char*q=v;*q&&j<20;q++)if(*q>='0'&&*q<='3')lut[n][j++]=*q-'0';n++;}
      else if(k=="thr")sscanf(v,"%d %d %d",thr,thr+1,thr+2);else if(k=="kick")sscanf(v,"%d %d",&kick,&kper);}fclose(p);}
  void apply(int j,const vector<u8>&f){for(int i:c.col[j]){auto&e=c.e[i];for(int z=0;z<c.Z;z++)s[e.r*c.Z+z]^=f[(z+e.s)%c.Z];}}
  int w()const{int a=0;for(u8 x:s)a+=x;return a;}
  void run(const vector<u8>&y,int maxit){h=y;st.assign(c.N,0);s.assign(c.M,0);for(int j=0;j<c.nb;j++)apply(j,vector<u8>(y.begin()+j*c.Z,y.begin()+(j+1)*c.Z));
    it=0;gc=0;ok=w()==0;int G=(c.nb+pc-1)/pc;struct P{int due,j;vector<u8> f;};vector<P> pend;
    while(!ok&&it<maxit){it++;int rw=w(),base=0;for(int t:thr)base+=rw<=t;if(kick&&it>=kick&&(it-kick)%kper==0)base=4;
      for(int k=0;k<G;k++){for(size_t i=0;i<pend.size();)if(pend[i].due<=k){apply(pend[i].j,pend[i].f);pend.erase(pend.begin()+i);}else i++;
        if(pend.empty()&&w()==0){ok=true;break;}gc++;
        for(int j=k*pc;j<min(c.nb,(k+1)*pc);j++){vector<u8> f(c.Z);bool any=false;for(int b=0;b<c.Z;b++){int u=0;for(int i:c.col[j]){auto&e=c.e[i];u+=s[e.r*c.Z+(b-e.s+c.Z)%c.Z];}if(u>4)u=4;
            int n=j*c.Z+b,a=lut[base][(h[n]^y[n])*10+st[n]*5+u];f[b]=a>=2;any|=f[b];st[n]=a==1||a==2;}
          if(any){for(int b=0;b<c.Z;b++)h[j*c.Z+b]^=f[b];pend.push_back({k+1+lat,j,f});}}}
      for(auto&x:pend)apply(x.j,x.f);pend.clear();if(w()==0)ok=true;}}};
