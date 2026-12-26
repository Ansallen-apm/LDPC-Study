// Isolated K2,3 model: 5 VNs all received wrong at full amplitude, every other VN correct and saturated, noise-free, layered NMS.
// Returns true if the decoder never corrects it. Depends only on the block-row ORDER of the checks and on the decoder numbers.
#pragma once
#include <cstdlib>
#include <cstring>
#include <algorithm>
struct Dec{int amp=7,num=12,qp=6,qm=4,iters=20;double w=1;};
struct Ev{int r;signed char a,b;}; // block row, VN a, VN b (b<0: check whose other VNs are all correct)
inline bool stuck(const Dec&d,Ev*e,int n,int nv){
  const int P=(1<<(d.qp-1))-1,M=(1<<(d.qm-1))-1;
  for(int i=1;i<n;i++){Ev x=e[i];int k=i;while(k&&e[k-1].r>x.r){e[k]=e[k-1];k--;}e[k]=x;}
  auto sc=[&](int m){m=m<0?-m:m;return ((m<M?m:M)*d.num+8)>>4;};auto sat=[&](int x){return x>P?P:x<-P?-P:x;};
  int L[8],Ra[32]={0},Rb[32]={0};for(int i=0;i<nv;i++)L[i]=-std::min(d.amp,M);
  for(int it=0;it<d.iters;it++){int ch=0;const int E=sc(it?M:d.amp);
    for(int k=0;k<n;k++){int a=e[k].a,b=e[k].b;if(b<0){int q=sat(L[a]-Ra[k]);Ra[k]=E;int l=sat(q+E);ch|=l^L[a];L[a]=l;}
      else{int q=sat(L[a]-Ra[k]),p=sat(L[b]-Rb[k]);int cap=it?M:d.amp;int ma=std::min(sc(p),sc(cap)),mb=std::min(sc(q),sc(cap));if(p<0)ma=-ma;if(q<0)mb=-mb;Ra[k]=ma;Rb[k]=mb;int l=sat(q+ma),m=sat(p+mb);ch|=(l^L[a])|(m^L[b]);L[a]=l;L[b]=m;}}
    bool ok=true;for(int i=0;i<nv;i++)ok&=L[i]>=0;if(ok)return false;if(!ch&&it>1)return true;}
  return true;}
