// Independent brute force: enumerate EVERY connected VN set of size <= amax (ESU algorithm) of a small code, compute b = number of odd checks, count
// sets / Z (roots: one bit per block column, weight 1/size). No cycle or adjacency-table logic shared with codesearch. usage: brute code amax
#include <cstdio>
#include <cstdlib>
#include <map>
#include <set>
#include <vector>
using namespace std;
int main(int c,char**v){int mb,nb,Z;FILE*f=fopen(v[1],"r");if(fscanf(f,"%d %d %d",&mb,&nb,&Z)!=3)return 1;int N=nb*Z,am=atoi(v[2]);vector<vector<int>> vc(N),cv(mb*Z);for(int r=0;r<mb;r++)for(int j=0;j<nb;j++){int s;if(fscanf(f,"%d",&s)!=1)return 1;if(s>=0)for(int z=0;z<Z;z++){vc[j*Z+(z+s)%Z].push_back(r*Z+z);cv[r*Z+z].push_back(j*Z+(z+s)%Z);}}
  vector<set<int>> nb_(N);for(int u=0;u<N;u++)for(int k:vc[u])for(int w:cv[k])if(w!=u)nb_[u].insert(w);
  map<pair<int,int>,double> H,Y;int cyc=0;vector<int> full(mb*Z,0);vector<int> S,cnt(mb*Z,0),mark(N,0);int odd=0;
  auto tog=[&](int u,int sg){for(int k:vc[u]){int x=full[k];full[k]+=sg;cyc+=max(0,full[k]-1)-max(0,x-1);cnt[k]^=1;odd+=cnt[k]?1:-1;}};
  auto ext=[&](auto&self,vector<int> E,int root)->void{{H[{(int)S.size(),odd}]+=1./S.size();int a=S.size();if(cyc-(a-1)>0)Y[{a,cyc-a+1}]+=1./a;};if((int)S.size()==am)return;while(!E.empty()){int w=E.back();E.pop_back();vector<int> E2=E,add;for(int x:nb_[w])if(!mark[x]){mark[x]=1;add.push_back(x);E2.push_back(x);}S.push_back(w);tog(w,1);self(self,E2,root);tog(w,-1);S.pop_back();for(int x:add)mark[x]=0;}};
  for(int u=0;u<N;u+=Z){vector<int> E;mark[u]=1;for(int x:nb_[u])if(!mark[x]){mark[x]=1;E.push_back(x);}S={u};tog(u,1);ext(ext,E,u);tog(u,-1);S.clear();mark[u]=0;for(int x:nb_[u])mark[x]=0;}
  for(auto&h:Y)printf("a%d_cyc%d %.3f\n",h.first.first,h.first.second,h.second);
  for(auto&h:H)if(h.first.second<=2*h.first.first)printf("(%d,%d) %.3f\n",h.first.first,h.first.second,h.second);}
