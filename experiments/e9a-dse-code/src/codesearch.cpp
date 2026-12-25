// E5: parametric QC-LDPC search. Simulated annealing (heat bath over the girth-8 placements of one column, several masks) on EXACT small-structure counts.
//   structures: 8-cycles (= connected 4-VN sets), K2,3 (= (5,8) for dv=4), and "harmful" K2,3 (stuck in the given decoder(s), see harm.h)
//   girth 8 is a hard constraint. Optional pipeline constraint: two rows may share a column only if their slots are >= D apart (mod T).
// Run without arguments for the options.
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <map>
#include <random>
#include <sstream>
#include <string>
#include <vector>
#include <immintrin.h>
#include "harm.h"
using namespace std; typedef uint8_t u8; typedef uint64_t u64; typedef uint32_t u32;
static double now(){static auto t0=chrono::steady_clock::now();return chrono::duration<double>(chrono::steady_clock::now()-t0).count();}
struct Args{map<string,string>m;Args(int c,char**v){for(int i=1;i+1<c;i+=2)m[v[i]+2]=v[i+1];}string s(string k,string d){auto i=m.find(k);if(i==m.end())return d;string r=i->second;m.erase(i);return r;}double f(string k,double d){string r=s(k,"");return r.empty()?d:stod(r);}int i(string k,int d){return (int)f(k,d);}};
static vector<string> split(const string&s,char c){vector<string>o;stringstream ss(s);string t;while(getline(ss,t,c))if(!t.empty())o.push_back(t);return o;}
mt19937_64 g;int rnd(int n){return g()%n;}double ur(){return (g()>>11)*0x1p-53;}
struct Ed{int r,s;};
int mb,nb,Z,CAP,D=1,T=0,wmax;vector<int> slot;
vector<vector<Ed>> col;                 // col[j]
vector<vector<pair<int,int>>> row;      // row[r]: (column, shift)
vector<vector<pair<int,int>>> pd;vector<int> used,path_; // 4-/6-cycle legality tables
vector<u8> cnt;struct Mid{uint16_t v;u8 ru,rw;};vector<Mid> mid; // pair table: common neighbours of bits (a,x) and (b,x+d)
bool ptOn=false;vector<Dec> decs;double w8=0,w58=1,wh=0,wx=1; // wx: weight of K2,3 with a column of weight != 4 (relative to w58)
static vector<char> dv4;inline double kw(int a,int b,int c,int d,int e){return dv4[a]&&dv4[b]&&dv4[c]&&dv4[d]&&dv4[e]?1:wx;}
inline int md(int x){x%=Z;return x<0?x+Z:x;}
int&U(int a,int b,int d){return used[(size_t)(a*mb+b)*Z+d];}int*P(int a,int b){return &path_[(size_t)(a*mb+b)*Z];}
void pairUpd(int a,int c,int d,int j,int sg){ // s_a-s_c=d in column j
  auto rm=[&](int x,int y,int dd){auto&v=pd[x*mb+y];for(size_t i=0;i<v.size();i++)if(v[i].second==j&&v[i].first==dd){v[i]=v.back();v.pop_back();return;}abort();};
  int e=md(-d);if(sg<0){rm(a,c,d);rm(c,a,e);}
  U(a,c,d)+=sg;U(c,a,e)+=sg;
  for(int o=0;o<2;o++){int x=o?c:a,y=o?a:c,q=o?e:d;for(int b=0;b<mb;b++)if(b!=a&&b!=c){int*p=P(x,b);for(auto&t:pd[y*mb+b])p[md(q+t.first)]+=sg;int*p2=P(b,y);for(auto&t:pd[b*mb+x])p2[md(q+t.first)]+=sg;}}
  if(sg>0){pd[a*mb+c].push_back({d,j});pd[c*mb+a].push_back({e,j});}}
inline size_t ix(int a,int b,int d){return ((size_t)a*nb+b)*Z+d;}
struct Pu{u32 k;Mid m;};vector<Pu> buf; // batched so that the random accesses can be prefetched
inline void put1(int a,int b,int d,int v,int ru,int rw,int){buf.push_back({(u32)ix(a,b,d),{(uint16_t)v,(u8)ru,(u8)rw}});}
long over=0; // more than CAP common neighbours: only possible while 6-cycles exist; build() repairs it
void flush(int sg){size_t N=buf.size();for(size_t q=0;q<N;q++){if(q+24<N){size_t k=buf[q+24].k;__builtin_prefetch(&cnt[k],1);__builtin_prefetch(&mid[k*CAP],1);__builtin_prefetch(&mid[k*CAP+CAP-1],1);}
    size_t k=buf[q].k;Mid x=buf[q].m,*m=&mid[k*CAP];int n=cnt[k];bool hit=false;for(int i=0;i<n;i++)if(m[i].ru==x.ru&&m[i].rw==x.rw&&m[i].v==x.v){if(sg<0){m[i]=m[n-1];cnt[k]--;}hit=true;break;}
    if(!hit&&sg>0){if(n>=CAP){over++;continue;}m[n]=x;cnt[k]++;}}buf.clear();}
