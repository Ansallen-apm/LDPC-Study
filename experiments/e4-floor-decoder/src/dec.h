// E4 decoder: E3's FastMS generalised. Multi-stage (restart from channel), per-iteration tables, amplitude switch inside a run.
// Spec grammar: stage[+stage...]; stage = phase[/phase...]; phase = key=val,...
//  first phase keys: a amplitude, w weak LLR (3-read; 0 = round like ldpcsim), lm LLR clip (0 = 2^(qm-1)-1), qm, qp, n scale numerator/16, o offset, i iterations,
//                    t=thr:thr.. r=rec:rec.. (non-uniform message LUT as --thr/--rec of ldpcsim; needs len(r)=len(t)+1)
//  later phases: @=k (active after k iterations of the stage), any of a,w,n,o,t,r
#pragma once
#include "mix.h"
struct Phase{int from=0,amp=7,weak=0,num=12,off=0;vector<int> thr,rec;V lev,rc;vector<int> llr;};
struct Stage{int qm=4,qp=6,iters=20,lm=0;vector<Phase> ph;};
struct Spec{string name,txt;vector<Stage> st;};
static vector<string> split(const string&s,char d){vector<string>o;stringstream ss(s);string t;while(getline(ss,t,d))o.push_back(t);return o;}
static vector<int> ints(const string&s){vector<int>o;for(auto&x:split(s,':'))o.push_back(stoi(x));return o;}
static Spec parseSpec(const string&name,const string&txt,const Chan&ch){Spec S;S.name=name;S.txt=txt;double big=0;for(double l:ch.llr)big=max(big,fabs(l));
  for(auto&ss:split(txt,'+')){Stage T;Phase P;bool first=true;for(auto&ps:split(ss,'/')){for(auto&kv:split(ps,',')){auto e=kv.find('=');string k=kv.substr(0,e),v=kv.substr(e+1);
        if(k=="a")P.amp=stoi(v);else if(k=="w")P.weak=stoi(v);else if(k=="n"){P.num=stoi(v);P.thr.clear();P.rec.clear();}else if(k=="o")P.off=stoi(v);else if(k=="t")P.thr=ints(v);else if(k=="r")P.rec=ints(v);
        else if(k=="@"&&!first)P.from=stoi(v);else if(first&&k=="qm")T.qm=stoi(v);else if(first&&k=="qp")T.qp=stoi(v);else if(first&&k=="i")T.iters=stoi(v);else if(first&&k=="lm")T.lm=stoi(v);else{fprintf(stderr,"bad spec %s: %s\n",name.c_str(),kv.c_str());exit(2);}}
      T.ph.push_back(P);first=false;}
    int Mx=(1<<(T.qm-1))-1,lm=T.lm?T.lm:Mx;if(Mx>15||T.qp>7||T.qp<4){fprintf(stderr,"width\n");exit(2);}
    for(auto&p:T.ph){alignas(64) u8 a[64],b[64];if(p.thr.size()&&(p.rec.size()!=p.thr.size()+1||(int)p.thr.size()>Mx)){fprintf(stderr,"thr/rec\n");exit(2);}
      for(int i=0;i<64;i++){int m=min(i,Mx);if(p.thr.size()){int l=0;for(int t:p.thr)l+=i>=t;a[i]=l;b[i]=i<(int)p.rec.size()?p.rec[i]:0;}else{a[i]=m;b[i]=max(0,((min(i,Mx)*p.num+8)>>4)-p.off);}}
      p.lev=_mm512_load_si512(a);p.rc=_mm512_load_si512(b);double sc=p.amp/big;for(double x:ch.llr){double l=x*sc;int v=lround(l);if(v==0)v=l>=0?1:-1;if(p.weak&&fabs(x)<.6*big)v=x>0?p.weak:-p.weak;p.llr.push_back(max(-lm,min(lm,v)));}}
    S.st.push_back(T);}
  return S;}
