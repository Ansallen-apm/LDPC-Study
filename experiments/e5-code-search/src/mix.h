// Mixture proposal f* = a0 f + sum_T alpha_T mean_{64 or Z shifts} f_{T,shift}.  Exact balance-heuristic weights f/f*, so overlapping sets are not double counted.
#pragma once
#include <array>
#include "fast.h"
struct Mix{ const Code&c;const FChan&f;int Z;struct T{vector<int> b;int a,bv;double w,base;double thr=0;};vector<T> t;double a0;double rho;vector<double> cum;
  double g[2][16],lam[2][16];static const int BL=512;vector<vector<vector<array<int,2>>>> inc;/*block of sets, col -> (set,z); blocks keep acc in cache*/ vector<float> acc;vector<int> touched;double B=0; vector<vector<int>> vc;vector<u8> par;
  // shares = in-set proposal probability of (weak correct, weak wrong, strong wrong) for 4-symbol channels; q for BSC
  Mix(const Code&c,const FChan&f,const string&file,double a0,vector<double> sh,double umix):c(c),f(f),Z(c.Z),a0(a0),vc(c.N),par(c.M){
    for(auto&e:c.e)for(int z=0;z<Z;z++)vc[e.c*Z+(z+e.s)%Z].push_back(e.r*Z+z);
    double tot=0;for(double s:sh)tot+=s;double pb=(f.pg[0]+f.pg[1])/2;rho=(1-tot)/pb;
    for(int x=0;x<2;x++){double rest=1-rho*f.pg[x],nb=0;vector<double> w(f.q,0);if(f.q==2)w[1-f.good[x]]=1;else if(f.q==4){int o[4]={f.good[x],x?2:1,x?1:2,f.good[1-x]};/*strong0 weak0 weak1 strong1*/for(int k=1;k<4;k++)w[o[k]]=sh[k-1];}else{fprintf(stderr,"q\n");exit(1);}
      for(double v:w)nb+=v;for(int s=0;s<f.q;s++){g[x][s]=s==f.good[x]?rho*f.pg[x]:rest*w[s]/nb;lam[x][s]=g[x][s]/f.ch.P[x][s];}}
    FILE*p=fopen(file.c_str(),"r");if(!p){perror(file.c_str());exit(1);}char*ln=0;size_t cap=0;while(getline(&ln,&cap,p)>0){stringstream s(ln);T x;s>>x.a>>x.bv;for(int i=0;i<x.a;i++){int v;s>>v;x.b.push_back(v);}if(!(s>>x.w))x.w=1;t.push_back(x);}fclose(p);
    double W=0;for(auto&x:t)W+=x.w;for(auto&x:t)x.w=(1-a0)*((1-umix)*x.w/W+umix/t.size());double u=0;inc.assign(t.size()/BL+1,vector<vector<array<int,2>>>(c.nb));acc.assign(BL*Z,1.f);
    for(size_t i=0;i<t.size();i++){u+=t[i].w;cum.push_back(u);t[i].base=pow(rho,t[i].a);B+=t[i].w*t[i].base;for(int b:t[i].b)inc[i/BL][b/Z].push_back({(int)i,b%Z});}}
  int pick(double u){return min((size_t)(lower_bound(cum.begin(),cum.end(),u)-cum.begin()),t.size()-1);}
  // replace the symbols on instance (i,shift) by draws from g; returns log likelihood ratio g/f over the set
  double bias(Sampler&S,Xo&r,int i,int sh){auto&b=t[i].b;static vector<int> pos;pos.clear();for(int v:b)pos.push_back(v/Z*Z+(v+sh)%Z);size_t k=0;for(auto&e:S.ev)if(find(pos.begin(),pos.end(),e.first)==pos.end())S.ev[k++]=e;S.ev.resize(k);double l=0;
    for(int v:pos){int x=S.bit(v);double u=r.u();int s=0;while(s<f.q-1&&(u-=g[x][s])>=0)s++;l+=log(lam[x][s]);if(s!=f.good[x])S.ev.push_back({v,(u8)s});}return l;}
  vector<double> wb; // alpha*base/Z
  double weight(const Sampler&S){const int Zm=Z-1,sh=__builtin_ctz(Z);if(wb.empty()){wb.resize(t.size());for(size_t i=0;i<t.size();i++)wb[i]=t[i].w*t[i].base/Z;touched.resize(BL*Z);}double s=a0+B;struct E{int c,z;float m;};static vector<E> ev;ev.clear();for(auto&e:S.ev)ev.push_back({e.first>>sh,e.first&Zm,(float)(lam[S.bit(e.first)][e.second]/rho)});
    float*A=acc.data();int*tp=touched.data();int b0=-BL;for(auto&I:inc){int n=0;b0+=BL;for(auto&e:ev)for(auto&q:I[e.c]){int k=((q[0]-b0)<<sh)+((e.z-q[1])&Zm);float a=A[k];tp[n]=k;n+=a==1.f;A[k]=a*e.m;}
      for(int j=0;j<n;j++){int k=tp[j];s+=wb[b0+(k>>sh)]*(A[k]-1.);A[k]=1.f;}}return 1/s;}
  int odd(const vector<int>&b){int n=0;for(int v:b)for(int k:vc[v])par[k]^=1;for(int v:b)for(int k:vc[v]){n+=par[k];par[k]=0;}return n;} };
