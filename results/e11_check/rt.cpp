// Independent routability check for E11 floorplans. in: "W H nm nn", macros "x y w h", nets "k x y ...". args: gcell niter use4 use5 open
// (1) router-independent bound: nets whose bounding box crosses a full cut line vs all tracks on that line; (2) own PathFinder: MST two-pin connections, L start, Dijkstra rip-up.
#include <bits/stdc++.h>
using namespace std; int main(int c,char**v){double g=atof(v[1]);int IT=atoi(v[2]);double u4=atof(v[3]),u5=atof(v[4]);bool op=atoi(v[5]);double W,H;int nm,nn;if(scanf("%lf%lf%d%d",&W,&H,&nm,&nn)!=4)return 1;
 auto t=[](double p){return 1000/p;};double K=.75,hm=(t(64)+t(80))*K,vm=hm,hc=hm+t(39)*.5+t(48)*K,vc=vm+t(36)*.5+t(48)*K;if(op){hm+=t(48)*(K-u4);vm+=t(48)*(K-u5);}
 int X=ceil(W/g),Y=ceil(H/g),N=X*Y;vector<double>cv(N,0);for(int m=0;m<nm;m++){double x,y,w,h;scanf("%lf%lf%lf%lf",&x,&y,&w,&h);for(int j=y/g;j<Y&&j*g<y+h;j++)for(int i=x/g;i<X&&i*g<x+w;i++)cv[j*X+i]+=(min(x+w,(i+1)*g)-max(x,i*g))*(min(y+h,(j+1)*g)-max(y,j*g))/g/g;}
 vector<float>cap(2*N,0),hs(2*N,1);vector<int>us(2*N,0);for(int a=0;a<N;a++){if(a%X<X-1){double q=min(1.,(cv[a]+cv[a+1])/2);cap[2*a]=g*(hc*(1-q)+hm*q);}if(a/X<Y-1){double q=min(1.,(cv[a]+cv[a+X])/2);cap[2*a+1]=g*(vc*(1-q)+vm*q);}}
 struct T{vector<pair<int,int>>c;vector<vector<int>>p;};vector<T>R(nn);vector<double>cx(X,0),cy(Y,0);double hp=0;
 for(auto&n:R){int k;scanf("%d",&k);vector<int>q;double a=1e9,b=-1,d=1e9,e=-1;while(k--){double x,y;scanf("%lf%lf",&x,&y);a=min(a,x);b=max(b,x);d=min(d,y);e=max(e,y);q.push_back(min(Y-1,(int)(y/g))*X+min(X-1,(int)(x/g)));}hp+=b-a+e-d;
  for(int i=min(X-1,int(a/g));i<min(X-1,int(b/g));i++)cx[i]++;for(int i=min(Y-1,int(d/g));i<min(Y-1,int(e/g));i++)cy[i]++;
  sort(q.begin(),q.end());q.erase(unique(q.begin(),q.end()),q.end());vector<int>D(q.size(),1e9),F(q.size(),0);vector<char>in(q.size(),0);int u=0;for(size_t s=1;s<q.size();s++){in[u]=1;int bi=-1;for(size_t i=0;i<q.size();i++)if(!in[i]){int w=abs(q[i]%X-q[u]%X)+abs(q[i]/X-q[u]/X);if(w<D[i]){D[i]=w;F[i]=u;}if(bi<0||D[i]<D[bi])bi=i;}n.c.push_back({q[F[bi]],q[bi]});u=bi;}n.p.resize(n.c.size());}
 double w1=0,w2=0,ex=0,dem=0;for(int i=0;i<X-1;i++){double s=0;for(int j=0;j<Y;j++)s+=cap[2*(j*X+i)];w1=max(w1,cx[i]/s);ex+=max(0.,cx[i]-s);dem+=cx[i];}for(int j=0;j<Y-1;j++){double s=0;for(int i=0;i<X;i++)s+=cap[2*(j*X+i)+1];w2=max(w2,cy[j]/s);ex+=max(0.,cy[j]-s);dem+=cy[j];}
 double cs=0;for(float x:cap)cs+=x;printf("  nets %d HPWL %.1f m; HPWL/capacity %.2f; worst cut demand/capacity V %.2f H %.2f; overflow lower bound %.1f%%\n",nn,hp/1e6,hp/g/cs,w1,w2,100*ex/dem);fflush(stdout);if(!IT)return 0;
 double pf=.5;vector<int>own(2*N,-1);vector<double>ds(N);vector<int>fr(N),se(N,-1),dn(N,-1);int st=0;auto co=[&](int e){double o=us[e]+1-cap[e];return hs[e]*(1+(o>0?pf*(1+o):0)+max(0.,us[e]/cap[e]-.8)*.5);};
 auto cnt=[&](int k,int s){set<int>S;for(auto&p:R[k].p)S.insert(p.begin(),p.end());for(int e:S)us[e]+=s;};
 vector<int>o(nn);iota(o.begin(),o.end(),0);auto len=[&](int k){int s=0;for(auto&q:R[k].c)s+=abs(q.first%X-q.second%X)+abs(q.first/X-q.second/X);return s;};vector<int>L(nn);for(int k=0;k<nn;k++)L[k]=len(k);stable_sort(o.begin(),o.end(),[&](int a,int b){return L[a]<L[b];});
 for(int k:o){for(size_t i=0;i<R[k].c.size();i++){auto[a,b]=R[k].c[i];double best=1e30;for(int s=0;s<2;s++){vector<int>p;double w=0;int x=a%X,y=a/X,x2=b%X,y2=b/X;auto hz=[&]{while(x!=x2){int nx=x+(x2>x?1:-1);int e=2*(y*X+min(x,nx));p.push_back(e);w+=co(e);x=nx;}};auto vt=[&]{while(y!=y2){int ny=y+(y2>y?1:-1);int e=2*(min(y,ny)*X+x)+1;p.push_back(e);w+=co(e);y=ny;}};if(s){hz();vt();}else{vt();hz();}if(w<best){best=w;R[k].p[i]=p;}}}cnt(k,1);}
 for(int it=0;;it++){double ov=0,wl=0;for(int e=0;e<2*N;e++){wl+=us[e];ov+=max(0.f,us[e]-cap[e]);}if(it%5==0||it==IT||ov<1)printf("  it %d wl %.1f m overflow %.4f%%\n",it,wl*g/1e6,100*ov/wl);fflush(stdout);if(it==IT||ov<1)break;
  for(int e=0;e<2*N;e++)if(us[e]>cap[e])hs[e]+=.4*min(1.f,(us[e]-cap[e])/cap[e]*4+.1f);pf=min(50.,pf*1.6);
  for(int k:o){bool bad=false;for(auto&p:R[k].p)for(int e:p)if(us[e]>cap[e])bad=true;if(!bad)continue;cnt(k,-1);
   for(auto&p:R[k].p)for(int e:p)own[e]=k;
   for(size_t i=0;i<R[k].c.size();i++){auto[a,b]=R[k].c[i];bool h=false;for(int e:R[k].p[i])if(us[e]+1>cap[e])h=true;if(!h)continue;int m=3+it;int x0=max(0,min(a%X,b%X)-m),x1=min(X-1,max(a%X,b%X)+m),y0=max(0,min(a/X,b/X)-m),y1=min(Y-1,max(a/X,b/X)+m);st++;priority_queue<pair<double,int>,vector<pair<double,int>>,greater<>>Q;ds[a]=0;se[a]=st;fr[a]=-1;Q.push({0,a});
    set<int>mine;for(size_t j=0;j<R[k].p.size();j++)if(j!=i)mine.insert(R[k].p[j].begin(),R[k].p[j].end());bool mu=R[k].p.size()>1;
    while(!Q.empty()){auto[d0,n]=Q.top();Q.pop();if(dn[n]==st)continue;dn[n]=st;if(n==b)break;auto go=[&](int q,int e){double d=ds[n]+(mu&&mine.count(e)?.01:co(e));if(se[q]!=st||d<ds[q]){se[q]=st;ds[q]=d;fr[q]=e;Q.push({d+abs(q%X-b%X)*(mu?.01:1.)+abs(q/X-b/X)*(mu?.01:1.),q});}};int x=n%X,y=n/X;if(x<x1)go(n+1,2*n);if(x>x0)go(n-1,2*(n-1));if(y<y1)go(n+X,2*n+1);if(y>y0)go(n-X,2*(n-X)+1);}
    vector<int>p;for(int n=b;n!=a;){int e=fr[n];p.push_back(e);int q=e/2;n=(n==q)?((e&1)?q+X:q+1):q;}R[k].p[i]=p;}
   cnt(k,1);}}}
