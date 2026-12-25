// cascade9 CODE POOL CL2.lut|- PC RBER SEED FRAMES CAP ALLMS(0|1) NP : per-frame statistics from the reference models, one CSV line per frame:
// cl2_ok,cl2_iter,cl2_groups,cl2_weight_phases,ms_slots_rtl_stop,ms_layers_ideal,ms_ok. The min-sum (u8, 20 iterations) runs from the channel
// values on frames that CL2 does not solve, or on all frames if ALLMS=1. LUT "-": no CL2. NP: layers per slot.
#include "refmodel.h"
int main(int ac,char**av){if(ac<11)return 2;Code c;c.load(av[1],0);c.loadpool(av[2]);bool cl=av[3][0]!='-';int pc=atoi(av[4]);double p=atof(av[5]);u64 sd=atoll(av[6]);long F=atol(av[7]);int cap=atoi(av[8]);bool all=atoi(av[9]);int P=atoi(av[10]),NS=c.mb/P;
  puts("cl2_ok,cl2_iter,cl2_groups,cl2_wph,ms_slots,ms_layers_ideal,ms_ok");
  for(long f=0;f<F;f++){const vector<u8>*x;auto y=frame(c,p,sd,f,x);int ok=0,it=0,wp=0;long gc=0;if(cl){BfRef b(c,av[3],pc);b.run(y,cap);it=b.it;gc=b.gc;ok=b.ok&&b.h==*x;for(int i=1;i<=it;i++)wp+=!(b.kick&&i>=b.kick&&(i-b.kick)%b.kper==0);}
    int sl=0,lay=0,mo=0;if(all||!ok){MsRef r(c,4,6,0,{1,3,4,6,7,11},{0,1,2,3,4,5,8});vector<int> L(c.N);for(int i=0;i<c.N;i++)L[i]=y[i]?-7:7;r.init(L);int cln=0;if(c.synd(r.hd()))lay=1;
      for(int k=0;k<20*NS;k++){bool z=true;for(int q=0;q<P;q++)z&=r.layer((k%NS)*P+q,k*P+q);cln=z?cln+1:0;sl=k+1;if(!lay&&c.synd(r.hd()))lay=(k+1)*P;if(cln>=NS){mo=1;break;}}
      if(!lay)lay=20*c.mb;mo=mo&&r.hd()==*x;}
    printf("%d,%d,%ld,%d,%d,%d,%d\n",ok,it,gc,wp,sl,lay,mo);}}
