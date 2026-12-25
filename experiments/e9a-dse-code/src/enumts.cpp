// Trapping-set enumeration from short cycles by "dot" and "2-VN path" expansion, one representative per QC orbit.
// env NOPA2=1 disables the 2-VN path expansion (needed for dv=4 to stay small).
// Uses only the graph: no decoder, no Monte Carlo failures.  usage: enumts code amax "a:bmax,a:bmax,..." cyc_max out
#include <array>
#include <functional>
#include "fast.h"
typedef array<int,12> TS; // sorted, padded with INT_MAX
struct H{size_t operator()(const TS&t)const{u64 h=1469598103934665603ull;for(int v:t){h^=v;h*=1099511628211ull;h^=h>>29;}return h;}};
int main(int ac,char**av){Code c;c.load(av[1]);int amax=atoi(av[2]);int bm[13];fill(bm,bm+13,-1);{stringstream s(av[3]);string t;while(getline(s,t,',')){int a,b;sscanf(t.c_str(),"%d:%d",&a,&b);bm[a]=b;}}int cyc=atoi(av[4]);int Z=c.Z,N=c.N;
  vector<vector<int>> vc(N),cv(c.M);for(auto&e:c.e)for(int z=0;z<Z;z++){int v=e.c*Z+(z+e.s)%Z,k=e.r*Z+z;vc[v].push_back(k);cv[k].push_back(v);}
  auto canon=[&](TS t,int a){int mc=t[0]/Z;TS best;best.fill(INT32_MAX);for(int i=0;i<a&&t[i]/Z==mc;i++){int d=Z-t[i]%Z;TS u;u.fill(INT32_MAX);for(int j=0;j<a;j++)u[j]=t[j]/Z*Z+(t[j]+d)%Z;sort(u.begin(),u.begin()+a);if(u<best)best=u;}return best;};
  vector<unordered_set<TS,H>> S(amax+1);vector<int> cnt(c.M,0),deg(N,0);
  auto bval=[&](const TS&t,int a){for(int i=0;i<a;i++)for(int k:vc[t[i]])cnt[k]^=1;int b=0;for(int i=0;i<a;i++)for(int k:vc[t[i]]){b+=cnt[k];cnt[k]=0;}return b;};
  auto add=[&](TS t,int a){sort(t.begin(),t.begin()+a);for(int i=1;i<a;i++)if(t[i]==t[i-1])return;if(bval(t,a)>bm[a])return;S[a].insert(canon(t,a));};
  // simple cycles through VN (c0,0) with all columns >= c0
  vector<int> via(N,-1);
  for(int c0=0;c0<c.nb;c0++){int v0=c0*Z;for(int k:vc[v0])for(int v:cv[k])if(v!=v0)via[v]=k;
    TS t;t.fill(INT32_MAX);t[0]=v0; function<void(int,int,int)> rec=[&](int len,int last,int k1){ // last VN reached; k1 = first check used
      int ck[8];(void)ck; if(len>=3&&via[last]>=0){int kk=via[last];bool ok=kk!=k1;if(ok&&bm[len]>=0){add(t,len);}}
      if(len>=cyc)return;for(int k:vc[last]){if(k/Z==0&&0)continue;bool used=false;for(int i=0;i+1<len;i++)for(int q:vc[t[i]])if(q==k)used=true;if(used)continue;for(int v:cv[k])if(v!=last&&v/Z>=c0){t[len]=v;if(len+1<cyc||via[v]>=0)rec(len+1,v,len==1?k:k1);t[len]=INT32_MAX;}}};
    rec(1,v0,-1);for(int k:vc[v0])for(int v:cv[k])via[v]=-1;}
  for(int a=3;a<=amax;a++){map<int,long> hb;long n0=S[a].size();
    for(auto&t:S[a]){hb[bval(t,a)]++;if(a==amax)continue;vector<int> od,vs;for(int i=0;i<a;i++)for(int k:vc[t[i]])cnt[k]^=1;for(int i=0;i<a;i++)for(int k:vc[t[i]])if(cnt[k]){cnt[k]=0;od.push_back(k);}
      for(int k:od)for(int v:cv[k])if(deg[v]++==0)vs.push_back(v);for(int i=0;i<a;i++)deg[t[i]]=-1000;
      for(int v:vs)if(deg[v]>=2){TS u=t;u[a]=v;add(u,a+1);}
      if(!getenv("NOPA2")&&a+2<=amax&&bm[a+2]>=0)for(int k:od)for(int v:cv[k])if(deg[v]>=1)for(int q:vc[v])if(q!=k)for(int w:cv[q])if(w!=v&&deg[w]>=1){bool other=false;for(int z:vc[w])if(z!=q&&z!=k)for(int o:od)other|=o==z;if(other){TS u=t;u[a]=v;u[a+1]=w;add(u,a+2);}}
      for(int i=0;i<a;i++)deg[t[i]]=0;for(int v:vs)deg[v]=0;}
    fprintf(stderr,"a=%d orbits=%ld :",a,n0);for(auto&x:hb)fprintf(stderr," b%d=%ld",x.first,x.second);fprintf(stderr,"\n");}
  FILE*f=fopen(av[5],"w");for(int a=1;a<=amax;a++)for(auto&t:S[a]){fprintf(f,"%d %d",a,bval(t,a));for(int i=0;i<a;i++)fprintf(f," %d",t[i]);fprintf(f,"\n");}fclose(f);}
