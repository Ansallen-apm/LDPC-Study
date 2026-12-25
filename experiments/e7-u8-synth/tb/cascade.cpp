// cascade POOLCODE POOL CL2.lut RBER SEED FRAMES : CL2 (cap 20) and, for the frames it does not solve, a7 and u8 from the channel values.
// Gives the escalation rate and the min-sum iterations spent on escalated frames per input frame (reference models, 1 thread).
#include "refmodel.h"
int main(int,char**av){Code c;c.load(av[1],0);c.loadpool(av[2]);double p=atof(av[4]);u64 sd=atoll(av[5]);long F=atol(av[6]);long esc=0,itb=0;long it[2]={0,0},sl[2]={0,0},fe[2]={0,0};
  for(long f=0;f<F;f++){const vector<u8>*x;auto y=frame(c,p,sd,f,x);BfRef b(c,av[3]);b.run(y,20);itb+=b.it;if(b.ok&&b.h==*x)continue;esc++;
    for(int d=0;d<2;d++){MsRef r=d?MsRef(c,4,6,0,{1,3,4,6,7,11},{0,1,2,3,4,5,8}):MsRef(c,4,6,12);vector<int> L(c.N);for(int i=0;i<c.N;i++)L[i]=y[i]?-7:7;r.init(L);int k=0;bool lay=false;int n=20;
      for(;k<20*c.mb;k++){r.layer(k%c.mb,k);bool z=c.synd(r.hd());if(z&&!lay){lay=true;sl[d]+=k+1;}if(z&&k%c.mb==c.mb-1){n=k/c.mb+1;break;}}
      if(!lay)sl[d]+=20*c.mb;it[d]+=n;fe[d]+=r.hd()!=*x;}}
  printf("{\"rber\":%g,\"seed\":%llu,\"frames\":%ld,\"escalated\":%ld,\"cl2_avg_iter\":%.4f,\"a7_iter_per_frame\":%.5f,\"u8_iter_per_frame\":%.5f,\"a7_layers_per_frame\":%.4f,\"u8_layers_per_frame\":%.4f,\"a7_fail\":%ld,\"u8_fail\":%ld}\n",p,(unsigned long long)sd,F,esc,(double)itb/F,(double)it[0]/F,(double)it[1]/F,(double)sl[0]/F,(double)sl[1]/F,fe[0],fe[1]);}
