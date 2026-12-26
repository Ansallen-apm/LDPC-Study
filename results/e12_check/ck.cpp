// independent check of E12, written from the documented definitions; all-zero codeword with per-bit channel symmetrisation
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <random>
#include <vector>
#include <array>
#include <string>
#include <cstring>
#include <algorithm>
using namespace std; typedef unsigned char u8;
int mb,nb,Z,N; vector<vector<pair<int,int>>> col,row; // (other,shift): check z of row r uses bit (z+shift)%Z of column c
struct Lut{int a[5][2][2][5];}; // [phase][mismatch][weak][u]
Lut load(const char*f){Lut L;FILE*p=fopen(f,"r");char b[300];int n=0;while(fgets(b,300,p))if(!strncmp(b,"lut",3)){int k=0;for(char*q=b+3;*q&&k<20;q++)if(*q>='0'&&*q<='3'){L.a[n][k/10][k/5%2][k%5]=*q-'0';k++;}n++;}fclose(p);if(n!=5)exit(3);return L;}
struct R{bool ok;int it;};
R cl2(const Lut&L,const vector<u8>&e,int pc,int lat){vector<u8> s(mb*Z,0),fl(N,0),wk(N,0);
  auto tog=[&](int i){int c=i/Z,z=i%Z;for(auto&[r,h]:col[c])s[r*Z+(z-h+Z)%Z]^=1;};
  for(int i=0;i<N;i++)if(e[i])tog(i);
  auto W=[&]{int w=0;for(u8 x:s)w+=x;return w;};
  if(!W())goto end0; 
  for(int it=1;it<=20;it++){int w=W(),ph=(w<=246)+(w<=109)+(w<=0);if(it>=2&&it%2==0)ph=4;
    int G=(nb+pc-1)/pc;vector<vector<int>> due(G+lat+2);bool fin=false;
    for(int g=0;g<G;g++){for(int i:due[g])tog(i);due[g].clear();bool pend=false;for(auto&d:due)pend|=!d.empty();
      if(!pend&&!W()){fin=true;break;}
      for(int c=g*pc;c<min(nb,(g+1)*pc);c++)for(int z=0;z<Z;z++){int u=0;for(auto&[r,h]:col[c])u+=s[r*Z+(z-h+Z)%Z];int i=c*Z+z,a=L.a[ph][fl[i]][wk[i]][u];
        if(a>=2){fl[i]^=1;due[g+1+lat].push_back(i);}wk[i]=a==1||a==2;}}
    for(auto&d:due)for(int i:d)tog(i);
    if(fin||!W()){for(int i=0;i<N;i++)if(e[i]!=fl[i])return{false,it};return{true,it};}}
  return{false,20};
  end0:for(int i=0;i<N;i++)if(e[i])return{false,0};return{true,0};}
int rec(int m){static const int T[]={1,3,4,5,6,7,11},V[]={0,1,2,3,3,4,5,8};int k=0;while(k<7&&m>=T[k])k++;return V[k];}
R nms(vector<int> L){vector<vector<int>> C(mb);for(int r=0;r<mb;r++)C[r].assign(row[r].size()*Z,0);
  auto cl=[](int x){return max(-31,min(31,x));};
  auto good=[&]{for(int r=0;r<mb;r++)for(int z=0;z<Z;z++){int p=0;for(auto&[c,h]:row[r])p^=L[c*Z+(z+h)%Z]<0;if(p)return false;}return true;};
  for(int it=1;it<=20;it++){for(int r=0;r<mb;r++){int d=row[r].size();for(int z=0;z<Z;z++){int m1=99,m2=99,a=-1,sg=0,q[64];
        for(int k=0;k<d;k++){int x=q[k]=cl(L[row[r][k].first*Z+(z+row[r][k].second)%Z]-C[r][k*Z+z]);int m=abs(x);sg^=x<0;if(m<m1){m2=m1;m1=m;a=k;}else if(m<m2)m2=m;}
        for(int k=0;k<d;k++){int m=rec(k==a?m2:m1),x=(sg^(q[k]<0))?-m:m;C[r][k*Z+z]=x;L[row[r][k].first*Z+(z+row[r][k].second)%Z]=cl(q[k]+x);}}}
    if(good()){for(int x:L)if(x<0)return{false,it};return{true,it};}}
  return{false,20};}
int main(int c,char**v){ // ck code cl2 lutOld lutNew p10 p01 frames seed pc | ck code nms dmc frames seed
  FILE*p=fopen(v[1],"r");if(fscanf(p,"%d%d%d",&mb,&nb,&Z)!=3)return 1;N=nb*Z;col.resize(nb);row.resize(mb);for(int r=0;r<mb;r++)for(int j=0;j<nb;j++){int s;if(fscanf(p,"%d",&s)!=1)return 1;if(s>=0){col[j].push_back({r,s});row[r].push_back({j,s});}}
  if(!strcmp(v[2],"cl2")){Lut A=load(v[3]),B=load(v[4]);double a=atof(v[5]),b=atof(v[6]);long F=atol(v[7]);mt19937_64 g(atol(v[8]));int pc=atoi(v[9]);uniform_real_distribution<double>U;
    long fa=0,fb=0,oa=0,ob=0,un=0;double ia=0,ib=0,d=0,d2=0;vector<u8>e(N);for(long f=0;f<F;f++){unsigned long x=0;for(int i=0;i<N;i++){if(i%64==0)x=g();e[i]=U(g)<((x>>(i%64)&1)?a:b);}
      R q=cl2(A,e,pc,2),r=cl2(B,e,pc,2);fa+=!q.ok;fb+=!r.ok;oa+=!q.ok&&r.ok;ob+=q.ok&&!r.ok;un+=(!q.ok&&q.it<20)+(!r.ok&&r.it<20);ia+=q.it;ib+=r.it;double y=r.it-q.it;d+=y;d2+=y*y;}
    printf("%s p10=%s p01=%s pc=%d F=%ld fail old/new %ld/%ld only old/new %ld/%ld avgit %.4f/%.4f diff %.4f se %.4f early-wrong %ld\n",v[1]+40,v[5],v[6],pc,F,fa,fb,oa,ob,ia/F,ib/F,d/F,sqrt((d2/F-d*d/F/F)/F),un);
  }else{FILE*h=fopen(v[3],"r");char b[400];vector<array<double,3>>P;while(fgets(b,400,h)){double x,y,l;if(sscanf(b,"%lf%lf%lf",&x,&y,&l)==3)P.push_back({x,y,l});}
    long F=atol(v[4]);mt19937_64 g(atol(v[5]));uniform_real_distribution<double>U;int q=P.size();double mx=0;for(auto&t:P)mx=max(mx,fabs(t[2]));vector<int>Lq;for(auto&t:P){int k=lround(t[2]*7/mx);Lq.push_back(k?k:(t[2]>=0?1:-1));}
    long fe=0;double it=0;vector<int>L(N);for(long f=0;f<F;f++){unsigned long x=0;for(int i=0;i<N;i++){if(i%64==0)x=g();int b=x>>(i%64)&1,s=0;double u=U(g);while(s<q-1&&u>=P[s][b]){u-=P[s][b];s++;}L[i]=b?-Lq[s]:Lq[s];}R r=nms(L);fe+=!r.ok;it+=r.it;}
    printf("%s %s F=%ld fail %ld fer %.5f avgit %.4f\n",v[1]+40,v[3],F,fe,(double)fe/F,it/F);}}
