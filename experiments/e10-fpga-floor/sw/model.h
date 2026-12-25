// Software model of the E10 test core: generator (bit-exact) and u8 decoder with the stop rule of the RTL. Original work of this study.
// Fast decoder: AVX-512 (VBMI), derived from Dec2::goF of experiments/e4-floor-decoder / e9a-dse-code (dec.h). The scalar MsRef of E9b is the reference.
#pragma once
#include "refmodel.h"
#include <immintrin.h>
#include <algorithm>
#include <map>
#include <thread>
#include <atomic>
typedef __m512i V;
struct Speck{uint32_t rk[27];static uint32_t ror(uint32_t x,int r){return x>>r|x<<(32-r);}static uint32_t rol(uint32_t x,int r){return x<<r|x>>(32-r);}
  void init(const uint32_t k[4]){uint32_t a=k[0],l[29];l[0]=k[1];l[1]=k[2];l[2]=k[3];for(int i=0;i<27;i++){rk[i]=a;l[i+3>28?28:i+3]=0;uint32_t n=(a+ror(l[i],8))^i;if(i+3<29)l[i+3]=n;a=rol(a,3)^n;}}
  u64 enc(u64 b)const{uint32_t x=b>>32,y=b;for(int i=0;i<27;i++){x=(ror(x,8)+y)^rk[i];y=rol(y,3)^x;}return (u64)x<<32|y;}};
struct RunCfg{uint32_t key[4]={0,0,0,0};double p=0;uint32_t Q[257],twc=0,twe=0;int lst=7,lwk=2,maxit=20;
  static uint32_t q32(long double x){long double v=roundl(x*4294967296.0L);return v>4294967295.0L?4294967295u:(uint32_t)v;}
  void setp(double pe,double pwc=0,double pwe=0){p=pe;for(int k=0;k<=256;k++)Q[k]=q32(powl(1.0L-(long double)pe,k));twc=q32((long double)pwc/pe);twe=q32((long double)(pwc+pwe)/pe);if(pwc+pwe==0)twc=twe=0;}
  // key from a run seed: four words of SplitMix64; the 128-bit key itself is what the run log must record
  void seed(u64 s){Rng r(s^0x4531300000000000ull);u64 a=r.next(),b=r.next();key[0]=a;key[1]=a>>32;key[2]=b;key[3]=b>>32;}};