void put(int a,int xa,int b,int xb,int v,int ra,int rb,int sg){put1(a,b,md(xb-xa),v,ra,rb,sg);put1(b,a,md(xa-xb),v,rb,ra,sg);}
// every 2-path containing edge (j,r,s); called while the edge is present in col/row
void ptUpd(int j,int r,int s,int sg){
  // j as end point u=(j,0): check z=-s
  for(auto&v:row[r]){int xv=md(v.second-s);if(v.first==j&&xv==0)continue;for(auto&e:col[v.first])if(e.r!=r)for(auto&w:row[e.r]){int xw=md(xv-e.s+w.second);if(w.first==v.first&&xw==xv)continue;put(j,0,w.first,xw,v.first,r,e.r,sg);}}
  // j as middle v=(j,0)
  for(auto&e:col[j])if(e.r!=r)for(auto&u:row[r]){int xu=md(u.second-s);if(u.first==j&&xu==0)continue;for(auto&w:row[e.r]){int xw=md(w.second-e.s);if(w.first==j&&xw==0)continue;put(u.first,xu,w.first,xw,j,r,e.r,sg);}}
  flush(sg);}
void addE(int j,int r,int s){for(auto&e:col[j])pairUpd(r,e.r,md(s-e.s),j,1);col[j].push_back({r,s});row[r].push_back({j,s});if(ptOn)ptUpd(j,r,s,1);}
void delE(int j,int k){Ed e=col[j][k];if(ptOn)ptUpd(j,e.r,e.s,-1);col[j][k]=col[j].back();col[j].pop_back();auto&w=row[e.r];for(size_t i=0;i<w.size();i++)if(w[i].first==j){w[i]=w.back();w.pop_back();break;}
  for(auto&o:col[j])pairUpd(e.r,o.r,md(e.s-o.s),j,-1);}
double harmful(const Ed*cu,int nu,int extraU,int jw,const Mid*l,int exl){ // hub u: rows cu[0..nu) plus extraU; hub w; three leaves; leaf exl has the rows ru,rw plus its column's other rows
  static Ev e[40];int n=0;auto isu=[&](int r){return l[0].ru==r||l[1].ru==r||l[2].ru==r;};auto isw=[&](int r){return l[0].rw==r||l[1].rw==r||l[2].rw==r;};
  for(int i=0;i<nu;i++)if(!isu(cu[i].r))e[n++]={cu[i].r,0,-1};if(extraU>=0&&!isu(extraU))e[n++]={extraU,0,-1};
  for(auto&x:col[jw])if(!isw(x.r))e[n++]={x.r,1,-1};
  for(int i=0;i<3;i++){e[n++]={l[i].ru,0,(signed char)(2+i)};e[n++]={l[i].rw,1,(signed char)(2+i)};for(auto&x:col[l[i].v])if(x.r!=l[i].ru&&x.r!=l[i].rw)e[n++]={x.r,(signed char)(2+i),-1};}
  double h=0;Ev f[40];for(auto&d:decs){memcpy(f,e,n*sizeof(Ev));if(stuck(d,f,n,5))h+=d.w;}(void)exl;return h;}
static bool repf=false;
struct Tot{double c8=0,k23=0,h=0,k58=0;long c6=0;vector<long> hist;};
Tot totals(){Tot t;t.hist.assign(7,0);for(int a=0;a<nb;a++)for(int b=0;b<nb;b++)for(int d=0;d<Z;d++){size_t k=ix(a,b,d);int n=cnt[k];if(n<2)continue;t.hist[n]++;t.c8+=n*(n-1)/2;if(n<3)continue;t.k23+=n*(n-1)*(n-2)/6;Mid*m=&mid[k*CAP];
    for(int x=0;x<n;x++)for(int y=x+1;y<n;y++)for(int z=y+1;z<n;z++){t.k58+=kw(a,b,m[x].v,m[y].v,m[z].v)==1&&(wx!=1||true)&&dv4[a]&&dv4[b]&&dv4[m[x].v]&&dv4[m[y].v]&&dv4[m[z].v];if(wh==0&&!repf)continue;Mid l[3]={m[x],m[y],m[z]};t.h+=harmful(col[a].data(),col[a].size(),-1,b,l,0);}}
  t.c8/=4;t.k23/=2;t.h/=2;t.k58/=2;return t;}
bool rowOK(int j,int r){for(auto&e:col[j]){if(e.r==r)return false;if(T){int d=abs(slot[e.r]-slot[r]);d=min(d,T-d);if(d<D)return false;}}return true;}
// ---- whole-column move: enumerate every girth-8 placement of a column for a mask, with its exact cost ----
typedef vector<int> VI;
struct Pl{VI s;int c;};
// all shifts (s[0]=0) of a column with mask r that create at most B new 6-cycle orbits (4-cycles: never)
void place(const VI&r,vector<Pl>&all,int B,size_t cap){int n=r.size();static u8 C[8][8][4096+64];
  for(int i=0;i<n;i++)for(int k=i+1;k<n;k++){int*u=&U(r[k],r[i],0),*p=P(r[k],r[i]);u8*o=C[i][k];for(int d=0;d<Z;d++)o[d]=o[d+Z]=u[d]?64:min(p[d],64);} // index s_k-s_i
  VI s(n,0);static u8 acc[8][8][2048]; // acc[i][k][z]: conflicts of s_k=z with the first i entries
  for(int k=1;k<n;k++)memcpy(acc[1][k],C[0][k],Z);
  auto go=[&](auto&self,int i,int c)->void{const u8*a=acc[i][i];int st=rnd(Z);for(int q=0;q<Z;q++){int z=st+q;if(z>=Z)z-=Z;if(c+a[z]>B)continue;if(all.size()>=cap)return;s[i]=z;int c1=c+a[z];if(i==n-1){all.push_back({s,c1});continue;}
      for(int k=i+1;k<n;k++){const u8*x=acc[i][k],*y=C[i][k]+(Z-z)%Z;u8*o=acc[i+1][k];for(int t=0;t<Z;t++)o[t]=min(x[t]+y[t],200);}
      self(self,i+1,c1);}};
  go(go,1,0);}
