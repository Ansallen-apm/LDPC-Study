// Re-order the layers (block rows) of a finished code to minimise harmful K2,3 for a decoder; the graph is unchanged.
// usage: order code.txt out.txt amp:num:qp:qm:iters D T slots|- steps seed
#include <cstdio>
#include <vector>
#include <string>
#include <sstream>
#include <random>
#include <cmath>
#include "harm.h"
using namespace std;struct K{Ev e[24];int n;};
int main(int c,char**v){int mb,nb,Z;FILE*f=fopen(v[1],"r");if(!f||fscanf(f,"%d %d %d",&mb,&nb,&Z)!=3)return 1;vector<vector<int>>B(mb,vector<int>(nb));for(auto&r:B)for(int&x:r)if(fscanf(f,"%d",&x)!=1)return 1;fclose(f);
  Dec d;sscanf(v[3],"%d:%d:%d:%d:%d",&d.amp,&d.num,&d.qp,&d.qm,&d.iters);int D=atoi(v[4]),T=atoi(v[5]);vector<int>sl;if(T){stringstream s(v[6]);string t;while(getline(s,t,','))sl.push_back(stoi(t));}int steps=atoi(v[7]);mt19937 g(atoi(v[8]));
  struct E{int r,s;};vector<vector<E>>col(nb),row(mb);for(int r=0;r<mb;r++)for(int j=0;j<nb;j++)if(B[r][j]>=0){col[j].push_back({r,B[r][j]});row[r].push_back({j,B[r][j]});}
  auto md=[&](int x){x%=Z;return x<0?x+Z:x;};vector<K> L;struct M{int v,a,b;};vector<vector<M>> h(nb*Z);
  for(int j=0;j<nb;j++){vector<int>t;for(auto&e:col[j])for(auto&x:row[e.r])if(x.r!=j){int xv=md(x.s-e.s);for(auto&e2:col[x.r])if(e2.r!=e.r)for(auto&w:row[e2.r])if(w.r!=x.r){int k=w.r*Z+md(xv-e2.s+w.s);if(k==j*Z)continue;t.push_back(k);h[k].push_back({x.r,e.r,e2.r});}}
    for(int k:t){auto&H=h[k];int n=H.size();if(k>j*Z||k/Z==j)for(int a=0;a<n;a++)for(int b=a+1;b<n;b++)for(int q=b+1;q<n;q++){if(k/Z<j||(k/Z==j&&(k%Z)*2>Z))continue;K z;z.n=0;M m[3]={H[a],H[b],H[q]};
            auto ext=[&](int cc,int id,auto used){for(auto&e:col[cc])if(!used(e.r))z.e[z.n++]={e.r,(signed char)id,-1};};
            ext(j,0,[&](int r){return r==m[0].a||r==m[1].a||r==m[2].a;});ext(k/Z,1,[&](int r){return r==m[0].b||r==m[1].b||r==m[2].b;});
            for(int i=0;i<3;i++){z.e[z.n++]={m[i].a,0,(signed char)(2+i)};z.e[z.n++]={m[i].b,1,(signed char)(2+i)};ext(m[i].v,2+i,[&](int r){return r==m[i].a||r==m[i].b;});}L.push_back(z);}H.clear();}}
  vector<int>pos(mb);for(int i=0;i<mb;i++)pos[i]=i; // pos[r]=new place
  auto cost=[&]{long n=0;Ev e[24];for(auto&k:L){for(int i=0;i<k.n;i++){e[i]=k.e[i];e[i].r=pos[e[i].r];}n+=stuck(d,e,k.n,5);}return n;};
  vector<vector<char>>ov(mb,vector<char>(mb));for(int a=0;a<mb;a++)for(int b=0;b<mb;b++)for(int j=0;j<nb;j++)ov[a][b]|=B[a][j]>=0&&B[b][j]>=0;
  auto ok=[&]{if(!T)return true;for(int a=0;a<mb;a++)for(int b=0;b<a;b++)if(ov[a][b]){int x=abs(sl[pos[a]]-sl[pos[b]]);x=min(x,T-x);if(x<D)return false;}return true;};
  if(!ok()){fprintf(stderr,"input order violates the schedule\n");return 1;}
  long cur=cost(),best=cur,start=cur;auto bp=pos;long feas=0;for(int i=0;i<steps;i++){double Tm=start*.02*pow(.02,double(i)/steps);auto old=pos;int m=g()%4,a=g()%mb,b=g()%mb;
    if(m==0)swap(pos[a],pos[b]);else if(m==1){int k=1+g()%(mb-1);for(int&x:pos)x=(x+k)%mb;}else if(m==2)for(int&x:pos)x=mb-1-x;else{int s=min(4,mb);int q=g()%max(1,mb/s),t=g()%max(1,mb/s);for(int&x:pos){if(x/s==q)x=t*s+x%s;else if(x/s==t)x=q*s+x%s;}}
    if(!ok()){pos=old;continue;}feas++;long n=cost();if(n<=cur||(g()>>5)*0x1p-27<exp((cur-n)/Tm)){cur=n;if(n<best){best=n;bp=pos;}}else pos=old;}
  printf("{\"code\":\"%s\",\"k23_listed\":%zu,\"harmful_start\":%ld,\"harmful_best\":%ld,\"feasible_moves\":%ld}\n",v[1],L.size(),start,best,feas);
  vector<int>inv(mb);for(int r=0;r<mb;r++)inv[bp[r]]=r;f=fopen(v[2],"w");fprintf(f,"%d %d %d\n",mb,nb,Z);for(int i=0;i<mb;i++)for(int j=0;j<nb;j++)fprintf(f,"%d%c",B[inv[i]][j],j+1<nb?' ':'\n');fclose(f);}