struct Rec{u64 fr;int slots,res,w;bool ok;bool operator==(const Rec&o)const{return fr==o.fr&&slots==o.slots&&res==o.res&&w==o.w&&ok==o.ok;}};
static u64 sigmix(const Rec&r){u64 s=((u64)(uint16_t)r.res<<48|(r.fr&0xffff)<<32|(u64)(uint16_t)r.w<<16|(uint16_t)r.slots)^(((r.fr>>16)&0x7fffffff)<<16|(u64)r.ok);s^=s<<13;s^=s>>7;s^=s<<17;return s;}
struct Gen10{const Code&c;int NL,SEG;vector<vector<int>> bank;vector<vector<u64>> cw;vector<vector<int>> seq;Speck sp;RunCfg g;
  vector<u64> e,w,x;int weight;long draws;
  Gen10(const Code&c,const char*banks,const char*cwf,int SEG=4):c(c),SEG(SEG),e(c.N/64),w(c.N/64),x(c.N/64){FILE*f=fopen(banks,"r");int cd;if(!f||fscanf(f,"%d %d",&NL,&cd)!=2){perror(banks);exit(1);}bank.assign(NL,vector<int>(4,-1));for(auto&b:bank)for(int i=0;i<cd;i++)if(fscanf(f,"%d",&b[i])!=1)exit(1);fclose(f);
    f=fopen(cwf,"r");if(!f){perror(cwf);exit(1);}vector<char> ln(c.N/4+8);for(int k=0;k<16;k++){if(!fgets(ln.data(),ln.size(),f))exit(1);vector<u64> v(c.N/64);for(int i=0;i<c.N/4;i++){int d=ln[i]<='9'?ln[i]-'0':ln[i]-'a'+10;for(int j=0;j<4;j++)v[i/16]|=(u64)(d>>(3-j)&1)<<(i%16*4+j);}cw.push_back(v);}fclose(f);
    seq.resize(SEG);for(int s=0;s<SEG;s++)for(int q=0;q<4;q++)for(int k=s;k<NL;k+=SEG)seq[s].push_back(bank[k][q]);}
  void cfg(const RunCfg&r){g=r;sp.init(r.key);}
  int gap(uint32_t u)const{if(u<g.Q[256])return 256;int a=0;for(int b=128;b;b>>=1)if(u<g.Q[a+b])a+=b;return a;} // 256: no event
  void frame(u64 fr){fill(e.begin(),e.end(),0);fill(w.begin(),w.end(),0);weight=0;draws=0;const auto&A=cw[fr&7],&B=cw[8+(fr>>3&7)];for(size_t i=0;i<x.size();i++)x[i]=A[i]^B[i];
    for(int s=0;s<SEG;s++){long n=seq[s].size()*256,pos=0;u64 base=(fr<<17)|(u64)s<<14;for(int d=0;pos<n;d++){u64 r=sp.enc(base|(d&16383));draws++;int k=gap(r>>32);if(k==256){pos+=256;continue;}pos+=k;if(pos>=n)break;
        uint32_t v=r;int col=seq[s][pos>>8];if(col>=0){int i=col*256+(pos&255);bool wc=v<g.twc,wk=v<g.twe;if(!wc)e[i>>6]|=1ull<<(i&63),weight++;if(wk)w[i>>6]|=1ull<<(i&63);}pos++;}}}
};
struct FDec{const Code&c;struct E{int c,s,id;};vector<vector<E>> rows;vector<V> R,Q,A;vector<int8_t> LL;vector<int> rot;V lev,rc;int8_t*lb;int nb,mb;vector<u64> hd;int minres,minit;vector<u64> minhd; // minimum residual over the last 10 iterations
  FDec(const Code&c):c(c),rows(c.mb),R(c.e.size()*4),Q(64*4),A(64*4),LL((size_t)c.nb*512+128),rot(c.nb),nb(c.nb),mb(c.mb),hd(c.N/64){if(c.Z!=256)exit(3);for(int r=0;r<mb;r++)for(int i:c.row[r])rows[r].push_back({c.e[i].c,c.e[i].s,i});lb=(int8_t*)(((uintptr_t)LL.data()+63)&~63ull);
    alignas(64) u8 a[64],b[64];const int T[7]={1,3,4,5,6,7,11},C[8]={0,1,2,3,3,4,5,8};for(int i=0;i<64;i++){int l=0;for(int t:T)l+=i>=t;a[i]=l;b[i]=i<8?C[i]:0;}lev=_mm512_load_si512(a);rc=_mm512_load_si512(b);}
  void hard(){for(int j=0;j<nb;j++){int q=(256-rot[j])&255;int8_t*p=lb+(size_t)j*512;for(int v=0;v<4;v++)hd[j*4+v]=_mm512_movepi8_mask(_mm512_loadu_si512(p+q+64*v));}}
  void load(const Gen10&g){for(int i=0;i<nb*4;i++){u64 y=g.x[i]^g.e[i];V m=_mm512_mask_blend_epi8(g.w[i],_mm512_set1_epi8(g.g.lst),_mm512_set1_epi8(g.g.lwk));m=_mm512_mask_sub_epi8(m,y,_mm512_setzero_si512(),m);int8_t*p=lb+(size_t)(i>>2)*512+(i&3)*64;_mm512_store_si512(p,m);_mm512_store_si512(p+256,m);}fill(rot.begin(),rot.end(),0);memset(R.data(),0,R.size()*64);}
  bool layer(int r){const V Pv=_mm512_set1_epi8(31),Nv=_mm512_set1_epi8(-31),zero=_mm512_setzero_si512();auto&row=rows[r];const int w=row.size();const int8_t*in[64];__mmask64 bad=0;V M0[4],M1[4],M2[4],SG[4];static thread_local V L0[64*4];
    for(int k=0;k<w;k++)in[k]=lb+(size_t)row[k].c*512+((row[k].s-rot[row[k].c])&255);
    for(int v=0;v<4;v++){V m1=_mm512_set1_epi8(127),m2=m1,sg=zero,par=zero;for(int k=0;k<w;k++){V l=_mm512_loadu_si512(in[k]+64*v);L0[k*4+v]=l;par=_mm512_xor_si512(par,l);V q=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,_mm512_sub_epi8(l,R[row[k].id*4+v])));Q[k*4+v]=q;V a=_mm512_permutexvar_epi8(_mm512_abs_epi8(q),lev);A[k*4+v]=a;sg=_mm512_xor_si512(sg,q);m2=_mm512_min_epi8(m2,_mm512_max_epi8(a,m1));m1=_mm512_min_epi8(m1,a);}
      bad|=_mm512_movepi8_mask(par);M0[v]=m1;M1[v]=_mm512_permutexvar_epi8(m1,rc);M2[v]=_mm512_permutexvar_epi8(m2,rc);SG[v]=sg;}
    for(int k=0;k<w;k++){int8_t*l=lb+(size_t)row[k].c*512;for(int v=0;v<4;v++){V q=Q[k*4+v];V a=_mm512_mask_blend_epi8(_mm512_cmpeq_epi8_mask(A[k*4+v],M0[v]),M1[v],M2[v]);__mmask64 s=_mm512_movepi8_mask(_mm512_xor_si512(SG[v],q));a=_mm512_mask_sub_epi8(a,s,zero,a);R[row[k].id*4+v]=a;V o=_mm512_max_epi8(Nv,_mm512_min_epi8(Pv,_mm512_add_epi8(q,a)));bad|=_mm512_movepi8_mask(_mm512_xor_si512(o,L0[k*4+v]));_mm512_store_si512(l+64*v,o);_mm512_store_si512(l+256+64*v,o);}rot[row[k].c]=row[k].s;}
    return !bad;}
  int resid(const Gen10&g){hard();int n=0;for(size_t i=0;i<hd.size();i++)n+=__builtin_popcountll(hd[i]^g.x[i]);return n;}
  Rec run(const Gen10&g,u64 fr,int maxit){load(g);int cl=0,n=0;Rec r{fr,0,0,g.weight,false};for(int it=0;it<maxit&&!r.ok;it++)for(int s=0;s<mb;s++){n++;cl=layer(s)?cl+1:0;if(cl>=mb){r.ok=true;break;}}r.slots=n;r.res=resid(g);return r;}
  bool synd(){for(int r=0;r<mb;r++){u64 s[4]={0,0,0,0};for(auto&e:rows[r]){const u64*h=&hd[e.c*4];int q=e.s>>6,b=e.s&63;for(int v=0;v<4;v++)s[v]^=b?h[(v+q)&3]>>b|h[(v+q+1)&3]<<(64-b):h[(v+q)&3];}if(s[0]|s[1]|s[2]|s[3])return false;}return true;}
  // rule of sim/ldpcsim: stop when the syndrome is zero at the end of an iteration. Returns iterations (0 = channel word was a codeword), -1 = failed
  int runsim(const Gen10&g,int maxit){load(g);hard();if(synd())return 0;minres=1<<30;for(int it=1;it<=maxit;it++){for(int s=0;s<mb;s++)layer(s);int n=resid(g);if(it>maxit-10&&n<=minres)minres=n,minit=it,minhd=hd;if(synd())return it;}return -1;}
};
static string codefile(const char*n,const char*root){string s(n);return s=="P20"?string(root)+"/experiments/e9b-dse-hw/codes/P20.txt":string(root)+"/sim/codes/"+s+".txt";}