// ---- exact insertion cost of a column. Tables are built once per move (prep) and shared by all masks ----
int W;struct Hit{uint16_t u,w,t;int nx;};vector<vector<Hit>> hits;vector<vector<int>> head; // per row pair a<b: 8-cycles (u,w,>=2 middles) that a leaf with s_a-s_b=d would extend
vector<vector<u64>> rb;vector<vector<Mid>> rid; // per row: doubled bitsets of the bits reachable by a 2-path through that row, and which path
vector<char> haveR,haveP;
// look-ahead while columns are still missing (rem>0): wf*(expected loss of log(placements) of the missing columns) + w8f*rem*(new 8-cycles)
double wf=0,w8f=0;int rem=0;long nfree=1;vector<vector<int>> nb_;
void prep(){W=Z/64;hits.assign(mb*mb,{});head.assign(mb*mb,{});rb.resize(mb);rid.resize(mb);haveR.assign(mb,0);haveP.assign(mb*mb,0);nb_.assign(mb*mb,{});if(rem&&wf>0){nfree=1;for(int a=0;a<mb;a++)for(int b=0;b<mb;b++)if(a!=b){const int*u=&U(a,b,0),*p=P(a,b);for(int d=0;d<Z;d++)nfree+=!(u[d]|p[d]);}}}
int newBlocked(int a,int c,int d){auto&t=nb_[a*mb+c];if(t.empty())t.assign(Z,-1);int&x=t[d];if(x>=0)return x;x=0; // free (row pair, difference) cells that column pair s_a-s_c=d would block
  for(int o=0;o<2;o++){int p=o?c:a,q=o?a:c,e=o?md(-d):d;for(int b=0;b<mb;b++)if(b!=a&&b!=c){const int*u=&U(p,b,0),*w=P(p,b);for(auto&y:pd[q*mb+b]){int z=e+y.first;if(z>=Z)z-=Z;x+=!(u[z]|w[z]);}}}return x*=2;}
void prepRow(int r){if(haveR[r])return;haveR[r]=1;const int S=2*W+1;rb[r].assign((size_t)nb*S,0);rid[r].resize((size_t)nb*Z);u64*B=rb[r].data();Mid*I=rid[r].data();
  for(auto&v:row[r])for(auto&e:col[v.first])if(e.r!=r){int b0=v.second-e.s;for(auto&w:row[e.r]){if(w.first==v.first&&w.second==e.s)continue;int x=b0+w.second;if(x<0)x+=Z;else if(x>=Z)x-=Z;u64*q=B+(size_t)w.first*S;q[x>>6]|=1ull<<(x&63);I[(size_t)w.first*Z+x]={(uint16_t)v.first,(u8)r,(u8)e.r};}}
  for(int c=0;c<nb;c++){u64*q=B+(size_t)c*S;for(int i=0;i<W;i++)q[W+i]=q[i];q[2*W]=q[0];}}
void prepPair(int a,int b){int k=a*mb+b;if(haveP[k])return;haveP[k]=1;auto&H=hits[k];auto&h=head[k];h.assign(Z,-1);const int*u_=&U(a,b,0),*p_=P(a,b);static vector<char> ok;ok.assign(Z,0);for(int d=0;d<Z;d++)ok[d]=!u_[d]&&p_[d]<3;
  for(auto&u:row[a])for(auto&w:row[b]){const u8*C=&cnt[ix(u.first,w.first,0)];int sh=u.second-w.second;if(sh<0)sh+=Z;for(int i=0;i<W;i++){u64 m=_mm512_cmpgt_epu8_mask(_mm512_loadu_si512(C+i*64),_mm512_set1_epi8(1));for(;m;m&=m-1){int t=i*64+__builtin_ctzll(m),d=t+sh;if(d>=Z)d-=Z;if(!ok[d])continue;H.push_back({(uint16_t)u.first,(uint16_t)w.first,(uint16_t)t,h[d]});h[d]=H.size()-1;}}}}
