// Fast bit-true layered NMS (int8, AVX-512 VBMI) for Z = 64*NV, plus sampling helpers. Must equal struct MS of ldpcsim.cpp.
#pragma once
#define main ldpcsim_main
#include "ldpcsim_copy.cpp"
#undef main
#include <immintrin.h>
#include <set>
#include <unordered_map>
#include <unordered_set>
#include <chrono>
typedef __m512i V;
struct Xo{ u64 s[4]; Xo(u64 a,u64 b=0){Rng r(a*0x9E3779B97F4A7C15ull^(b+0x1234567)*0xD1342543DE82EF95ull);for(int i=0;i<4;i++)s[i]=r.next();}
  static u64 rl(u64 x,int k){return x<<k|x>>(64-k);} u64 next(){u64 r=rl(s[0]+s[3],23)+s[0],t=s[1]<<17;s[2]^=s[0];s[3]^=s[1];s[1]^=s[2];s[0]^=s[3];s[2]^=t;s[3]=rl(s[3],45);return r;}
  double u(){return ((next()>>11)+.5)*0x1p-53;} };
struct FastMS{ const Code&c;int Z,NV,nb,mb,P,Mx,iters; struct E{int c;int h,l,rh,rl;int id;}; vector<vector<E>> rows; vector<V> L,R,Q; V tab,idx[64]; vector<u64> hd; vector<vector<u64>>*trace=nullptr;
  FastMS(const Code&c,int qp,int qm,int num,int iters):c(c),Z(c.Z),NV(c.Z/64),nb(c.nb),mb(c.mb),iters(iters){ if(Z%64||(Z&(Z-1))){fprintf(stderr,"Z must be multiple of 64\n");exit(1);}
    P=(1<<(qp-1))-1;Mx=(1<<(qm-1))-1; if(Mx>15||P>63)exit(1); alignas(64) u8 t[64];for(int i=0;i<64;i++)t[i]=((i&15)*num+8)>>4;tab=_mm512_load_si512(t);
    for(int l=0;l<64;l++){for(int i=0;i<64;i++)t[i]=l+i;idx[l]=_mm512_load_si512(t);}
    rows.resize(mb);for(int r=0;r<mb;r++)for(int i:c.row[r]){int s=c.e[i].s,q=(Z-s)%Z;rows[r].push_back({c.e[i].c,s/64,s%64,q/64,q%64,i});}
    size_t m=0;for(auto&r:rows)m=max(m,r.size());L.resize(nb*NV);R.resize(c.e.size()*NV);Q.resize(m*NV);hd.resize(nb*NV);}
  template<int NV> static inline V rdt(const V*a,int h,int l,int v,const V*idx){if(NV==1)return _mm512_permutexvar_epi8(idx[l],a[0]);int a0=v+h;if(a0>=NV)a0-=NV;int a1=a0+1;if(a1>=NV)a1=0;return _mm512_permutex2var_epi8(a[a0],idx[l],a[a1]);}
  inline V rd(const V*a,int h,int l,int v)const{int a0=v+h;if(a0>=NV)a0-=NV;int a1=a0+1;if(a1>=NV)a1=0;return _mm512_permutex2var_epi8(a[a0],idx[l],a[a1]);}
  void hard(){for(int i=0;i<nb*NV;i++)hd[i]=_mm512_movepi8_mask(L[i]);}
  bool synd(){for(int r=0;r<mb;r++)for(int v=0;v<NV;v++){u64 s=0;for(auto&e:rows[r]){const u64*h=&hd[e.c*NV];int a0=v+e.h;if(a0>=NV)a0-=NV;int a1=a0+1;if(a1>=NV)a1=0;s^=e.l?(h[a0]>>e.l|h[a1]<<(64-e.l)):h[a0];}if(s)return false;}return true;}
  // L preset with channel values
  Res run(){return NV==1?runT<1>():NV==4?runT<4>():NV==2?runT<2>():runT<8>();}
  template<int NV> bool syndT(){for(int r=0;r<mb;r++){u64 s[NV]={0};for(auto&e:rows[r]){const u64*h=&hd[e.c*NV];if(NV==1)s[0]^=h[0]>>e.l|h[0]<<(-e.l&63);else for(int v=0;v<NV;v++){int a0=v+e.h;if(a0>=NV)a0-=NV;int a1=a0+1;if(a1>=NV)a1=0;s[v]^=e.l?(h[a0]>>e.l|h[a1]<<(64-e.l)):h[a0];}}u64 o=0;for(int v=0;v<NV;v++)o|=s[v];if(o)return false;}return true;}
  template<int NV> Res runT(){ const V Pv=_mm512_set1_epi8(P),Nv=_mm512_set1_epi8(-P),Mv=_mm512_set1_epi8(Mx),zero=_mm512_setzero_si512(); memset(R.data(),0,R.size()*64);hard();if(trace){trace->clear();trace->push_back(hd);} if(syndT<NV>())return{0,true};
    for(int it=1;it<=iters;it++){ for(int r=0;r<mb;r++){auto&row=rows[r];int w=row.size(); V m1[NV],m2[NV],ix[NV];__mmask64 sg[NV];for(int v=0;v<NV;v++){m1[v]=m2[v]=_mm512_set1_epi8(127);ix[v]=zero;sg[v]=0;}
        for(int k=0;k<w;k++){const E&e=row[k];const V*l=&L[e.c*NV],*rr=&R[e.id*NV];V kv=_mm512_set1_epi8(k);
          for(int v=0;v<NV;v++){V q=_mm512_sub_epi8(rdt<NV>(l,e.h,e.l,v,idx),rr[v]);q=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,q));Q[k*NV+v]=q;V a=_mm512_min_epi8(Mv,_mm512_abs_epi8(q));sg[v]^=_mm512_movepi8_mask(q);
            __mmask64 lt=_mm512_cmplt_epi8_mask(a,m1[v]);m2[v]=_mm512_mask_blend_epi8(lt,_mm512_min_epi8(a,m2[v]),m1[v]);m1[v]=_mm512_mask_blend_epi8(lt,m1[v],a);ix[v]=_mm512_mask_blend_epi8(lt,ix[v],kv);}}
        for(int v=0;v<NV;v++){m1[v]=_mm512_permutexvar_epi8(m1[v],tab);m2[v]=_mm512_permutexvar_epi8(m2[v],tab);}
        for(int k=0;k<w;k++){const E&e=row[k];V*l=&L[e.c*NV],*rr=&R[e.id*NV];V kv=_mm512_set1_epi8(k);V o[NV];
          for(int v=0;v<NV;v++){V q=Q[k*NV+v];V a=_mm512_mask_blend_epi8(_mm512_cmpeq_epi8_mask(ix[v],kv),m1[v],m2[v]);__mmask64 s=sg[v]^_mm512_movepi8_mask(q);a=_mm512_mask_sub_epi8(a,s,zero,a);rr[v]=a;o[v]=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,_mm512_add_epi8(q,a)));}
          for(int v=0;v<NV;v++)l[v]=rdt<NV>(o,e.rh,e.rl,v,idx);}}
      hard();if(trace)trace->push_back(hd);if(syndT<NV>())return{it,true};}
    return{iters,false};} };