struct Out{int it;bool ok;int stages;}; // it = total iterations over all stages
struct Dec2:FastMS{ bool slow=getenv("SLOW")!=0; Dec2(const Code&c):FastMS(c,6,4,12,20){} vector<V> La,Lb;
  // fast path for Z=256: columns stay rotated in the alignment of the layer that wrote them, stored twice so that a rotated read is one unaligned load
  struct FE{int c,id,s0,s1,nx;}; /* nx: rotation used by the next reader, i.e. how much of the mirror it needs */vector<vector<FE>> fr;vector<int> last;vector<i8> LL;vector<u64> hr;
  void initFast(){last.assign(nb,0);vector<int> cur(nb,0);for(int pass=0;pass<2;pass++){if(!pass)fr.assign(mb,{});for(int r=0;r<mb;r++){int k=0;for(int i:c.row[r]){auto&e=c.e[i];int rel=(e.s-cur[e.c]+Z)%Z;if(!pass)fr[r].push_back({e.c,i,rel,0,256});else fr[r][k].s1=rel;cur[e.c]=e.s;k++;}}}last=cur;{vector<int> nx(nb,256);for(int pass=0;pass<2;pass++)for(int r=mb-1;r>=0;r--)for(auto&e:fr[r]){e.nx=nx[e.c];nx[e.c]=e.s1;}}A.resize(Q.size());LL.resize((size_t)nb*2*Z+64);hr.resize(nb*8);}
  bool syndR(){ // hard bits hr are column c rotated by last[c]
    for(int j=0;j<nb;j++){const i8*p=lp(j);for(int v=0;v<4;v++)hr[j*8+v]=hr[j*8+4+v]=_mm512_movepi8_mask(_mm512_loadu_si512(p+64*v));}
    for(int r=0;r<mb;r++){u64 s0=0,s1=0,s2=0,s3=0;for(int i:c.row[r]){auto&e=c.e[i];int q=(e.s-last[e.c]+Z)%Z,w=q>>6,b=q&63;const u64*h=&hr[e.c*8+w];if(b){s0^=h[0]>>b|h[1]<<(64-b);s1^=h[1]>>b|h[2]<<(64-b);s2^=h[2]>>b|h[3]<<(64-b);s3^=h[3]>>b|h[4]<<(64-b);}else{s0^=h[0];s1^=h[1];s2^=h[2];s3^=h[3];}}if(s0|s1|s2|s3)return false;}return true;}
  i8*lp(int j){return (i8*)(((uintptr_t)LL.data()+63)&~63ull)+(size_t)j*2*Z;}
  void unrot(){for(int j=0;j<nb;j++){int q=(Z-last[j])%Z;i8*p=lp(j);memcpy(p+256,p,256);for(int v=0;v<4;v++)L[j*4+v]=_mm512_loadu_si512(p+q+64*v);}hard();}
  Res goF(const Stage&T,Sampler&S){ if(fr.empty())initFast();const int P=(1<<(T.qp-1))-1;const V Pv=_mm512_set1_epi8(P),Nv=_mm512_set1_epi8(-P),zero=_mm512_setzero_si512();memset(R.data(),0,R.size()*64);hard();if(trace){trace->clear();trace->push_back(hd);}if(syndT<4>())return{0,true};
    for(int j=0;j<nb;j++){i8*p=lp(j);for(int v=0;v<4;v++){_mm512_store_si512(p+64*v,L[j*4+v]);_mm512_store_si512(p+256+64*v,L[j*4+v]);}}
    size_t pi=0;V lev=T.ph[0].lev,rc=T.ph[0].rc;i8*const lb=lp(0);
    for(int it=1;it<=T.iters;it++){ if(pi+1<T.ph.size()&&it>T.ph[pi+1].from){pi++;lev=T.ph[pi].lev;rc=T.ph[pi].rc;if(T.ph[pi].llr!=T.ph[pi-1].llr){La.resize(L.size());Lb.resize(L.size());load(S,T.ph[pi-1].llr,La);load(S,T.ph[pi].llr,Lb);unrot();
            for(size_t i=0;i<L.size();i++)L[i]=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,_mm512_add_epi8(L[i],_mm512_sub_epi8(Lb[i],La[i]))));
            alignas(64) i8 t[512];for(int j=0;j<nb;j++){memcpy(t,&L[j*4],256);memcpy(t+256,t,256);i8*p=lp(j);memcpy(p,t+last[j],256);memcpy(p+256,p,256);}}}
      for(int r=0;r<mb;r++){auto&row=fr[r];const int w=row.size();const bool f1=it==1; // an edge whose level equals m1 gets m2: ties give m1==m2, so no index is needed
        for(int v=0;v<4;v++){V m1=_mm512_set1_epi8(127),m2=m1,sg=zero;
          for(int k=0;k<w;k++){const FE&e=row[k];V q=_mm512_sub_epi8(_mm512_loadu_si512(lb+(size_t)e.c*512+(f1?e.s0:e.s1)+64*v),R[e.id*4+v]);q=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,q));Q[k*4+v]=q;V a=_mm512_permutexvar_epi8(_mm512_abs_epi8(q),lev);A[k*4+v]=a;sg=_mm512_xor_si512(sg,q);
            m2=_mm512_min_epi8(m2,_mm512_max_epi8(a,m1));m1=_mm512_min_epi8(m1,a);}
          M0[v]=m1;M1[v]=_mm512_permutexvar_epi8(m1,rc);M2[v]=_mm512_permutexvar_epi8(m2,rc);SG[v]=sg;}
        for(int k=0;k<w;k++){const FE&e=row[k];i8*l=lb+(size_t)e.c*512;const int nx=e.nx;
          for(int v=0;v<4;v++){V q=Q[k*4+v];V a=_mm512_mask_blend_epi8(_mm512_cmpeq_epi8_mask(A[k*4+v],M0[v]),M1[v],M2[v]);__mmask64 s=_mm512_movepi8_mask(_mm512_xor_si512(SG[v],q));a=_mm512_mask_sub_epi8(a,s,zero,a);R[e.id*4+v]=a;V o=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,_mm512_add_epi8(q,a)));_mm512_store_si512(l+64*v,o);if(64*v<nx)_mm512_store_si512(l+256+64*v,o);}}}
      bool ok=syndR();if(trace){unrot();trace->push_back(hd);}if(ok){unrot();return{it,true};}}
    unrot();return{T.iters,false};}
  vector<V> A;V M0[4],M1[4],M2[4],SG[4];
  void load(Sampler&S,const vector<int>&llr,vector<V>&D){V a=_mm512_set1_epi8(llr[S.f.good[0]]),b=_mm512_set1_epi8(llr[S.f.good[1]]);for(int i=0;i<S.NW;i++)D[i]=_mm512_mask_blend_epi8(S.x[i],a,b);i8*p=(i8*)D.data();for(auto&e:S.ev)p[e.first]=llr[e.second];}
  Res stage(const Stage&T,Sampler&S){load(S,T.ph[0].llr,L);return NV==4?(slow?go<4>(T,S):goF(T,S)):NV==4?go<4>(T,S):NV==1?go<1>(T,S):NV==2?go<2>(T,S):go<8>(T,S);}
  template<int NV> Res go(const Stage&T,Sampler&S){ const int P=(1<<(T.qp-1))-1;const V Pv=_mm512_set1_epi8(P),Nv=_mm512_set1_epi8(-P),zero=_mm512_setzero_si512(); memset(R.data(),0,R.size()*64);hard();if(trace){trace->clear();trace->push_back(hd);} if(syndT<NV>())return{0,true};
    size_t pi=0;V lev=T.ph[0].lev,rc=T.ph[0].rc;
    for(int it=1;it<=T.iters;it++){ if(pi+1<T.ph.size()&&it>T.ph[pi+1].from){pi++;lev=T.ph[pi].lev;rc=T.ph[pi].rc;if(T.ph[pi].llr!=T.ph[pi-1].llr){La.resize(L.size());Lb.resize(L.size());load(S,T.ph[pi-1].llr,La);load(S,T.ph[pi].llr,Lb);for(size_t i=0;i<L.size();i++)L[i]=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,_mm512_add_epi8(L[i],_mm512_sub_epi8(Lb[i],La[i]))));}}
      for(int r=0;r<mb;r++){auto&row=rows[r];int w=row.size(); V m1[NV],m2[NV],ix[NV];__mmask64 sg[NV];for(int v=0;v<NV;v++){m1[v]=m2[v]=_mm512_set1_epi8(127);ix[v]=zero;sg[v]=0;}
        for(int k=0;k<w;k++){const E&e=row[k];const V*l=&L[e.c*NV],*rr=&R[e.id*NV];V kv=_mm512_set1_epi8(k);
          for(int v=0;v<NV;v++){V q=_mm512_sub_epi8(rdt<NV>(l,e.h,e.l,v,idx),rr[v]);q=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,q));Q[k*NV+v]=q;V a=_mm512_permutexvar_epi8(_mm512_abs_epi8(q),lev);sg[v]^=_mm512_movepi8_mask(q);
            __mmask64 lt=_mm512_cmplt_epi8_mask(a,m1[v]);m2[v]=_mm512_mask_blend_epi8(lt,_mm512_min_epi8(a,m2[v]),m1[v]);m1[v]=_mm512_mask_blend_epi8(lt,m1[v],a);ix[v]=_mm512_mask_blend_epi8(lt,ix[v],kv);}}
        for(int v=0;v<NV;v++){m1[v]=_mm512_permutexvar_epi8(m1[v],rc);m2[v]=_mm512_permutexvar_epi8(m2[v],rc);}
        for(int k=0;k<w;k++){const E&e=row[k];V*l=&L[e.c*NV],*rr=&R[e.id*NV];V kv=_mm512_set1_epi8(k);V o[NV];
          for(int v=0;v<NV;v++){V q=Q[k*NV+v];V a=_mm512_mask_blend_epi8(_mm512_cmpeq_epi8_mask(ix[v],kv),m1[v],m2[v]);__mmask64 s=sg[v]^_mm512_movepi8_mask(q);a=_mm512_mask_sub_epi8(a,s,zero,a);rr[v]=a;o[v]=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,_mm512_add_epi8(q,a)));}
          for(int v=0;v<NV;v++)l[v]=rdt<NV>(o,e.rh,e.rl,v,idx);}}
      hard();if(trace)trace->push_back(hd);if(syndT<NV>())return{it,true};}
    return{T.iters,false};}
  Out decode(const Spec&s,Sampler&S,int from=0){Out o{0,false,0};for(size_t i=from;i<s.st.size();i++){Res r=stage(s.st[i],S);o.it+=r.it;o.stages++;if(r.ok){o.ok=true;break;}}return o;} };
// first iteration after which spec s may differ from base stage b (0 = different from the start; 1000 = identical first stage, differs only by retry)
static int sharedPrefix(const Stage&b,const Stage&s){auto eq=[](const Phase&x,const Phase&y){return !memcmp(&x.lev,&y.lev,64)&&!memcmp(&x.rc,&y.rc,64)&&x.llr==y.llr;};
  if(b.ph.size()!=1||b.qp!=s.qp||!eq(b.ph[0],s.ph[0]))return 0;int k=1000;if(b.iters!=s.iters)k=min(b.iters,s.iters);if(s.ph.size()>1)k=min(k,s.ph[1].from);return k;}
