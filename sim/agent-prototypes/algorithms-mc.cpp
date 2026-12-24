// usage: s key=val ...   all-zero codeword (+1). see defaults
#include <bits/stdc++.h>
#include <thread>
#include <atomic>
#include <mutex>
using namespace std; typedef vector<float> VF;
map<string,string> A; double g(const char*k,double d){auto i=A.find(k);return i==A.end()?d:atof(i->second.c_str());}
string gs(const char*k,string d){auto i=A.find(k);return i==A.end()?d:i->second;}
VF gl(const char*k,string d){VF r;stringstream s(gs(k,d));string t;while(getline(s,t,','))r.push_back(atof(t.c_str()));return r;}
double Q(double x){return .5*erfc(x/sqrt(2.));}
double Qi(double p){double a=0,b=10;for(int i=0;i<80;i++){double m=(a+b)/2;(Q(m)>p?a:b)=m;}return a;}
int dv,nb,Z,n,m,dc;vector<int> sh,cn,vn; // cn[m*dc] , vn[n*dv]=edge
void code(){mt19937 r((int)g("cseed",1));sh.assign(dv*nb,0);
 for(int c=0;c<nb;){bool ok=false;for(int t=0;t<2000000&&!ok;t++){for(int i=0;i<dv;i++)sh[i*nb+c]=(i==0||c==0)?0:r()%Z;ok=true;
   for(int c2=0;c2<c&&ok;c2++)for(int i=0;i<dv&&ok;i++)for(int j=0;j<i;j++)if((sh[i*nb+c]-sh[j*nb+c]-sh[i*nb+c2]+sh[j*nb+c2]+2*Z)%Z==0){ok=false;break;}}
   if(ok)c++;else c=0;}
 cn.resize(m*dc);vn.assign(n*dv,0);for(int i=0;i<dv;i++)for(int z=0;z<Z;z++)for(int c=0;c<nb;c++){int v=c*Z+(z+sh[i*nb+c])%Z,e=(i*Z+z)*dc+c;cn[e]=v;vn[v*dv+i]=e;}}
struct Rng{uint64_t s;uint64_t nx(){s+=0x9E3779B97F4A7C15ull;uint64_t z=s;z=(z^(z>>30))*0xBF58476D1CE4E5B9ull;z=(z^(z>>27))*0x94D049BB133111EBull;return z^(z>>31);}
 float u(){return ((nx()>>40)+.5f)*(1.f/16777216.f);} };
void gauss(Rng&r,VF&x,float s,float mu){for(size_t i=0;i+1<x.size()+1;i+=2){float a=sqrtf(-2*logf(r.u())),b=6.2831853f*r.u();x[i]=mu+s*a*cosf(b);if(i+1<x.size())x[i+1]=mu+s*a*sinf(b);}}
// channel quantisation : MMI thresholds
double MI(const vector<double>&P,const vector<double>&N){double I=0;for(size_t i=0;i<P.size();i++){double s=(P[i]+N[i])/2;if(P[i]>0)I+=.5*P[i]*log2(P[i]/s);if(N[i]>0)I+=.5*N[i]*log2(N[i]/s);}return I;}
struct Ch{vector<double> t;vector<double> llr;double sg;double mi;};
void bins(const vector<double>&t,double sg,vector<double>&P,vector<double>&N){vector<double> e={-1e9};for(int i=t.size()-1;i>=0;i--)e.push_back(-t[i]);e.push_back(0);for(double x:t)e.push_back(x);e.push_back(1e9);P.clear();N.clear();
 for(size_t i=0;i+1<e.size();i++){P.push_back(Q((e[i]-1)/sg)-Q((e[i+1]-1)/sg));N.push_back(Q((e[i]+1)/sg)-Q((e[i+1]+1)/sg));}}
