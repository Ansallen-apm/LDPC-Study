// Verilator bench: RTL CL2 against BfRef (original E6 reference, original code): syndrome after loading, hard decisions, iteration count,
// processed groups, success flag. -DPCN=columns per cycle. OFFS=file: per block column rotation of the bit labels used by the RTL tables (gen_e8.py); undone here.
#include "Vbf_top.h"
#include "verilated.h"
#include "refmodel.h"
#include <map>
#include <random>
int main(int ac,char**av){Verilated::randReset(2);Verilated::randSeed(getenv("RS")?atoi(getenv("RS")):1); // code pool rber seed frames maxit lut first_frame z dump(-|1)
  Verilated::commandArgs(ac,av);if(ac<11){puts("args");return 2;}
  Code c;c.load(av[1],atoi(av[9]));c.loadpool(av[2]);double p=atof(av[3]);u64 seed=atoll(av[4]);long F=atol(av[5]);int mx=atoi(av[6]);long f0=atol(av[8]);const int Z=c.Z,pc=PCN;bool dmp=av[10][0]!='-';BfRef r(c,av[7],pc,2);vector<int> of(c.nb,0);if(getenv("OFFS")){FILE*q=fopen(getenv("OFFS"),"r");for(int&x:of)if(!q||fscanf(q,"%d",&x)!=1)return 3;fclose(q);}
  auto lab=[&](int i){int j=i/c.Z;return j*c.Z+(i%c.Z+of[j])%c.Z;};long bs=0;
  Vbf_top t;long cyc=0;auto tick=[&]{t.clk=0;t.eval();t.clk=1;t.eval();cyc++;};auto put=[&](auto&w,long b,int n,unsigned v){for(int i=0;i<n;i++){auto&x=w[(b+i)/32];x=(x&~(1u<<((b+i)%32)))|((v>>i&1)<<((b+i)%32));}};
  for(int l:{0,1,2,4})for(int e=0;e<20;e+=5)if(r.lut[l][e]>1){puts("LUT entry for u=0 flips: not allowed");return 4;}int cw=1;while((1<<cw)<c.M+1)cw++;for(int l=0;l<5;l++)for(int e=0;e<20;e++)put(t.lut,l*40+e*2,2,r.lut[l][e]);
  {u64 v=0;for(int i=0;i<3;i++)v|=(u64)r.thr[i]<<(i*cw);t.thr=v;}t.kick=r.kick;t.kper=r.kper;t.max_it=mx;
  std::mt19937 rg(getenv("RS")?atoi(getenv("RS")):1);auto ev=[](const char*e,int d){return getenv(e)?atoi(getenv(e)):d;};const int RL=ev("RL",-1),IR=ev("IR",2);long badr=0,hang=0,nrst=0,midrun=0;t.rst=1;t.start=t.ld=t.clr=t.dump=0;if(!IR)t.rst=0;for(int i=0;i<IR;i++)tick();t.rst=0;long bad=0,bi=0,bg=0,bits=0,fe=0,fail=0,sc=0,si=0,sg=0;map<int,long> hist;
  for(long f=f0;f<f0+F;f++){const vector<u8>*x;auto s=frame(c,p,seed,f,x);if(RL>=0){t.clr=1;tick();t.clr=0;int nb=rg()%2?(c.nb+pc-1)/pc:rg()%20;for(int g=0;g<nb;g++){t.ld=1;t.ld_g=g;for(int i=0;i<pc*Z/32;i++)t.ld_d[i]=rg()&rg()&rg();tick();}bool hold=rg()%4==0;if(!hold){t.ld=0;tick();tick();}if(!hold&&rg()%8){t.start=1;tick();t.start=0;int n=rg()%80;for(int i=0;i<n;i++)tick();}midrun+=t.busy;t.rst=RL>0;for(int i=0;i<RL;i++)tick();t.ld=0;t.rst=0;nrst++;t.eval();if(getenv("GAP"))tick();badr+=RL>0&&(t.busy||t.ok);}t.dump=dmp;t.clr=1;tick();t.clr=0;
    for(int g=0;g*pc<c.nb;g++){t.ld=1;t.ld_g=g;for(int i=0;i<pc*Z;i++)put(t.ld_d,i,1,g*pc*Z+i<c.N?s[lab(g*pc*Z+i)]:0);tick();}t.ld=0;tick();tick();
    t.start=1;tick();t.start=0;long c0=cyc;{vector<u8> y=s,q(c.M,0);for(auto&e:c.e)for(int z=0;z<Z;z++)q[e.r*Z+z]^=y[e.c*Z+(z+e.s)%Z];long k=0;for(int i=0;i<c.M;i++)k+=(t.syn_o[i/32]>>(i%32)&1)!=q[i];bs+=k>0;}
    while(t.busy&&cyc-c0<20000)tick();if(t.busy){hang++;t.rst=1;tick();tick();tick();t.rst=0;}sc+=cyc-c0;tick();tick();t.dump=0;tick();r.run(s,mx);
    long b=0;for(int i=0;i<c.N;i++)b+=(t.hd[i/32]>>(i%32)&1)!=r.h[lab(i)];bits+=c.N;bad+=b>0;bi+=(t.iter!=r.it&&r.it>0)||t.ok!=r.ok;{long G=(c.nb+pc-1)/pc,k=r.gc%G;int nx=r.it+1;bool kn=r.kick&&nx>=r.kick&&(nx-r.kick)%r.kper==0&&r.it<mx&&r.it>0;long ex=!r.ok?0:k?min(3L,G-k):kn?3:0;bg+=t.groups!=r.gc+ex;}fe+=r.h!=*x;fail+=!r.ok;si+=r.it;sg+=r.gc;hist[r.it]++;}
  printf("RST resets %ld busy_at_reset %ld status_bad %ld hang %ld | ",nrst,midrun,badr,hang);printf("{\"dec\":\"cl2\",\"rber\":%g,\"seed\":%llu,\"frames\":%ld,\"mismatch_frames\":%ld,\"syndrome_mismatch\":%ld,\"iter_mismatch\":%ld,\"group_mismatch\":%ld,\"bits_compared\":%ld,\"fail\":%ld,\"frame_errors\":%ld,\"avg_iter\":%.4f,\"avg_groups\":%.3f,\"avg_cycles\":%.2f,\"iter_hist\":{",p,(unsigned long long)seed,F,bad,bs,bi,bg,bits,fail,fe,(double)si/F,(double)sg/F,(double)sc/F);
  bool z=1;for(auto&k:hist){printf("%s\"%d\":%ld",z?"":",",k.first,k.second);z=0;}puts("}}");return hang||badr||bad||bi||bg||bs;}
