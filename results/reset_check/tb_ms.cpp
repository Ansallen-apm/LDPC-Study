// E13: 1-bit load bus. SOFT=a0,a1: soft load in two cycles, random strength bits (weak: 60 % of the errors, 10 % of the correct bits).
// Verilator bench: RTL layered min-sum against MsRef on random codewords: all posteriors after every frame and the stop slot. Batches of CX
// interleaved frames; a slot is NP layers. Also writes activity vectors (+DUMP build). -DCXN -DNPN -DFON -DINVN -DPIPED(=slots that may follow the stop).
#include "Vms_top.h"
#include "verilated.h"
#include "refmodel.h"
#include <map>
#include <random>
int main(int ac,char**av){Verilated::randReset(2);Verilated::randSeed(getenv("RS")?atoi(getenv("RS")):1); // code pool rber seed frames amp qm qp num sm first_frame dump(-|1)
  Verilated::commandArgs(ac,av);auto lst=[](const char*e){vector<int> v;const char*p=getenv(e);while(p&&*p){v.push_back(strtol(p,(char**)&p,10));if(*p==',')p++;}return v;};vector<int> THR=lst("THR"),REC=lst("REC");if(THR.size()&&REC.size()!=THR.size()+1)return 2;if(ac<13){puts("args");return 2;}
  Code c;c.load(av[1],0);c.loadpool(av[2]);double p=atof(av[3]);u64 seed=atoll(av[4]);long F=atol(av[5]);int amp=atoi(av[6]),qm=atoi(av[7]),qp=atoi(av[8]),num=atoi(av[9]),sm=atoi(av[10]);long f0=atol(av[11]);
  bool dmp=string(av[12])!="-";const int Z=c.Z,pc=4,C=CXN,P=NPN,NS=c.mb/P,inv=INVN?(1<<(qp-1))-1:0;const long N1=(long)c.nb*Z*qp;Vms_top t;long cyc=0;auto tick=[&]{t.clk=0;t.eval();t.clk=1;t.eval();cyc++;};
  auto wd=[](auto&w,long i)->uint32_t&{return w[i];};
  auto put=[&](auto&w,long b,int n,unsigned v){for(int i=0;i<n;i++){auto&x=w[(b+i)/32];x=(x&~(1u<<((b+i)%32)))|((v>>i&1)<<((b+i)%32));}};
  auto get=[&](auto&w,long b,int n){unsigned v=0;for(int i=0;i<n;i++)v|=(w[(b+i)/32]>>((b+i)%32)&1)<<i;return v;};
  auto g16=[&](auto&x,int k)->int{const uint8_t*q=(const uint8_t*)&x;return q[2*k]|q[2*k+1]<<8;};
  auto enc=[&](int v){return (unsigned)(sm?(v<0?(-v|1<<(qp-1)):v):v&((1<<qp)-1));};auto dec=[&](unsigned u){if(sm){int m=u&((1<<(qp-1))-1);return u>>(qp-1)?-m:m;}return u>>(qp-1)?(int)u-(1<<qp):(int)u;};
  long bad=0,badstop=0,cmpbits=0,okc=0,fe=0,sumslots=0,sumcyc=0,sumb=0,nb=0,sumclean=0;map<int,long> hist;
  vector<int> SF=lst("SOFT");bool soft=SF.size()==2;const int PM=(1<<(qp-1))-1;(void)PM;if(soft?SF[0]!=2||SF[1]!=7:amp!=7){puts("magnitudes are fixed: 2 and 7");return 2;}std::mt19937 rg(getenv("RS")?atoi(getenv("RS")):1);auto ev=[](const char*e,int d){return getenv(e)?atoi(getenv(e)):d;};const int RL=ev("RL",-1),IR=ev("IR",2);long badr=0,hang=0,nrst=0,midrun=0;t.rst=1;t.start=t.ld_s=t.ld_m=t.ld_w=t.dump=0;t.et_en=1;if(!IR)t.rst=0;for(int i=0;i<IR;i++)tick();t.rst=0;
  for(long f=f0;f<f0+F;f+=C){vector<vector<int>> LL;vector<const vector<u8>*> X;t.dump=dmp;t.max_slots=20*NS;nb++;if(RL>=0){int nb=rg()%2?(c.nb+pc-1)/pc:rg()%20;for(int g=0;g<nb;g++){t.ld_m=1;t.ld_s=1;t.ld_w=0;t.ld_g=g;for(int i=0;i<pc*Z/32;i++)t.ld_d[i]=rg()&rg()&rg();tick();}bool hold=rg()%4==0;if(!hold){t.ld_m=t.ld_s=0;tick();}if(!hold&&rg()%8){t.start=1;tick();t.start=0;int n=rg()%80;for(int i=0;i<n;i++)tick();}midrun+=t.busy;t.rst=RL>0;for(int i=0;i<RL;i++)tick();t.ld_m=t.ld_s=0;t.rst=0;nrst++;t.eval();badr+=RL>0&&(t.busy||t.ok);}
    for(int x=0;x<C;x++){const vector<u8>*cw;auto s=frame(c,p,seed,f+x,cw);X.push_back(cw);vector<int> L(c.N);vector<u8> st(c.N,1);Rng rs(seed*77777ull+f);for(int i=0;i<c.N;i++){int a=amp;if(soft){double u=(rs.next()>>11)*0x1p-53;st[i]=u>=(s[i]!=(*cw)[i]?.6:.1);a=SF[st[i]];}L[i]=s[i]?-a:a;}LL.push_back(L);
      for(int g=0;g*pc<c.nb;g++)for(int ph=soft?0:1;ph<2;ph++){t.ld_g=g;t.ld_m=soft?ph==0:1;t.ld_s=ph==1;t.ld_w=soft;for(int k=0;k<pc;k++)for(int z=0;z<Z;z++){int i=(g*pc+k)*Z+z;put(t.ld_d,(long)k*Z+z,1,i<c.N?(ph?s[i]:st[i]):0);}tick();}}
    t.ld_s=t.ld_m=0;t.start=1;tick();t.start=0;long c0=cyc;while(t.busy&&cyc-c0<20000)tick();if(t.busy){hang++;t.rst=1;tick();tick();tick();t.rst=0;}sumb+=cyc-c0;t.dump=0;
    for(int x=0;x<C;x++){int n=g16(t.slots,x);bool ok=(((const uint8_t*)&t.ok)[0]>>x)&1;sumcyc+=cyc-c0;
      MsRef r(c,qm,qp,num,THR,REC);r.init(LL[x]);int it=-1,cln=0,cat=0;if(c.synd(r.hd()))it=0;
      for(int k=0;k<n;k++){bool cl=true;for(int q=0;q<P;q++)cl&=r.layer((k%NS)*P+q,k*P+q);cln=cl?cln+1:0;if(cln>=NS&&!cat)cat=k+1;if(it<0&&k%NS==NS-1&&c.synd(r.hd()))it=k/NS+1;}
      bool e=cat?(ok&&n>=cat&&n<cat+PIPED):(!ok&&n==20*NS);badstop+=!e;
      long b=0;const long nl=(long)n*P;for(int j=0;j<c.nb;j++){int rho=0;long lastn=-1;for(int i:c.col[j]){long k=c.e[i].r;if(k<nl){k+=(nl-1-k)/c.mb*c.mb;if(k>lastn){lastn=k;rho=c.e[i].s;}}}
        for(int z=0;z<Z;z++){int v=dec(get(t.app,x*N1+(long)(j*Z+z%FON*(Z/FON)+z/FON)*qp,qp)^inv);b+=v!=r.L[j*Z+(z+rho)%Z];cmpbits+=qp;}}
      bad+=b>0;auto h=r.hd();bool err=h!=*X[x];fe+=err;okc+=ok;sumslots+=nl;sumclean+=(cat?cat:n)*P;hist[it]++;}}
  printf("RST resets %ld busy_at_reset %ld status_bad %ld hang %ld | ",nrst,midrun,badr,hang);printf("{\"dec\":\"ms\",\"soft\":%d,\"rber\":%g,\"seed\":%llu,\"frames\":%ld,\"mismatch_frames\":%ld,\"stop_mismatch\":%ld,\"bits_compared\":%ld,\"ok\":%ld,\"frame_errors\":%ld,\"avg_slots\":%.3f,\"avg_clean_slots\":%.3f,\"avg_cycles\":%.2f,\"batch_cycles\":%.2f,\"batch\":%d,\"iter_hist\":{",(int)soft,p,(unsigned long long)seed,F,bad,badstop,cmpbits,okc,fe,(double)sumslots/F,(double)sumclean/F,(double)sumcyc/F,(double)sumb/nb,C);
  bool z=1;for(auto&k:hist){printf("%s\"%d\":%ld",z?"":",",k.first,k.second);z=0;}puts("}}");return hang||badr||bad||badstop;}
