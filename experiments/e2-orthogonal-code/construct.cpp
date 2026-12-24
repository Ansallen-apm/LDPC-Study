// Schedule-aware QC-LDPC constructor.
// Layer r is issued at cycle slot[r] of a period T. Two layers may share a column only if their cyclic
// distance is >= D, so the finished code runs WITHOUT stalls inside that T-cycle schedule.
//   stage 1: simulated annealing over allowed masks: row balance, spread, few expected 6-cycles, max GF(2) rank of parity part
//   stage 2: ruin-and-recreate with an EXACT test (bitsets) for whether a column has any 4-/6-cycle-free placement
//   stage 3: 8-cycle reduction while keeping girth 8
// usage: construct mb nb Z dv D T slots(csv) seed tlimit_s out [t8_s] [max_mask_repeat]
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <map>
#include <random>
#include <sstream>
#include <string>
#include <vector>
using namespace std; typedef uint64_t u64; typedef vector<int> VI;
int mb,nb,Z,dv,D,T,capm=99; VI slot; mt19937_64 g;
double now(){static auto t0=chrono::steady_clock::now();return chrono::duration<double>(chrono::steady_clock::now()-t0).count();}
int rnd(int n){return g()%n;} double ur(){return (g()>>11)*0x1p-53;}
int rk(vector<u64> v){int r=0;for(int b=0;b<mb;b++){int p=-1;for(size_t i=r;i<v.size();i++)if(v[i]>>b&1){p=i;break;}if(p<0)continue;swap(v[r],v[p]);for(size_t i=0;i<v.size();i++)if((int)i!=r&&(v[i]>>b&1))v[i]^=v[r];r++;}return r;}
u64 bits(const VI&m){u64 x=0;for(int r:m)x|=1ull<<r;return x;}
// ---- shift tables ----
vector<int> path,used; vector<vector<pair<int,int>>> pd; // pd[a*mb+b]: (s_a-s_b, column)
int*P(int a,int b){return &path[(size_t)(a*mb+b)*Z];} int*U(int a,int b){return &used[(size_t)(a*mb+b)*Z];}
vector<VI> R,S; vector<char> placed; long cost6=0;
void upd(int j,int sg){auto&r=R[j];auto&s=S[j];
  if(sg<0)for(int x=0;x<dv;x++)for(int y=0;y<dv;y++)if(x!=y){auto&v=pd[r[x]*mb+r[y]];for(size_t i=0;i<v.size();i++)if(v[i].second==j){v[i]=v.back();v.pop_back();break;}}
  for(int x=0;x<dv;x++)for(int y=0;y<dv;y++)if(x!=y){int a=r[x],c=r[y],d=(s[x]-s[y]+Z)%Z;U(a,c)[d]+=sg;
    for(int b=0;b<mb;b++)if(b!=a&&b!=c){int*p=P(a,b);for(auto&q:pd[c*mb+b])p[(d+q.first)%Z]+=sg;int*p2=P(b,c);for(auto&q:pd[b*mb+a])p2[(d+q.first)%Z]+=sg;}}
  if(sg>0)for(int x=0;x<dv;x++)for(int y=0;y<dv;y++)if(x!=y)pd[r[x]*mb+r[y]].push_back({(s[x]-s[y]+Z)%Z,j});
  placed[j]=sg>0;}
struct BS{u64 w[16];};
int W;
void rot(BS&o,const BS&a,int k){ // o[z]=a[(z-k)%Z]
  int q=k/64,b=k%64;for(int i=0;i<W;i++){u64 lo=a.w[((i-q)%W+W)%W],hi=a.w[((i-q-1)%W+W)%W];o.w[i]=b?(lo<<b|hi>>(64-b)):lo;}}
