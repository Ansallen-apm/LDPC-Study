// Cycle-level modulo scheduler. Tasks = (frame, layer[, sub-layer]); one period T executes one iteration of F frames.
// Rules: at most `cap` tasks per cycle; two tasks of the same frame that touch a common bit group must be >= D cycles apart (cyclically).
// split Q>1: each layer is cut into Q sub-layers of Z/Q checks (row z mod Q); bit groups are (column, bit mod Q); cap = Q*lanes, i.e. same edge parallelism.
// Finds the smallest T for which min-conflicts search reaches zero violations, and prints a lower bound.
// usage: schedule code D F Q lanes secs_per_T [print]
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>
using namespace std;typedef vector<int> VI;
int main(int c,char**v){int mb,nb,Z;FILE*f=fopen(v[1],"r");if(!f||fscanf(f,"%d %d %d",&mb,&nb,&Z)!=3)return 1;vector<VI>B(mb,VI(nb));for(auto&r:B)for(int&x:r)if(fscanf(f,"%d",&x)!=1)return 1;
  int D=atoi(v[2]),F=atoi(v[3]),Q=atoi(v[4]),lanes=atoi(v[5]);double secs=atof(v[6]);bool pr=c>7;int n1=mb*Q,cap=Q*lanes,n=n1*F;
  vector<vector<char>>C(n1,vector<char>(n1));for(int a=0;a<n1;a++)for(int b=0;b<n1;b++)if(a!=b)for(int j=0;j<nb;j++){int x=B[a/Q][j],y=B[b/Q][j];if(x>=0&&y>=0&&(a%Q+x)%Q==(b%Q+y)%Q){C[a][b]=1;break;}}
  // lower bound: resource, and D * (largest clique found greedily) since clique members are pairwise >= D apart
  mt19937 g(1);int cl=0;for(int t=0;t<20000;t++){VI p(n1);for(int i=0;i<n1;i++)p[i]=i;shuffle(p.begin(),p.end(),g);VI k;for(int x:p){bool o=true;for(int y:k)o&=C[x][y];if(o)k.push_back(x);}cl=max(cl,(int)k.size());}
  int lb=max((n+cap-1)/cap,cl*D);vector<VI>adj(n);for(int a=0;a<n;a++)for(int b=0;b<n1;b++)if(C[a%n1][b])adj[a].push_back(a/n1*n1+b);
  for(int T=lb;;T++){auto t0=chrono::steady_clock::now();auto el=[&]{return chrono::duration<double>(chrono::steady_clock::now()-t0).count();};
    bool rr=Q==1&&lanes==1&&T%mb==0&&F<=T/mb; // first try plain round-robin: layer i of frame f at i*(T/mb)+f
    while(el()<secs){ // one restart
      VI s(n),load(T);vector<VI>pen(n,VI(T));auto put=[&](int a,int t,int sg){load[t]+=sg;for(int b:adj[a])for(int d=-D+1;d<D;d++)pen[b][((t+d)%T+T)%T]+=sg;};
      // T<2D-1 would double count; harmless (still >0 when violated)
      VI o(n);for(int i=0;i<n;i++)o[i]=i;shuffle(o.begin(),o.end(),g);
      for(int a:o){int bt=0,bc=1e9,k=0;for(int t=0;t<T;t++){int q=pen[a][t]*1+(load[t]>=cap?2:0);if(q<bc){bc=q;bt=t;k=1;}else if(q==bc&&g()%++k==0)bt=t;}if(rr)bt=a%mb*(T/mb)+a/mb;s[a]=bt;put(a,bt,1);}
      int lim0=rr?2:1<<30;rr=false;
      vector<VI>tabu(n,VI(T));int lim=min(lim0,400*n);
      for(int it=1;it<lim;it++){VI bad;for(int a=0;a<n;a++)if(pen[a][s[a]]||load[s[a]]>cap)bad.push_back(a);
        if(bad.empty()){printf("{\"code\":\"%s\",\"D\":%d,\"F\":%d,\"Q\":%d,\"lanes\":%d,\"T\":%d,\"cycles_per_iter_per_frame\":%.3f,\"lower_bound_T\":%d,\"clique\":%d,\"optimal\":%s",v[1],D,F,Q,lanes,T,(double)T/F,lb,cl,T==lb?"true":"false");
          if(pr){printf(",\"slots\":[");for(int a=0;a<n;a++)printf("%s%d",a?",":"",s[a]);printf("]");}printf("}\n");return 0;}
        int a=bad[g()%bad.size()],bt=-1,bc=1e9,k=0;for(int t=0;t<T;t++)if(t!=s[a]&&tabu[a][t]<it){int q=pen[a][t]+(load[t]>=cap?2:0);if(q<bc){bc=q;bt=t;k=1;}else if(q==bc&&g()%++k==0)bt=t;}
        if(bt<0)continue;tabu[a][s[a]]=it+5+g()%10;put(a,s[a],-1);s[a]=bt;put(a,bt,1);if((it&63)==0&&el()>secs)break;}
    }}}
