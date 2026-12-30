// System bench of ldpc_dec against the reference models: every delivered frame is compared bit by bit (hard decisions, status, source, iterations or layers), random
// initial register values, random gaps, back-pressure, aborts and resets. Args: code pool lut rber seed frames mode
// mode: t = saturated throughput, r = random traffic, a = random traffic with aborts, x = random traffic with resets in the middle. Frames alternate over the channels.
#include "Vldpc_dec.h"
#include "verilated.h"
#include "refmodel.h"
#include <deque>
#include <map>
#include <random>
#include <memory>
int main(int ac,char**av){ if(ac<8)return 2; u64 seed=atoll(av[5]); Verilated::randReset(2);Verilated::randSeed(seed&0x7fffffff); std::mt19937 g(seed); auto rn=[&](int n){return (int)(g()%n);};
  Code c;c.load(av[1],0);c.loadpool(av[2]);double p=atof(av[4]);long F=atol(av[6]);char mode=av[7][0];BfRef r(c,av[3],8,2);const int NC=NCH,W=2048,B=19;bool lat=false;
  Vldpc_dec t;long cyc=0;auto put=[&](auto&w,long b,unsigned v){auto&x=w[b/32];x=(x&~(1u<<(b%32)))|((v&1)<<(b%32));};
  auto g8=[](auto&x,int i){return (int)(((const uint8_t*)&x)[i]);};auto s8=[](auto&x,int i,int v){((uint8_t*)&x)[i]=v;};auto g16=[](auto&x,int i){const uint8_t*q=(const uint8_t*)&x;return q[2*i]|q[2*i+1]<<8;};
  struct Fr{vector<u8> s;const vector<u8>*x;bool dir;int ch;long t0,tl;bool ab=false;};map<int,shared_ptr<Fr>> fly;shared_ptr<Fr> cur[NC];int ctag[NC],bt[NC];int rb[NC];vector<u8> rx[NC];
  long sent=0,recv=0,bad=0,cl2=0,ms=0,msbad=0,ferr=0,und=0,hits=0,miss=0,nab=0,lost=0,proto=0,resets=0,sumlat=0,maxlat=0,drop=0;long tfirst=-1,tlast=0,nmeas=0;int warm=mode=='t'?3*NENG:0;
  auto edge=[&]{t.clk=0;t.eval();t.clk=1;t.eval();cyc++;};
  auto clear=[&]{fly.clear();for(int i=0;i<NC;i++){cur[i]=nullptr;bt[i]=rb[i]=0;rx[i].assign(c.N,0);}};clear();
  t.s_v=0;t.m_r=0;t.ab_v=0;t.cfg_we=0;t.cfg_a=16;t.rst_n=1;t.clk=0;t.eval();t.rst_n=0;t.eval();if(t.s_r||t.m_v)proto++;edge();t.rst_n=1;long next=0;int tagc=rn(256);int abt=-1,abw=0;long rp=NENG>1?500:3000,nxrst=mode=='x'?300+rn(rp):-1;long idlec=0;long stall=0;
  for(int i=0;i<8;i++)edge();auto rdc=[&](int a){t.cfg_a=a;edge();return (unsigned)t.cfg_q;};
  {unsigned v[12]={0};for(int l=0;l<5;l++)for(int e=0;e<20;e++){int b=l*40+e*2;v[b/32]|=(unsigned)r.lut[l][e]<<(b%32);}{u64 h=0;for(int i=0;i<3;i++)h|=(u64)r.thr[i]<<(13*i);v[8]=h;v[9]=h>>32;}v[10]=r.kick|r.kper<<8|20<<16;v[11]=400|1<<16; for(int a:{0,1,2,3,4,5,6,8,9,10,11}){if(mode=='r'){t.cfg_a=a;t.cfg_d=~v[a];t.cfg_we=1;edge();t.cfg_d=v[a];edge();t.cfg_we=0;}unsigned q=rdc(a);if(q!=v[a]){proto++;printf("cfg %d: %08x expected %08x\n",a,q,v[a]);}}}
  stall=cyc;while(recv+hits+lost<F){
    if(nxrst>=0&&cyc>=nxrst&&next<F){t.s_v=0;t.m_r=0;t.cfg_we=1;for(int a:{0,3,8,10,11}){t.cfg_a=a;t.cfg_d=g();edge();}t.cfg_we=0; /* must be undone by the reset */ t.rst_n=0;t.eval();if(t.s_r||t.m_v)proto++;t.s_v=0;t.ab_v=0;abw=0;int n=rn(4);for(int i=0;i<n;i++)edge();lost+=fly.size();for(int i=0;i<NC;i++)if(cur[i]&&!bt[i])lost++;clear();t.rst_n=1;t.eval();resets++;nxrst=cyc+300+rn(rp);if(n==0){t.clk=0;t.eval();}}
    // drive after the clock edge
    for(int i=0;i<NC;i++){if(!cur[i]&&next<F&&(int)fly.size()+NC<200){auto f=make_shared<Fr>();f->s=frame(c,p,seed,next,f->x);f->dir=mode!='t'&&rn(16)==0;f->ch=i;next++;while(fly.count(tagc)||[&]{for(int k=0;k<NC;k++)if(cur[k]&&ctag[k]==tagc)return true;return false;}())tagc=(tagc+1)&255;ctag[i]=tagc;tagc=(tagc+1+(mode=='t'?0:rn(7)))&255;cur[i]=f;bt[i]=0;
        }
      bool v=cur[i]&&(mode=='t'||((t.s_v>>i&1)&&!0)||rn(4));if(cur[i]&&v){for(int k=0;k<W;k++){long q=(long)bt[i]*W+k;put(t.s_d,(long)i*W+k,q<c.N?cur[i]->s[q]:rn(2));}s8(t.s_tag,i,bt[i]?rn(256):ctag[i]);t.s_dir=(t.s_dir&~(1<<i))|((bt[i]?rn(2):cur[i]->dir)<<i);}
      t.s_v=(t.s_v&~(1<<i))|(v<<i);}
    t.m_r=mode=='t'?(1<<NC)-1:(cyc/700%3==0?0:g()&g()>>3&((1<<NC)-1))|(cyc/900%4==0?(1<<NC)-1:0);
    if(mode=='a'&&!abw&&rn(60)==0&&fly.size()){auto it=fly.begin();advance(it,rn(fly.size()));if(!it->second->ab){abt=it->first;t.ab_v=1;t.ab_tag=abt;abw=2;nab++;}}
    t.clk=0;t.eval();unsigned sr=t.s_r,mv=t.m_v,mr=t.m_r;
    vector<pair<int,shared_ptr<Fr>>> done;
    for(int i=0;i<NC;i++)if((mv&mr)>>i&1){auto*w=&t.m_d[i*W/32];int tag=g8(t.m_tag,i);if(!fly.count(tag)||fly[tag]->ch!=i){if(proto++<5)printf("unknown tag %d ch %d cyc %ld\n",tag,i,cyc);continue;}for(int k=0;k<W;k++){long q=(long)rb[i]*W+k;if(q<c.N)rx[i][q]=w[k/32]>>(k%32)&1;}
        bool l=t.m_last>>i&1;if(l!=(rb[i]==B-1))proto++;rb[i]=l?0:rb[i]+1;if(!l)continue;auto f=fly[tag];int ok=t.m_ok>>i&1,src=t.m_src>>i&1,info=g16(t.m_info,i);long L=cyc-f->t0;sumlat+=L;maxlat=max(maxlat,L);
        if(tfirst<0&&recv>=warm)tfirst=cyc;else if(tfirst>=0)nmeas++;tlast=cyc;bool e=false;if(!f->dir)r.run(f->s,20);bool bf=!f->dir&&r.ok;
        if(bf){e=src||!ok||rx[i]!=r.h||(r.it>0&&info!=r.it);cl2++;}
        else{MsRef m(c,4,6,0,{1,3,4,6,7,11},{0,1,2,3,4,5,8});vector<int> LL(c.N);for(int k=0;k<c.N;k++)LL[k]=f->s[k]?-7:7;m.init(LL);for(int k=0;k<info;k++)m.layer(k%20,k);auto h=m.hd();bool cv=m.cleanAt>0;e=!src||ok!=cv||(cv?info<m.cleanAt||info>=m.cleanAt+9:info!=400)||rx[i]!=h;ms++;msbad+=!ok;}
        if(e&&bad++<8)printf("MISMATCH tag %d ch %d ok %d src %d info %d ref bf %d it %d dir %d cyc %ld biterr %ld\n",tag,i,ok,src,info,bf,r.it,f->dir,cyc,[&]{long b=0;for(int k=0;k<c.N;k++)b+=k<r.h.size()&&rx[i][k]!=r.h[k];return b;}());
        bool x=rx[i]!=*f->x;ferr+=x;und+=x&&ok;recv++;stall=cyc;fly.erase(tag);}
    unsigned sv=t.s_v;t.clk=1;t.eval();cyc++;
    for(int i=0;i<NC;i++)if((sv&sr)>>i&1){if(bt[i]==0){cur[i]->t0=cyc;fly[ctag[i]]=cur[i];}if(++bt[i]==B){cur[i]=nullptr;sent++;}}
    if(abw){t.ab_v=0;if(--abw==0){if(!t.ab_done)proto++;if(t.ab_hit){if(!fly.count(abt)){if(proto++<5)printf("abort hit on a frame that is not there\n");}else{fly.erase(abt);hits++;stall=cyc;}}else{miss++;if(fly.count(abt))fly[abt]->ab=true;}}}
    if(cyc-stall>60000){printf("HANG cyc %ld in flight %zu\n",cyc,fly.size());proto++;break;}
  }
  for(int i=0;i<30;i++)edge();bool idl=t.idle;if(!idl)proto++;auto rd=[&](int a){t.cfg_a=a;edge();return (long)t.cfg_q;};long ci=rd(16),c2=rd(17),ce=rd(18),mo=rd(19),mb=rd(20),ca=rd(21);if(mode!='x'&&(ci!=F||c2!=cl2||mo+mb!=ms||mb!=msbad||ca!=hits||(mode!='a'&&ce!=ms)))proto++;
  printf("{\"n\":%d,\"nc\":%d,\"mode\":\"%c\",\"rber\":%g,\"seed\":%llu,\"frames\":%ld,\"compared\":%ld,\"mismatch\":%ld,\"protocol_errors\":%ld,\"cl2\":%ld,\"ms\":%ld,\"ms_fail\":%ld,\"frame_err\":%ld,\"undetected\":%ld,\"aborts\":%ld,\"abort_hit\":%ld,\"resets\":%ld,\"lost_by_reset\":%ld,\"cycles\":%ld,\"cyc_per_frame\":%.2f,\"lat_mean\":%.0f,\"lat_max\":%ld,\"counters\":[%ld,%ld,%ld,%ld,%ld,%ld]}\n",NENG,NC,mode,p,(unsigned long long)seed,F,recv,bad,proto,cl2,ms,msbad,ferr,und,nab,hits,resets,lost,cyc,nmeas?(double)(tlast-tfirst)/nmeas:0,(double)sumlat/max(1L,recv),maxlat,ci,c2,ce,mo,mb,ca);return bad||proto;}