// frozen channel: symbols; "good" symbol for x = strongest correct one
struct FChan{ Chan ch;int q;vector<int> llr;int good[2];double pg[2];
  FChan(const Chan&c,int amp,int Mx):ch(c),q(c.q){double big=0;for(double l:c.llr)big=max(big,fabs(l));double sc=amp/big;for(double x:c.llr){double l=x*sc;int v=lround(l);if(v==0)v=l>=0?1:-1;v=max(-Mx,min(Mx,v));llr.push_back(v);}
    good[0]=max_element(c.llr.begin(),c.llr.end())-c.llr.begin();good[1]=min_element(c.llr.begin(),c.llr.end())-c.llr.begin();for(int x=0;x<2;x++)pg[x]=c.P[x][good[x]];}};
struct Geo{ double lg;vector<int> t;Geo(double p){lg=log1p(-p);t.resize(4097);for(int i=0;i<4096;i++){double a=i?floor(log(i/4096.)/lg):1e9,b=floor(log((i+1)/4096.)/lg);t[i]=a==b?(int)a:-1;}}
  int draw(Xo&g){u64 r=g.next();int k=r>>52;if(t[k]>=0)return t[k];double u=((r>>11)+.5)*0x1p-53;double v=log(u)/lg;return v>1e8?100000000:(int)v;}};
struct Sampler{ const Code&c;const FChan&f;int NW;vector<vector<u64>> pool;vector<u64> x;double pm;Geo geo; vector<pair<int,u8>> ev; // ev: (bit, symbol) for every non-good symbol
  Sampler(const Code&c,const FChan&f):c(c),f(f),NW(c.N/64),x(c.N/64),pm(1-min(f.pg[0],f.pg[1])),geo(pm){for(auto&cw:c.pool){vector<u64>w(NW);for(int i=0;i<c.N;i++)w[i/64]|=(u64)cw[i]<<(i%64);pool.push_back(w);}}
  int bit(int i)const{return x[i>>6]>>(i&63)&1;}
  void word(Xo&g){u64 r=g.next();const u64*a=pool[r&63].data(),*b=pool[r>>6&63].data(),*d=pool[r>>12&63].data();for(int i=0;i<NW;i++)x[i]=a[i]^b[i]^d[i];}
  int badsym(int xb,Xo&g){ if(f.q==2)return 1-f.good[xb];double u=g.u()*(1-f.pg[xb]);int last=-1;for(int s=0;s<f.q;s++)if(s!=f.good[xb]){last=s;u-=f.ch.P[xb][s];if(u<0)return s;}return last;}
  void noise(Xo&g){ev.clear();long i=geo.draw(g);while(i<c.N){int xb=bit(i);if(pm-(1-f.pg[xb])<1e-15||g.u()*pm<1-f.pg[xb])ev.push_back({(int)i,(u8)badsym(xb,g)});i+=1+geo.draw(g);}}
  void loadL(FastMS&d){V a=_mm512_set1_epi8(f.llr[f.good[0]]),b=_mm512_set1_epi8(f.llr[f.good[1]]);for(int i=0;i<NW;i++)d.L[i]=_mm512_mask_blend_epi8(x[i],a,b);i8*L=(i8*)d.L.data();for(auto&e:ev)L[e.first]=f.llr[e.second];}
  bool wrong(FastMS&d){u64 o=0;for(int i=0;i<NW;i++)o|=d.hd[i]^x[i];return o;}
  int herr(){int n=0;for(auto&e:ev)n+=(f.llr[e.second]<0)!=bit(e.first);return n;} };