long nsim=0;
void colCosts(int j,const VI&r,const vector<Pl>&pl,vector<double>&o,double Tm,double K,double&best){ // o = cost/Tm + K*conflicts; hopeless placements get 1e300
  int n=r.size();o.assign(pl.size(),1e300);vector<Ed> cj(n);for(int i=0;i<n;i++){cj[i]={r[i],0};prepRow(r[i]);for(int k=i+1;k<n;k++)prepPair(r[i],r[k]);}col[j]=cj;
  static vector<double> leaf[64];for(int i=0;i<n*n;i++)leaf[i].clear();
  auto lf=[&](int a,int b,int d)->double{auto&t=leaf[a*n+b];if(t.empty())t.assign(Z,-1);double&x=t[d];if(x>=0)return x;x=0;int k=r[a]*mb+r[b];
    for(int h=head[k][d];h>=0;h=hits[k][h].nx){auto&q=hits[k][h];size_t y=ix(q.u,q.w,q.t);int c=cnt[y];if(wx==1)x+=w58*(c*(c-1)/2);else{Mid*M=&mid[y*CAP];for(int p=0;p<c;p++)for(int z=p+1;z<c;z++)x+=w58*kw(q.u,q.w,j,M[p].v,M[z].v);}if(wh>0){Mid*M=&mid[y*CAP];for(int p=0;p<c;p++)for(int z=p+1;z<c;z++){Mid l[3]={M[p],M[z],{(uint16_t)j,(u8)r[a],(u8)r[b]}};nsim++;x+=wh*harmful(col[q.u].data(),col[q.u].size(),-1,q.w,l,0);}}}
    return x;};
  const int S=2*W+1,NW=nb*W;static vector<u64> R[8];for(int i=0;i<n;i++)R[i].resize(NW+8);static vector<u64> H3;H3.resize(NW+8);
  for(size_t q=0;q<pl.size();q++){const VI&s=pl[q].s;const double base=K*pl[q].c,lim=(best+25-base)*Tm;double c=0;bool cut=false;if(rem&&wf>0){int nbk=0;for(int a=0;a<n;a++)for(int b=a+1;b<n;b++){int d=s[a]-s[b];if(d<0)d+=Z;nbk+=newBlocked(r[a],r[b],d);}c+=wf*n*(n-1)/2*rem*nbk/nfree;}
    for(int a=0;a<n&&!cut;a++)for(int b=a+1;b<n&&!cut;b++){int d=s[a]-s[b];if(d<0)d+=Z;c+=lf(a,b,d);cut=c>lim;}if(cut)continue;
    for(int i=0;i<n;i++){const u64*B=rb[r[i]].data();u64*o_=R[i].data();int qq=s[i]>>6,bb=s[i]&63;if(bb)for(int x=0;x<nb;x++)for(int k=0;k<W;k++)o_[x*W+k]=B[x*S+qq+k]>>bb|B[x*S+qq+k+1]<<(64-bb);else for(int x=0;x<nb;x++)for(int k=0;k<W;k++)o_[x*W+k]=B[x*S+qq+k];}
    const double w8e=w8+w8f*rem;if(w8e>0){long c8=0;for(int a=0;a<n;a++)for(int b=a+1;b<n;b++){const u64*x=R[a].data(),*y=R[b].data();for(int k=0;k<NW;k++)c8+=__builtin_popcountll(x[k]&y[k]);}c+=w8e*c8;}
    {u64*h=H3.data();const u64*x=R[0].data(),*y=n>1?R[1].data():x;for(int k=0;k<NW;k++)h[k]=0;static vector<u64> o1,o2;o1.assign(NW,0);o2.assign(NW,0);(void)x;(void)y;for(int i=0;i<n;i++){const u64*z=R[i].data();u64*a=o1.data(),*b=o2.data();for(int k=0;k<NW;k++){h[k]|=b[k]&z[k];b[k]|=a[k]&z[k];a[k]|=z[k];}}
      for(int k=0;k<NW&&!cut;k++)for(u64 m=h[k];m;m&=m-1){int wc=k/W,x0=(k%W)*64+__builtin_ctzll(m);Mid M[8];int c3=0;for(int i=0;i<n;i++)if(R[i][k]>>(x0&63)&1){int y0=x0+s[i];if(y0>=Z)y0-=Z;M[c3++]=rid[r[i]][(size_t)wc*Z+y0];}
        for(int p=0;p<c3;p++)for(int z=p+1;z<c3;z++)for(int t=z+1;t<c3;t++){c+=w58*kw(j,wc,M[p].v,M[z].v,M[t].v);if(wh>0){Mid l[3]={M[p],M[z],M[t]};nsim++;c+=wh*harmful(cj.data(),n,-1,wc,l,0);}}if(c>lim){cut=true;break;}}}
    if(cut)continue;o[q]=c/Tm+base;best=min(best,o[q]);}
  col[j].clear();}
VI want; // target column weights (block moves rebuild a column with this weight)
void setdv(){dv4.assign(nb,0);for(int j=0;j<nb;j++)dv4[j]=(want.empty()?(int)col[j].size():want[j])==4;}
void build(){setdv();ptOn=true;CAP=0;for(auto&c:col)CAP=max(CAP,(int)c.size());for(int w:want)CAP=max(CAP,w);CAP+=2;size_t n=(size_t)nb*nb*Z;cnt.assign(n,0);mid.assign(n*CAP,Mid{0,0,0});for(int j=0;j<nb;j++)for(auto e:vector<Ed>(col[j]))ptUpd(j,e.r,e.s,1);}
void init(){col.assign(nb,{});row.assign(mb,{});pd.assign(mb*mb,{});used.assign((size_t)mb*mb*Z,0);path_=used;}
long six(){long t=0,f=0;for(int j=0;j<nb;j++)for(auto&a:col[j])for(auto&b:col[j])if(a.r<b.r){int d=md(a.s-b.s);int u=U(a.r,b.r,d);f+=u-1; // same-column "paths" a->m->b of any column with this difference
      long same=0;for(auto&x:pd[a.r*mb+b.r])if(x.first==d)same+=(long)col[x.second].size()-2;t+=P(a.r,b.r)[d]-same;}return f*1000000/2+t/3;}
