// Verilator bench: RTL layered NMS against MsRef, all posteriors after every frame, exact stop slot. Also writes activity vectors (+DUMP build).
#include "Vms_top.h"
#include "verilated.h"
#include "refmodel.h"
#include <map>
#ifndef PIPED
#define PIPED 4
#endif
int main(int ac,char**av){ // code pool rber seed frames amp et(1)/iterations(0 => argument) qm qp num sm first_frame z dumpframes(csv list or -)
  Verilated::commandArgs(ac,av);auto lst=[](const char*e){vector<int> v;const char*p=getenv(e);while(p&&*p){v.push_back(strtol(p,(char**)&p,10));if(*p==',')p++;}return v;};vector<int> THR=lst("THR"),REC=lst("REC");if(THR.size()&&REC.size()!=THR.size()+1)return 2;if(ac<15){puts("args");return 2;}
  Code c;c.load(av[1],atoi(av[13]));c.loadpool(av[2]);double p=atof(av[3]);u64 seed=atoll(av[4]);long F=atol(av[5]);int amp=atoi(av[6]),fixed=atoi(av[7]),qm=atoi(av[8]),qp=atoi(av[9]),num=atoi(av[10]),sm=atoi(av[11]);long f0=atol(av[12]);
  bool dmp=string(av[14])!="-";const int Z=c.Z,pc=4;Vms_top t;long cyc=0;auto tick=[&]{t.clk=0;t.eval();t.clk=1;t.eval();cyc++;};
  auto put=[&](auto&w,long b,int n,unsigned v){for(int i=0;i<n;i++){auto&x=w[(b+i)/32];x=(x&~(1u<<((b+i)%32)))|((v>>i&1)<<((b+i)%32));}};
  auto get=[&](auto&w,long b,int n){unsigned v=0;for(int i=0;i<n;i++)v|=(w[(b+i)/32]>>((b+i)%32)&1)<<i;return v;};
  auto enc=[&](int v){return (unsigned)(sm?(v<0?(-v|1<<(qp-1)):v):v&((1<<qp)-1));};auto dec=[&](unsigned u){if(sm){int m=u&((1<<(qp-1))-1);return u>>(qp-1)?-m:m;}return u>>(qp-1)?(int)u-(1<<qp):(int)u;};
  long bad=0,badstop=0,cmpbits=0,okc=0,fe=0,sumslots=0,sumcyc=0,sumclean=0;map<int,long> hist;double sumref=0;
  t.rst=1;t.start=t.ld=t.dump=0;t.et_en=fixed==0;tick();tick();t.rst=0;
  for(long f=f0;f<f0+F;f++){const vector<u8>*x;auto s=frame(c,p,seed,f,x);vector<int> L(c.N);for(int i=0;i<c.N;i++)L[i]=s[i]?-amp:amp;
    // ldpcsim iteration count: smallest it with a zero syndrome after a full iteration
    t.dump=dmp;t.max_slots=(fixed?fixed:20)*c.mb;
    for(int g=0;g*pc<c.nb;g++){t.ld=1;t.ld_g=g;for(int k=0;k<pc;k++)for(int z=0;z<Z;z++){int i=(g*pc+k)*Z+z;put(t.ld_d,(long)(k*Z+z)*qp,qp,enc(i<c.N?L[i]:0));}tick();}
    t.ld=0;t.start=1;tick();t.start=0;long c0=cyc;while(t.busy)tick();sumcyc+=cyc-c0;int n=t.slots;t.dump=0;
    MsRef r(c,qm,qp,num,THR,REC);r.init(L);int it=-1;if(c.synd(r.hd()))it=0;for(int k=0;k<n;k++){r.layer(k%c.mb,k);if(it<0&&k%c.mb==c.mb-1&&c.synd(r.hd()))it=k/c.mb+1;}
    if(!fixed){bool e=r.cleanAt?(t.ok&&n>=r.cleanAt&&n<r.cleanAt+PIPED):(!t.ok&&n==20*c.mb);badstop+=!e;}else badstop+=n!=fixed*c.mb;
    long b=0;for(int j=0;j<c.nb;j++){int rho=0;for(int i=0;i<(int)c.col[j].size();i++){int rr=c.e[c.col[j][i]].r;if(n>rr||n>=c.mb){}}
      // rotation of the last writer among the n executed slots
      long lastn=-1;for(int i:c.col[j]){long k=c.e[i].r;if(k<n){k+=(long)((n-1-k)/c.mb)*c.mb;if(k>lastn){lastn=k;rho=c.e[i].s;}}}
      for(int z=0;z<Z;z++){int v=dec(get(t.app,(long)(j*Z+z)*qp,qp));b+=v!=r.L[j*Z+(z+rho)%Z];cmpbits+=qp;}}
    bad+=b>0;auto h=r.hd();bool err=h!=*x;fe+=err;okc+=t.ok;sumslots+=n;sumclean+=r.cleanAt?r.cleanAt:n;hist[it]++;}
  printf("{\"dec\":\"ms\",\"rber\":%g,\"seed\":%llu,\"frames\":%ld,\"mismatch_frames\":%ld,\"stop_mismatch\":%ld,\"bits_compared\":%ld,\"ok\":%ld,\"frame_errors\":%ld,\"avg_slots\":%.3f,\"avg_clean_slots\":%.3f,\"avg_cycles\":%.2f,\"iter_hist\":{",p,(unsigned long long)seed,F,bad,badstop,cmpbits,okc,fe,(double)sumslots/F,(double)sumclean/F,(double)sumcyc/F);
  bool z=1;for(auto&k:hist){printf("%s\"%d\":%ld",z?"":",",k.first,k.second);z=0;}puts("}}");return bad||badstop;}