// ok_ij[z]: shift s_j=z legal when s_i=0
void allow(BS&o,int a,int b){memset(&o,0,sizeof o);int*u=U(a,b),*p=P(a,b);for(int z=0;z<Z;z++){int d=(Z-z)%Z;if(!u[d]&&!p[d])o.w[z/64]|=1ull<<(z%64);}}
bool place(const VI&r,VI&s,vector<VI>*all=nullptr,int maxall=0){ // exact search, randomised order; dv entries, s[0]=0
  static BS A[8][8];for(int i=0;i<dv;i++)for(int j=i+1;j<dv;j++)allow(A[i][j],r[i],r[j]);
  s.assign(dv,0);
  struct F{static bool go(int i,BS*cand,VI&s,vector<VI>*all,int maxall){ // cand[j]: allowed for j>=i
      int st=rnd(Z);for(int k=0;k<Z;k++){int z=(st+k)%Z;if(!(cand[i].w[z/64]>>(z%64)&1))continue;s[i]=z;if(i==dv-1){if(all){all->push_back(s);if((int)all->size()>=maxall)return true;if(k>40)return false;continue;}return true;}
        BS n[8];bool dead=false;for(int j=i+1;j<dv;j++){BS t;rot(t,A[i][j],z);u64 o=0;for(int w=0;w<W;w++){n[j].w[w]=cand[j].w[w]&t.w[w];o|=n[j].w[w];}if(!o){dead=true;break;}}
        if(!dead&&go(i+1,n,s,all,maxall))return true;}
      return false;}};
  BS c[8];for(int j=1;j<dv;j++)c[j]=A[0][j];bool ok=F::go(1,c,s,all,maxall);return all?all->size()>0:ok;}