void save(const string&f){FILE*p=fopen(f.c_str(),"w");if(!p){perror(f.c_str());exit(1);}fprintf(p,"%d %d %d\n",mb,nb,Z);vector<vector<int>>B(mb,vector<int>(nb,-1));for(int j=0;j<nb;j++){int r0=99999,s0=0;for(auto&e:col[j])if(e.r<r0)r0=e.r,s0=e.s;for(auto&e:col[j])B[e.r][j]=md(e.s-s0);}for(auto&r:B)for(int j=0;j<nb;j++)fprintf(p,"%d%c",r[j],j+1<nb?' ':'\n');fclose(p);}
int nm=40,wmin=0;size_t cap_=400;double nl=0,pure=0;
int confl(const vector<Ed>&o){int c=0;for(size_t x=0;x<o.size();x++)for(size_t y=0;y<x;y++)c+=P(o[x].r,o[y].r)[md(o[x].s-o[y].s)];return c;}
// Heat-bath insertion of a removed column (weight n) over many masks and all their placements. old: also offer the previous placement (single-column
// moves). Returns 0 if nothing fits, 1 if the old placement was chosen, else 2. e = cost of the choice (without the conflict term).
const vector<VI>*pool=nullptr;VI lastMask; // pool: only these masks may be used (block moves that keep the mask multiset)
int insert(int j,int n,const vector<Ed>*old,int B,size_t total,double K,double Tm,int wcap,double&e){prep();vector<VI> masks;VI m0;int c0=0;
  if(old){for(auto&x:*old)m0.push_back(x.r);masks.push_back(m0);c0=confl(*old);}
  VI av;for(int r=0;r<mb;r++)if((int)row[r].size()<wcap)av.push_back(r);
  vector<vector<Pl>> pl;vector<vector<double>> co;double b=1e300;size_t tot=0;vector<VI> pm;if(pool){for(auto&m:*pool)if((int)m.size()==n)pm.push_back(m);sort(pm.begin(),pm.end());pm.erase(unique(pm.begin(),pm.end()),pm.end());shuffle(pm.begin(),pm.end(),g);}
  for(int t=0;t<=nm&&tot<total;t++){ // t=0: the old mask
    if(pool){if(t>=(int)pm.size())break;masks.push_back(pm[t]);}
    else if(t||!old){VI m;if(old&&ur()<.5&&n>1){m=m0;m.erase(m.begin()+rnd(n));}
      shuffle(av.begin(),av.end(),g);for(int r:av){if((int)m.size()==n)break;bool ok=true;for(int x:m){if(x==r)ok=false;else if(T){int d=abs(slot[x]-slot[r]);d=min(d,T-d);ok&=d>=D;}}if(ok)m.push_back(r);}
      if((int)m.size()<n)continue;sort(m.begin(),m.end());if(find(masks.begin(),masks.end(),m)!=masks.end())continue;
      if(old&&wmin){bool lo=true;for(int r=0;r<mb;r++)if(find(m.begin(),m.end(),r)==m.end()&&(int)row[r].size()<wmin)lo=false;if(!lo)continue;}masks.push_back(m);}
    pl.push_back({});co.push_back({});auto&p=pl.back();if(!t&&old){VI s;for(auto&x:*old)s.push_back(md(x.s-(*old)[0].s));p.push_back({s,c0});}
    place(masks.back(),p,B,cap_);if(p.empty())continue;nl+=p.size();tot+=p.size();colCosts(j,masks.back(),p,co.back(),Tm,K,b);}
  if(b>1e299)return 0;double S=0;for(auto&v:co)for(double q:v)S+=exp(b-q);double u=ur()*S;int bx=-1,by=-1;for(size_t x=0;x<co.size()&&u>0;x++)for(size_t y=0;y<co[x].size()&&u>0;y++)if(co[x][y]<1e299){bx=x;by=y;u-=exp(b-co[x][y]);}
  lastMask=masks[bx];e=(co[bx][by]-K*pl[bx][by].c)*Tm;if(rem&&(wf>0||w8f>0)){int r0=rem;rem=0;double b2=1e300;vector<double> c;colCosts(j,masks[bx],{pl[bx][by]},c,1,0,b2);rem=r0;pure=c[0];}else pure=e;for(int i=0;i<n;i++)addE(j,masks[bx][i],pl[bx][by].s[i]);return old&&!bx&&!by?1:2;}
size_t btotal=1500;long nblk=0,nblkok=0;
double pen6=0;
bool force=false;int retry=60;bool keepm=false;long lastFail=0;
bool block(const VI&J,double Tm){int k=J.size();vector<vector<Ed>> old(k);auto en=[&]{Tot x=totals();return w8*x.c8+w58*(x.k58+wx*(x.k23-x.k58))+wh*x.h+(pen6>0?pen6*six():0);};const double Eo=en();
  for(int q=0;q<k;q++){int j=J[q];auto&o=old[q];o=col[j];sort(o.begin(),o.end(),[](const Ed&x,const Ed&y){return x.r<y.r;});while(!col[j].empty())delE(j,0);}
  long ed=0;for(auto&r:row)ed+=r.size();vector<VI> pl0;if(keepm){for(auto&o:old){VI m;for(auto&x:o)m.push_back(x.r);pl0.push_back(m);}pool=&pl0;}
  vector<int> todo,in;for(int q=k-1;q>=0;q--)todo.push_back(q);auto wt=[&](int q){return want.empty()?(int)old[q].size():want[J[q]];};stable_sort(todo.begin(),todo.end(),[&](int a,int b){return wt(a)<wt(b);});int tries=0;bool fail=false;
  while(!todo.empty()){int i=todo.back(),n=wt(i);int wc=keepm?1<<20:min(wmax,(int)((ed+n)/mb)+2);double e;rem=todo.size()-1;
    if(insert(J[i],n,nullptr,0,btotal,20,Tm,wc,e)){todo.pop_back();ed+=n;in.push_back(i);if(keepm)pl0.erase(find(pl0.begin(),pl0.end(),lastMask));continue;}
    if(++tries>retry||in.size()<4){fail=true;break;} // stuck: take a few placed columns out again and go on
    for(int x=0;x<3&&!in.empty();x++){int y=rnd(in.size()),q=in[y];in[y]=in.back();in.pop_back();ed-=col[J[q]].size();if(keepm){VI m;for(auto&x:col[J[q]])m.push_back(x.r);sort(m.begin(),m.end());pl0.push_back(m);}while(!col[J[q]].empty())delE(J[q],0);todo.push_back(q);swap(todo.back(),todo[rnd(todo.size())]);}
  }
  rem=0;pool=nullptr;double En=fail?0:en();lastFail+=tries;
  if(fail||(!force&&En>Eo&&ur()>exp((Eo-En)/Tm))){for(int j:J)while(!col[j].empty())delE(j,0);for(int q=0;q<k;q++)for(auto&x:old[q])addE(J[q],x.r,x.s);return false;}
  return true;}