Ch mk(int cb,double sg){Ch c;c.sg=sg;int k=cb==1?0:cb==2?1:3;vector<double>P,N;double best=-1;
 auto ev=[&](vector<double> t){bins(t,sg,P,N);double I=MI(P,N);if(I>best){best=I;c.t=t;}};
 if(k==0)ev({});if(k==1)for(double a=.02;a<1;a+=.01)ev({a});if(k==3)for(double a=.02;a<.5;a+=.02)for(double b=a+.02;b<.8;b+=.02)for(double d=b+.02;d<1.2;d+=.02)ev({a,b,d});
 bins(c.t,sg,P,N);for(int i=0;i<=k;i++)c.llr.push_back(log(P[k+1+i]/N[k+1+i]));c.mi=best;return c;}
string alg,sched;int maxit;float alpha_,beta_,scale,mm,am;int onemin,scms;float d1;VF rth,rval;float p_,delta_;VF rho;VF gw;int gbb,gbsw;float ngw,ngeta,ngth,nglam;int ngsm;
static float TB[1025];struct Dec{VF L,R,V,app,P;vector<int8_t> x,s;vector<uint8_t> hd,lst,m1,mc;VF E;float t[256];
 Dec():R(m*dc),V(m*dc),app(n),P(m*dc),x(n),s(m),hd(n),lst(n),m1(m*dc),mc(m*dc),E(n){}
 inline float qm(float a){if(mm>0){a=roundf(a);return a>mm?mm:a<-mm?-mm:a;}return a;}
 inline float mag(float a){if(!rth.empty()){int i=0;while(i<(int)rth.size()&&a>=rth[i])i++;return rval[i];}
   a=a*alpha_-beta_;if(a<0)a=0;if(mm>0)a=floorf(a+.5f);return a;}
 void row(const float*V,float*R){
  if(alg=="sp"){float f[256],b[256];auto bx=[](float a,float b){float s=(a<0)!=(b<0)?-1.f:1.f;float x=fabsf(a),y=fabsf(b);float u=fabsf(a+b),w=fabsf(a-b);return s*(min(x,y))+(u<16?TB[(int)(u*64)]:0)-(w<16?TB[(int)(w*64)]:0);};
   f[0]=V[0];for(int j=1;j<dc;j++)f[j]=bx(f[j-1],V[j]);b[dc-1]=V[dc-1];for(int j=dc-2;j>=0;j--)b[j]=bx(b[j+1],V[j]);
   R[0]=b[1];R[dc-1]=f[dc-2];for(int j=1;j<dc-1;j++)R[j]=bx(f[j-1],b[j+1]);return;}
  float a=1e9,b=1e9;int ia=0,sg=0;for(int j=0;j<dc;j++){float x=fabsf(V[j]);sg^=V[j]<0;if(x<a){b=a;a=x;ia=j;}else if(x<b)b=x;}
  if(onemin)b=a+d1;float A=mag(a),B=mag(b);for(int j=0;j<dc;j++){float q=j==ia?B:A;R[j]=(sg^(V[j]<0))?-q:q;}}
 bool syn(){for(int i=0;i<m;i++){int q=0;for(int j=0;j<dc;j++)q^=hd[cn[i*dc+j]];if(q)return false;}return true;}
 void hard(){for(int v=0;v<n;v++)hd[v]=app[v]<0||(app[v]==0&&L[v]<0);}
 inline float zs(float v,int e){return v==0?(L[cn[e]]<0?-1e-6f:1e-6f):v;}
 inline float sc(float v,int e){if(scms){float pv=P[e];if(pv*v<0)v=0;P[e]=v;}return v;}
 int mp(){app=L;fill(R.begin(),R.end(),0.f);fill(P.begin(),P.end(),0.f);
  if(sched=="s"){for(int e=0;e<m*dc;e++)V[e]=zs(qm(L[cn[e]]),e);}
  for(int it=1;it<=maxit;it++){
   if(sched=="l"){float v[256],r[256];for(int i=0;i<m;i++){int*c=&cn[i*dc];float*q=&R[i*dc];for(int j=0;j<dc;j++)v[j]=zs(sc(qm(app[c[j]]-q[j]),i*dc+j),i*dc+j);row(v,r);
      for(int j=0;j<dc;j++){float a=scms?qm(app[c[j]]-q[j])+r[j]:(am>0||mm<=0?app[c[j]]-q[j]+r[j]:v[j]+r[j]);if(am>0)a=a>am?am:a<-am?-am:a;app[c[j]]=a;q[j]=r[j];}}}
   else if(sched=="f"){for(int e=0;e<m*dc;e++)V[e]=zs(sc(qm(app[cn[e]]-R[e]),e),e);for(int i=0;i<m;i++)row(&V[i*dc],&R[i*dc]);
      for(int v=0;v<n;v++){float a=L[v];for(int k=0;k<dv;k++)a+=R[vn[v*dv+k]];app[v]=a;}}
   else {float r[256];for(int v=0;v<n;v++){float a=L[v],rr[16];for(int k=0;k<dv;k++){int e=vn[v*dv+k];row(&V[e/dc*dc],r);rr[k]=r[e%dc];a+=rr[k];}app[v]=a;for(int k=0;k<dv;k++)V[vn[v*dv+k]]=zs(qm(a-rr[k]),vn[v*dv+k]);}}
   hard();if(syn())return it;}
  return maxit;}
 bool xs(){bool ok=true;for(int i=0;i<m;i++){int q=0;for(int j=0;j<dc;j++)q^=hd[cn[i*dc+j]];s[i]=q;if(q)ok=false;}return ok;}
 int galb(){for(int v=0;v<n;v++)hd[v]=L[v]<0;for(int e=0;e<m*dc;e++)m1[e]=hd[cn[e]];vector<uint8_t> y(hd);
  for(int it=1;it<=maxit;it++){int b=it<=gbsw?dv-1:gbb;for(int i=0;i<m;i++){int q=0;for(int j=0;j<dc;j++)q^=m1[i*dc+j];for(int j=0;j<dc;j++)mc[i*dc+j]=q^m1[i*dc+j];}
   for(int v=0;v<n;v++){int c=0;for(int k=0;k<dv;k++)c+=mc[vn[v*dv+k]]!=y[v];for(int k=0;k<dv;k++){int e=vn[v*dv+k];int d=c-(mc[e]!=y[v]);m1[e]=y[v]^(d>=b);}hd[v]=y[v]^(c>=(dv+2)/2);}
   if(syn())return it;}return maxit;}
 int gdbf(Rng&r,const VF&w){vector<uint8_t> y(n);for(int v=0;v<n;v++){y[v]=hd[v]=L[v]<0;}fill(lst.begin(),lst.end(),255);int LR=rho.size();
  for(int it=0;it<maxit;it++){if(xs())return it;float mn=1e9;for(int v=0;v<n;v++){int c=0;for(int k=0;k<dv;k++)c+=s[vn[v*dv+k]/dc];float e=(hd[v]==y[v]?w[v]:-w[v])+dv-2*c;if(lst[v]<LR)e+=rho[lst[v]];E[v]=e;if(e<mn)mn=e;}
   mn+=delta_+1e-4;for(int v=0;v<n;v++){if(lst[v]<255)lst[v]++;if(E[v]<=mn&&(p_>=1||r.u()<p_)){hd[v]^=1;lst[v]=0;}}}
  xs();return maxit;}
 // bit-flip with fixed per-iteration count thresholds (no global max): thr list cycles
 int ngdbf(Rng&r,const VF&yy,float sg){VF q(n),th(n,ngth);vector<int> up(n,0);for(int v=0;v<n;v++)hd[v]=yy[v]<0;
  for(int it=0;it<maxit;it++){if(xs())return it;gauss(r,q,ngeta*sg,0);for(int v=0;v<n;v++){int c=0;for(int k=0;k<dv;k++)c+=s[vn[v*dv+k]/dc];float yv=max(-2.5f,min(2.5f,yy[v]));float e=(hd[v]?-yv:yv)+ngw*(dv-2*c)+q[v];if(e<th[v])hd[v]^=1;else th[v]*=nglam;if(it>=maxit-ngsm)up[v]+=hd[v]?-1:1;}}
  if(ngsm){if(xs())return maxit;for(int v=0;v<n;v++)hd[v]=up[v]<0||(up[v]==0&&yy[v]<0);}return maxit;}
};
int main(int c,char**v){for(int i=0;i<1025;i++)TB[i]=log1p(exp(-(i+.5)/64));for(int i=1;i<c;i++){string s=v[i];auto p=s.find('=');A[s.substr(0,p)]=s.substr(p+1);}
 dv=g("dv",4);nb=g("nb",36);Z=g("Z",256);n=nb*Z;m=dv*Z;dc=nb;code();
 alg=gs("alg","ms");sched=gs("sched","l");maxit=g("it",20);alpha_=g("a",1);beta_=g("b",0);scale=g("sc",1);mm=g("mm",0);am=g("am",0);onemin=g("one",0);d1=g("d1",1);scms=g("scms",0);rth=gl("rth","");rval=gl("rval","");
 p_=g("p",1);delta_=g("dl",0);rho=gl("rho","");gw=gl("w","1");gbb=g("gbb",2);gbsw=g("gbsw",0);ngw=g("ngw",.75);ngeta=g("eta",.8);ngth=g("th",-.7);nglam=g("lam",.99);ngsm=g("sm",0);
 int cb=g("cb",0),nt=g("nt",4);long ne=g("ne",60),mx=g("mx",60000);VF rb=gl("rber","0.006");
 for(float pr:rb){double sg=1/Qi(pr);int fl1=g("flip",0);if(fl1&&dc%2){puts("odd dc");return 1;}Ch ch=mk(cb,sg);VF lv;for(double l:ch.llr){double q=l*scale;if(mm>0||am>0)q=round(q);lv.push_back(q);}
  VF fl=gl("lv","");if(!fl.empty())lv=fl;
  atomic<long> F(0),X(0),I(0),B(0),U(0);vector<thread> T;for(int t=0;t<nt;t++)T.emplace_back([&,t]{Dec d;VF y(n),w(n,1);d.L.resize(n);Rng r{(uint64_t)(g("seed",7)*1000003+t*7919+(long)(pr*1e7)*104729ull)*0x9E3779B97F4A7C15ull};
   while(X<ne&&F<mx){gauss(r,y,sg,1);if(fl1)for(auto&q:y)q=-q;for(int i=0;i<n;i++){if(cb==0){double q=2*y[i]/sg/sg*scale;if(am>0||mm>0){q=round(q);if(mm>0){double lm=g("lm",mm);q=max(-lm,min(lm,q));}}d.L[i]=q;}
      else{double a=fabs(y[i]);int k=0;while(k<(int)ch.t.size()&&a>=ch.t[k])k++;d.L[i]=y[i]<0?-lv[k]:lv[k];w[i]=gw[min(k,(int)gw.size()-1)];}}
    int it=alg=="gb"?d.galb():alg=="gd"?d.gdbf(r,w):alg=="ng"?d.ngdbf(r,y,sg):d.mp();long e=0;for(int i=0;i<n;i++)e+=d.hd[i]^fl1;F++;I+=it;if(e){X++;B+=e;if(d.syn())U++;}}});
  for(auto&t:T)t.join();
  printf("%s rber=%.5f snr=%.2f mi=%.4f F=%ld X=%ld FER=%.2e BER=%.2e it=%.2f und=%ld\n",gs("tag","").c_str(),pr,10*log10(1/sg/sg),ch.mi,F.load(),X.load(),(double)X/F,(double)B/F/n,(double)I/F,U.load());fflush(stdout);}
}