void save(const string&f){vector<VI>B(mb,VI(nb,-1));for(int j=0;j<nb;j++)for(int i=0;i<dv;i++)B[R[j][i]][j]=S[j][i];FILE*p=fopen(f.c_str(),"w");fprintf(p,"%d %d %d\n",mb,nb,Z);for(auto&r:B){for(int j=0;j<nb;j++)fprintf(p,"%d%c",r[j],j+1<nb?' ':'\n');}fclose(p);}
int main(int c,char**v){ if(c<11)return 2;mb=atoi(v[1]);nb=atoi(v[2]);Z=atoi(v[3]);dv=atoi(v[4]);D=atoi(v[5]);T=atoi(v[6]);{stringstream ss(v[7]);string t;while(getline(ss,t,','))slot.push_back(stoi(t));}
  g.seed(atoi(v[8]));double tl=atof(v[9]);string out=v[10];double t8=c>11?atof(v[11]):0;if(c>12)capm=atoi(v[12]);W=Z/64;if((int)slot.size()!=mb||W<1)return 2;now();
  auto ok=[&](int a,int b){int d=abs(slot[a]-slot[b]);d=min(d,T-d);return d>=D;};
  vector<VI> M;VI cur;auto rec=[&](auto&self,int st)->void{if((int)cur.size()==dv){M.push_back(cur);return;}for(int r=st;r<mb;r++){bool k=true;for(int x:cur)k&=ok(x,r);if(k){cur.push_back(r);self(self,r+1);cur.pop_back();}}};rec(rec,0);
  int np=0;for(int a=0;a<mb;a++)for(int b=a+1;b<mb;b++)np+=ok(a,b);
  if(M.empty()){printf("{\"out\":\"%s\",\"masks\":0}\n",out.c_str());return 1;}
  // stage 1
  VI pick(nb);for(int&x:pick)x=rnd(M.size());VI n(mb*mb),w(mb),mult(M.size());auto app=[&](int m,int s){mult[m]+=s;for(int a:M[m]){w[a]+=s;for(int b:M[m])if(a!=b)n[a*mb+b]+=s;}};for(int x:pick)app(x,1);
  double mu=double(nb)*dv/mb;
  auto tri=[&](const VI&m){long t=0;for(int a:m)for(int b:m)if(a<b)for(int k=0;k<mb;k++)t+=n[a*mb+k]*n[k*mb+b];return t;}; // n's with column removed: expected new 6-cycles * Z
  auto loc=[&](int m){double e=tri(M[m])/(double)Z*1.0;for(int a:M[m])e+=3*(2*(w[a]-mu)+1);return e+4*mult[m]+(mult[m]>=capm?200.*(mult[m]-capm+1):0);};
  int steps=nb*4000;for(int i=0;i<steps;i++){double tp=6*pow(.01,double(i)/steps);int j=rnd(nb),x=rnd(M.size());app(pick[j],-1);double d=loc(x)-loc(pick[j]);if(d<=0||ur()<exp(-d/tp))pick[j]=x;app(pick[j],1);}
  vector<u64> all;for(int x:pick)all.push_back(bits(M[x]));int full=rk(all);
  for(int t=0;t<200000;t++){shuffle(pick.begin(),pick.end(),g);vector<u64>q;for(int j=nb-mb;j<nb;j++)q.push_back(bits(M[pick[j]]));if(rk(q)==full)break;if(t==199999)fprintf(stderr,"warning: parity mask rank\n");}
  double e6=0;for(int a=0;a<mb;a++)for(int b=a+1;b<mb;b++)for(int k=b+1;k<mb;k++)e6+=(double)n[a*mb+b]*n[b*mb+k]*n[a*mb+k]/Z;int mm=*max_element(mult.begin(),mult.end()),nz=0,ds=0;for(int a=0;a<mb;a++)for(int b=a+1;b<mb;b++){ds+=!n[a*mb+b];}for(int x:mult)nz+=x>0;
  fprintf(stderr,"masks allowed %zu used %d maxrep %d | disjoint pairs %d | rowwt %d..%d | mask rank %d | E6rand %.0f\n",M.size(),nz,mm,ds,*min_element(w.begin(),w.end()),*max_element(w.begin(),w.end()),full,e6);
  // stage 2
  path.assign((size_t)mb*mb*Z,0);used=path;pd.assign(mb*mb,{});R.resize(nb);S.assign(nb,VI(dv));placed.assign(nb,0);for(int j=0;j<nb;j++)R[j]=M[pick[j]];
  int have=0,best=0;vector<VI>bS;vector<char>bp(nb,0);long it=0;double tb=0;
  while(have<nb&&now()<tl){it++;VI u;for(int j=0;j<nb;j++)if(!placed[j])u.push_back(j);shuffle(u.begin(),u.end(),g);
    for(int j:u)if(place(R[j],S[j])){upd(j,1);have++;}
    if(have>=best){if(have>best){best=have;tb=now();}bS=S;bp=placed;}
    else if(ur()<(have<best-2?.6:.03)){for(int j=0;j<nb;j++)if(placed[j])upd(j,-1);S=bS;have=0;for(int j=0;j<nb;j++)if(bp[j]){upd(j,1);have++;}}
    if(have==nb)break; int k=1+rnd(ur()<.05?8:3);while(k--){int j=rnd(nb);if(placed[j]){upd(j,-1);have--;}}}
  int ok8=have==nb;printf("{\"out\":\"%s\",\"T\":%d,\"D\":%d,\"seed\":%s,\"masks\":%zu,\"used\":%d,\"maxrep\":%d,\"disjoint\":%d,\"rowwt\":[%d,%d],\"maskrank\":%d,\"placed\":%d,\"girth8\":%d,\"iters\":%ld,\"sec\":%.1f}\n",out.c_str(),T,D,v[8],M.size(),nz,mm,ds,*min_element(w.begin(),w.end()),*max_element(w.begin(),w.end()),full,ok8?nb:best,ok8,it,now());fflush(stdout);
  if(!ok8)return 1; save(out);
  // stage 3: choose, among legal placements, the one with fewest new 8-cycles (3-column paths; same-column-twice cycles are left to the checker)
  double te=now()+t8;vector<int>P3(Z);while(now()<te){int j=rnd(nb);VI o=S[j];upd(j,-1);auto&r=R[j];vector<vector<int>>c3(dv*dv);
    for(int i=0;i<dv;i++)for(int k=i+1;k<dv;k++){int a=r[i],b=r[k];vector<int>q(Z);for(int m=0;m<mb;m++)if(m!=b){if(m!=a){int*p=P(a,m);for(auto&x:pd[m*mb+b])for(int z=0;z<Z;z++)q[(z+x.first)%Z]+=p[z];
          for(auto&x:pd[m*mb+b]){int kk=x.second;for(int e:R[kk])if(e!=m&&e!=b&&e!=a){int se=0,sb=0;for(int h=0;h<dv;h++){if(R[kk][h]==e)se=S[kk][h];if(R[kk][h]==b)sb=S[kk][h];}for(auto&y:pd[a*mb+e])if(y.second!=kk)q[(y.first+se-sb+Z)%Z]--;}}}
        else for(int e=0;e<mb;e++)if(e!=a)for(auto&x:pd[a*mb+e])for(auto&y:pd[e*mb+a])if(y.second!=x.second)for(auto&w3:pd[a*mb+b])if(w3.second!=y.second)q[(x.first+y.first+w3.first)%Z]++;}
      c3[i*dv+k]=q;}
    auto sc=[&](const VI&s){long t=0;for(int i=0;i<dv;i++)for(int k=i+1;k<dv;k++)t+=c3[i*dv+k][(s[i]-s[k]+Z)%Z];return t;};
    vector<VI>al;VI t;for(int h=0;h<40;h++)place(r,t,&al,al.size()+20);long bs=sc(o);VI bb=o;for(auto&x:al){long q=sc(x);if(q<=bs){bs=q;bb=x;}}S[j]=bb;upd(j,1);}
  if(t8>0)save(out);return 0;}