int main(int ac,char**av){ if(ac<3){puts(
"codesearch --out F [--in F]                       start from a code file, or from scratch:\n"
"  --payload 4096 (bytes) --extra 512 (bits) --rate 0.89 --Z 256 --mix 4:1  (weight:share, e.g. 4:140,5:6) | --mb --nb override\n"
"  --D 4 --T 20 --slots a,b,..   pipeline constraint (T=0: none) --wmax max row weight (default ceil of mean)\n"
"  --w8 0 --w58 1 --wh 0 --wx 1 (relative weight of K2,3 with a column of weight != 4) --heavy N:w (raise N columns to weight w, at most --hsec 60; --hk 16 --hretry 30)\n"
"          weights of 8-cycles, all K2,3, harmful K2,3\n"
"  --dec amp:num:qp:qm:iters:weight[,...]   decoders that define 'harmful' (default 7:12:6:4:20:1)\n"
"  --sec 60 --t0 20 --t1 1 --masks 3 (new masks tried per move) --cap 400 (placements per mask) --wmin 0 --total 2000 (placements per move) --wf 0 --w8f 0 (look-ahead) --keepmasks 0 (1: block moves only permute the masks) --retry 60 (dead ends repaired per block) --pblock 0 (share of block moves) --blk0 5 --blk1 20 --btotal 1500 --budget 1 (new 6-cycles per move) --k0 2.5 --k1 7 --pen 5 (cost of a 6-cycle at the start of the repair phase, x8 at its end) --fin 0.9 (start of the repair phase) --seed 1 --log 30\n"
"  --report 1                    only count the structures of --in");return 2;}
  Args a(ac,av);string in=a.s("in",""),out=a.s("out","");g.seed(a.i("seed",1));int seedv=0;(void)seedv;w8=a.f("w8",0);w58=a.f("w58",1);wh=a.f("wh",0);int a_nm=a.i("masks",3);size_t a_cap=a.f("cap",400);wmin=a.i("wmin",0);int budget=a.i("budget",1);string heavy=a.s("heavy","");double hsec=a.f("hsec",60);int hk=a.i("hk",16),hretry=a.i("hretry",30);wx=a.f("wx",1);size_t total=a.f("total",2000);btotal=a.f("btotal",1500);retry=a.i("retry",60);keepm=a.i("keepmasks",0);wf=a.f("wf",0);w8f=a.f("w8f",0);double pblock=a.f("pblock",0);int blk0=a.i("blk0",5),blk1=a.i("blk1",20);double pen=a.f("pen",5);double afin=a.f("fin",.9);double k0=a.f("k0",2.5),k1=a.f("k1",7);double sec=a.f("sec",60),t0=a.f("t0",20),t1=a.f("t1",1),lg=a.f("log",30);bool rep=a.i("report",0);bool allow6=a.i("allow6",0);double an6=a.f("anneal6",0),t6=a.f("t6",.4),ini=a.f("inisec",60); /* E9a: save the init state although 6-cycles remain */
  for(auto&s:split(a.s("dec","7:12:6:4:20:1"),',')){auto v=split(s,':');Dec d;d.amp=stoi(v[0]);if(v.size()>1)d.num=stoi(v[1]);if(v.size()>2)d.qp=stoi(v[2]);if(v.size()>3)d.qm=stoi(v[3]);if(v.size()>4)d.iters=stoi(v[4]);if(v.size()>5)d.w=stod(v[5]);decs.push_back(d);}
  D=a.i("D",1);T=a.i("T",0);for(auto&s:split(a.s("slots",""),','))slot.push_back(stoi(s));
  int payload=a.i("payload",4096),extra=a.i("extra",512);double rate=a.f("rate",.89);Z=a.i("Z",256);int kb=(payload*8+extra+Z-1)/Z;mb=a.i("mb",max(1,(int)lround(kb*(1-rate)/rate)));nb=a.i("nb",kb+mb);string mix=a.s("mix","4:1");wmax=a.i("wmax",0);
  if(!a.m.empty()){fprintf(stderr,"unknown option --%s\n",a.m.begin()->first.c_str());return 2;}
  if(!in.empty()){FILE*p=fopen(in.c_str(),"r");if(!p||fscanf(p,"%d %d %d",&mb,&nb,&Z)!=3){perror(in.c_str());return 1;}init();for(int r=0;r<mb;r++)for(int j=0;j<nb;j++){int s;if(fscanf(p,"%d",&s)!=1)return 1;if(s>=0)addE(j,r,s);}fclose(p);}
  if(T&&(int)slot.size()!=mb){fprintf(stderr,"--slots needs %d entries\n",mb);return 2;}
  double edges=0;
  if(in.empty()){init();vector<int> wt;{auto v=split(mix,',');double tot=0;vector<pair<int,double>>q;for(auto&s:v){auto x=split(s,':');q.push_back({stoi(x[0]),x.size()>1?stod(x[1]):1});tot+=q.back().second;}double acc=0;for(auto&x:q){acc+=x.second;while((int)wt.size()<(int)lround(acc/tot*nb))wt.push_back(x.first);}}
    for(int w:wt)edges+=w;if(!wmax)wmax=(int)ceil(edges/mb-1e-9);
    // masks: greedy random with row balance, then girth-8 by min-conflicts on edges
    vector<int> rw(mb,0);vector<vector<int>> M(nb);for(int j=nb-1;j>=0;j--){for(int t=0;;t++){vector<int> m;vector<int> o(mb);for(int i=0;i<mb;i++)o[i]=i;shuffle(o.begin(),o.end(),g);if(t<2000)stable_sort(o.begin(),o.end(),[&](int x,int y){return rw[x]+(int)(g()%2)*0<rw[y];});
          for(int r:o){if((int)m.size()==wt[j])break;bool ok=true;for(int x:m)if(T){int d=abs(slot[x]-slot[r]);d=min(d,T-d);ok&=d>=D;}if(ok)m.push_back(r);}if((int)m.size()==wt[j]){M[j]=m;for(int r:m)rw[r]++;break;}if(t>100000){fprintf(stderr,"no mask\n");return 1;}}}
    for(int j=0;j<nb;j++)for(int r:M[j])addE(j,r,rnd(Z));
    double tb=now();long it=0;while(now()-tb<max(ini,sec*.5)){it++;if(it%2000==1&&six()==0)break;int j=rnd(nb),k=rnd(col[j].size());Ed e=col[j][k];
      auto conf=[&](int r,int s){long c=0;for(auto&x:col[j])if(x.r!=r){int d=md(s-x.s);c+=1000l*U(r,x.r,d)+P(r,x.r)[d];}return c;};
      delE(j,k);vector<Ed> cand;long bc=conf(e.r,e.s);if(bc==0&&rnd(10)){addE(j,e.r,e.s);continue;}cand.push_back(e);if(ur()<.5){int r=rnd(mb);if(r!=e.r&&rowOK(j,r)&&(int)row[r].size()<wmax){for(int s=0;s<Z;s++){long c=conf(r,s);if(c<bc)bc=c,cand.clear();if(c==bc)cand.push_back({r,s});}}}
      for(int s=0;s<Z;s++){long c=conf(e.r,s);if(c<bc)bc=c,cand.clear();if(c==bc)cand.push_back({e.r,s});}Ed x=cand[rnd(cand.size())];addE(j,x.r,x.s);}
    if(an6>0&&six()){ // E9a: heat-bath annealing on the number of 6-cycles, one edge at a time (all shifts of the old row and of one other row)
      double ta=now();long k=0;vector<vector<Ed>> bc=col;long bs=six();for(;now()-ta<an6;k++){double T6=t6*pow(.12/t6,(now()-ta)/an6);if(k%500==0){long s6=six();if(s6<bs){bs=s6;bc=col;}if(!s6)break;if(k%200000==0)fprintf(stderr,"anneal6 T %.3f c6 %ld steps %ld\n",T6,s6,k);}
        int j=rnd(nb),q=rnd(col[j].size());Ed e=col[j][q];delE(j,q);int rs[2]={e.r,-1};int r=rnd(mb);if(r!=e.r&&rowOK(j,r)&&(int)row[r].size()<wmax)rs[1]=r;static vector<double> w;static vector<Ed> cd;w.clear();cd.clear();double tot=0;
        for(int o=0;o<2;o++)if(rs[o]>=0)for(int s=0;s<Z;s++){long c=0;for(auto&x:col[j]){int d=md(s-x.s);c+=1000l*U(rs[o],x.r,d)+P(rs[o],x.r)[d];}if(c>=1000)continue;double p=exp(-c/T6);if(p<1e-12)continue;tot+=p;w.push_back(tot);cd.push_back({rs[o],s});}
        if(cd.empty()){addE(j,e.r,e.s);continue;}double u=ur()*tot;size_t z=lower_bound(w.begin(),w.end(),u)-w.begin();z=min(z,cd.size()-1);addE(j,cd[z].r,cd[z].s);}
      if(six()>bs){for(int j=0;j<nb;j++)while(!col[j].empty())delE(j,0);for(int j=0;j<nb;j++)for(auto&x:bc[j])addE(j,x.r,x.s);}}
    fprintf(stderr,"init: 6-cycle orbits %ld after %.1fs\n",six(),now()-tb);if(six()&&allow6){save(out);printf("{\"out\":\"%s\",\"girth8\":0,\"c6\":%ld}\n",out.c_str(),six());return 0;}if(six()){printf("{\"out\":\"%s\",\"girth8\":0}\n",out.c_str());return 1;}}
  edges=0;int mw=0,mn=1e9;for(auto&r:row){edges+=r.size();mw=max(mw,(int)r.size());mn=min(mn,(int)r.size());}if(!wmax)wmax=max(mw,(int)ceil(edges/mb-1e-9));
  if(six()){fprintf(stderr,"girth < 8\n");return 1;}build();
  auto pr=[&](const char*tag,FILE*f,double Tm){Tot t=totals();int lo=1e9,hi=0;for(auto&r:row)lo=min(lo,(int)r.size()),hi=max(hi,(int)r.size());fprintf(f,"{\"tag\":\"%s\",\"code\":\"%s\",\"sec\":%.0f,\"temp\":%.3f,\"c6\":%ld,\"c8\":%.1f,\"k23\":%.1f,\"ts58\":%.1f,\"harmful\":%.1f,\"rowwt\":[%d,%d],\"n3\":%ld,\"n4\":%ld}\n",tag,rep?in.c_str():out.c_str(),now(),Tm,six(),t.c8,t.k23,t.k58,t.h,lo,hi,t.hist[3],t.hist[4]);fflush(f);return w8*t.c8+w58*(t.k58+wx*(t.k23-t.k58))+wh*t.h;};
  repf=rep;if(rep){pr("report",stdout,0);return 0;}
  if(!heavy.empty()){int N=stoi(split(heavy,':')[0]),w=stoi(split(heavy,':')[1]);want.assign(nb,0);for(int j=0;j<nb;j++)want[j]=col[j].size();build();force=true;int done=0,tryc=0,rt=retry;retry=hretry;for(int j=0;j<nb;j++)done+=want[j]==w;double th=now(),tp=th;
    while(done<N&&now()-th<hsec){int j=rnd(nb);if(want[j]==w)continue;int w0=want[j];VI J{j};int k=hk/2+rnd(hk);while((int)J.size()<k){int x=rnd(nb);if(find(J.begin(),J.end(),x)==J.end())J.push_back(x);}want[j]=w;setdv();tryc++;if(block(J,t0))done++;else{want[j]=w0;setdv();}
      if(now()-tp>20){tp=now();fprintf(stderr,"heavy columns %d after %.0fs, %d tries\n",done,now()-th,tryc);}}
    retry=rt;bool ok=done>=N;fprintf(stderr,"heavy columns %d after %.0fs, %d tries\n",done,now()-th,tryc);if(done)ok=true;force=false;if(!ok)return 1;}
  const double e0=pr("start",stderr,0);double tb=now(),tl=tb;long it=0;
  nm=a_nm;cap_=a_cap;if(Z>2048||Z%64){fprintf(stderr,"Z must be a multiple of 64, at most 2048\n");return 2;}
  // Phase 1: a few 6-cycles are allowed (weight exp(-kappa) each) so that columns can move; T falls and kappa rises.
  // Phase 2 (last part): no new 6-cycles; columns that still have some are repaired first.
  double Tm=t0,best=e0,kap=k0;vector<vector<Ed>> bcol=col;long moved=0;double fin=afin;VI hot;auto setAll=[&](const vector<vector<Ed>>&c){for(int j=0;j<nb;j++)while(!col[j].empty())delE(j,0);for(int j=0;j<nb;j++)for(auto&x:c[j])addE(j,x.r,x.s);};
  auto conf=[&](int j){int c=0;for(auto&x:col[j])for(auto&y:col[j])if(x.r<y.r)c+=P(x.r,y.r)[md(x.s-y.s)]-(int)col[j].size()+2;return c;}; // 6-cycles through column j (own a->m->b paths removed)
  auto P1=[&](int,int){return ur()<.05;}; // take some of the other conflicting columns along
  while(true){double f=(now()-tb)/sec;if(f>=1&&(six()==0||f>1.3))break;f=min(f,1.);f=max(f,0.);bool p2=f>fin;double q0=min(1.,f/fin);if(it%16==0){Tm=t0*pow(t1/t0,q0);kap=k0+(k1-k0)*q0;if(now()-tl>lg){tl=now();if(over){build();over=0;}double e=pr("run",stderr,Tm);if(six()==0&&e<best){best=e;bcol=col;}}}it++;
    if(!p2&&ur()<pblock){int k=min(nb,blk0+rnd(max(1,blk1-blk0+1)));VI J;while((int)J.size()<k){int j=rnd(nb);if(find(J.begin(),J.end(),j)==J.end())J.push_back(j);}nblk++;nblkok+=block(J,Tm);continue;}
    if(p2&&it%2==0){hot.clear();for(int x=0;x<nb;x++)if(conf(x)>0)hot.push_back(x);if(!hot.empty()){VI J{hot[rnd(hot.size())]};int j0=J[0];for(int x:hot)if(x!=j0&&P1(j0,x))J.push_back(x);int k=(int)J.size()+1+rnd(4);while((int)J.size()<k){int j=rnd(nb);if(find(J.begin(),J.end(),j)==J.end())J.push_back(j);}pen6=f<fin+(1-fin)*.93?pen*pow(8,(f-fin)/(1-fin)/.93):1e4;nblk++;nblkok+=block(J,Tm);pen6=0;if(six()==0){double e=pr("clean",stderr,Tm);if(e<best){best=e;bcol=col;}}continue;}}
    int j=rnd(nb);if(p2&&it%2){hot.clear();for(int x=0;x<nb;x++)if(conf(x)>0)hot.push_back(x);if(!hot.empty())j=hot[rnd(hot.size())];}
    vector<Ed> old=col[j];sort(old.begin(),old.end(),[](const Ed&x,const Ed&y){return x.r<y.r;});int n=old.size();while(!col[j].empty())delE(j,0);
    int c0=confl(old);int B=p2?max(0,min(c0-1,2)):budget;double e;moved+=insert(j,n,&old,B,total,p2?20:kap,Tm,wmax,e)==2;}
  build();{double e=pr("run",stderr,Tm);if(six()||e>best){if(bcol.empty()){fprintf(stderr,"no girth-8 state was reached\n");return 1;}setAll(bcol);}}
  if(six()){fprintf(stderr,"BUG: girth\n");return 3;}
  fprintf(stderr,"steps %ld (%.0f/s), mean placements %.1f (%.0f/s, %.2e sims/s), moved %.2f, blocks %ld/%ld, dead ends %ld\n",it,it/(now()-tb),nl/it,nl/(now()-tb),nsim/(now()-tb),(double)moved/it,nblkok,nblk,lastFail);save(out);pr("final",stdout,Tm);}
