// Verilator bench of e10_core: every frame record against the software model (all frames captured if cap=0), plus counters, histogram, signature.
// args: root code k=v ...   p= rber | soft=pwc:pwe:pse, frames, seed, base, maxit, cap (capture threshold in layers), inj, core, slowpop (host pops rarely), dump=FILE
#include "Vtop.h"
#include "verilated.h"
#include "model.h"
#ifndef CORE_ID
#define CORE_ID 0
#endif
#ifndef RBIT
#define RBIT 0
#endif
static map<string,string> KV;static double kv(const char*k,double d){auto i=KV.find(k);return i==KV.end()?d:atof(i->second.c_str());}
int main(int ac,char**av){Verilated::commandArgs(ac,av);string root=av[1],cn=av[2];for(int i=3;i<ac;i++){string s=av[i];auto e=s.find('=');KV[s.substr(0,e)]=s.substr(e+1);}
  Code c;c.load(codefile(cn.c_str(),root.c_str()).c_str(),0);string t=root+"/experiments/e10-fpga-floor/tables/"+cn;Gen10 g(c,(t+".banks").c_str(),(t+".cw.hex").c_str(),SEGN);FDec d(c);RunCfg r;r.seed((u64)kv("seed",1));if(KV.count("soft")){double a,b,e;sscanf(KV["soft"].c_str(),"%lf:%lf:%lf",&a,&b,&e);r.setp(a+b+e,a,b);}else r.setp(kv("p",.01));r.maxit=kv("maxit",20);g.cfg(r);
  long F=kv("frames",64);u64 base=(u64)kv("base",0);int cap=kv("cap",0),inj=kv("inj",0),slow=kv("slowpop",0);bool nohalt=kv("nohalt",0);
  Vtop v;long cyc=0;auto tick=[&]{v.clk=0;v.eval();v.clk=1;v.eval();cyc++;};
#if defined(UARTTB) // through the serial port, DIV clocks per bit
  auto bit=[&](int x){v.rx=x;for(int i=0;i<DIVN;i++)tick();};auto send=[&](int x){bit(0);for(int i=0;i<8;i++)bit(x>>i&1);bit(1);};
  auto wr=[&](int a,uint32_t x){send('W');send(CORE_ID*4+(a>>8));send(a&255);for(int i=3;i>=0;i--)send(x>>(8*i)&255);for(int i=0;i<8;i++)tick();};
  auto rd=[&](int a){send('R');send(CORE_ID*4+(a>>8));send(a&255);uint32_t x=0;for(int k=0;k<4;k++){int g=0;while(v.tx){tick();if(++g>10000){puts("no answer");exit(1);}}for(int i=0;i<DIVN*3/2;i++)tick();int y=0;for(int i=0;i<8;i++){y|=v.tx<<i;for(int j=0;j<DIVN;j++)tick();}if(!v.tx){puts("no stop bit");exit(1);}x=x<<8|y;}return x;};v.rx=1;
#elif defined(AXITB)
  auto wr=[&](int a,uint32_t x){v.s_axi_awaddr=(CORE_ID<<10|a)*4;v.s_axi_wdata=x;v.s_axi_wstrb=15;v.s_axi_awvalid=v.s_axi_wvalid=1;v.s_axi_bready=1;do{v.eval();if(v.s_axi_awready&&v.s_axi_wready)break;tick();}while(1);tick();v.s_axi_awvalid=v.s_axi_wvalid=0;while(!v.s_axi_bvalid)tick();tick();for(int i=0;i<4;i++)tick();};
  auto rd=[&](int a){v.s_axi_araddr=(CORE_ID<<10|a)*4;v.s_axi_arvalid=1;v.s_axi_rready=0;do{v.eval();if(v.s_axi_arready)break;tick();}while(1);tick();v.s_axi_arvalid=0;while(!v.s_axi_rvalid)tick();tick();uint32_t x=v.s_axi_rdata;v.s_axi_rready=1;tick();v.s_axi_rready=0;return x;};
#else
  auto wr=[&](int a,uint32_t x){v.addr=a;v.wd=x;v.we=1;tick();v.we=0;tick();};auto rd=[&](int a){v.addr=a;v.re=1;for(int i=0;i<5;i++)tick();v.re=0;return (uint32_t)v.rd;};
#define BARE
#endif
  v.rst=1;
#ifdef BARE
  v.we=v.re=0;
#endif
  for(int i=0;i<4;i++)tick();v.rst=0;tick();
  uint32_t id=rd(0x10),geo=rd(0x11);if(id!=(0x45313000u|CORE_ID)){printf("bad id %x\n",id);return 1;}
  for(int k=1;k<=256;k++)wr(0x200|k,r.Q[k]);for(int i=0;i<4;i++)wr(1+i,r.key[i]);wr(5,base);wr(6,base>>32);wr(7,F);wr(8,F>>32);wr(9,r.twc);wr(10,r.twe);wr(11,r.maxit<<16|r.lwk<<8|r.lst);wr(12,inj);wr(13,cap<0?65535:cap);
  long c0=cyc;wr(0,nohalt?1:3);for(int i=0;i<6;i++)tick();vector<Rec> got;auto drain=[&]{while(true){uint32_t s=rd(0);if(!(s>>16))break;uint32_t w[4];for(int i=0;i<4;i++)w[i]=rd(0x14+i);wr(14,1);got.push_back({(u64)(w[1]&0x7fff)<<32|w[0],(int)(w[3]&0xffff),(int)(w[2]>>16),(int)(w[2]&0xffff),(bool)(w[3]>>16&1)});}};
  long lim=cyc+F*(long)(geo>>8&255)*(geo>>16&255)*r.maxit*4+200000;while((v.running>>RBIT&1)&&cyc<lim){for(int i=0;i<(slow?slow:400);i++)tick();if(!nohalt)drain();}long c1=cyc;if(v.running>>RBIT&1){printf("TIMEOUT got %zu\n",got.size());return 1;}for(int i=0;i<20;i++)tick();size_t inram=rd(0)>>16;drain();
  wr(15,1);auto r64=[&](int i){u64 lo=rd(0x20+2*i);return lo|(u64)rd(0x21+2*i)<<32;};u64 st[9];for(int i=0;i<9;i++)st[i]=r64(i);vector<u64> H(32);for(int i=0;i<32;i++){u64 lo=rd(0x40+2*i);H[i]=lo|(u64)rd(0x41+2*i)<<32;}
  if(KV.count("dump")){FILE*f=fopen(KV["dump"].c_str(),"w");for(auto&q:got)fprintf(f,"%llu %d %d %d %d\n",(unsigned long long)q.fr,(int)q.ok,q.slots,q.res,q.w);fclose(f);} // input of sw/replay
  // model
  map<u64,Rec> G;long dup=0;for(auto&q:got)dup+=!G.emplace(q.fr,q).second;u64 m[9]={0};vector<u64> MH(32);long mis=0,miss=0,extra=0;long scal=(long)kv("scalar",0);
  for(long k=0;k<F;k++){u64 fr=((u64)CORE_ID<<41|base)+k;g.frame(fr);Rec q=d.run(g,fr,r.maxit);
    if(k<scal){MsRef R(c,4,6,0,{1,3,4,5,6,7,11},{0,1,2,3,3,4,5,8});vector<int> L(c.N);for(int i=0;i<c.N;i++){int a=(g.w[i/64]>>(i%64)&1)?r.lwk:r.lst;L[i]=((g.x[i/64]^g.e[i/64])>>(i%64)&1)?-a:a;}R.init(L);int n=0;for(;n<r.maxit*c.mb&&!R.cleanAt;n++)R.layer(n%c.mb,n);auto h=R.hd();int e=0;for(int i=0;i<c.N;i++)e+=h[i]!=(g.x[i/64]>>(i%64)&1);if(n!=q.slots||e!=q.res||(R.cleanAt>0)!=q.ok){printf("scalar/fast model differ at %llu\n",(unsigned long long)fr);return 1;}}
    if((inj&1)&&(fr&255)==(unsigned)inj>>8)q.res=q.ok?q.res+1:q.res+(((d.hd[g.bank[0][0]*4]^g.x[g.bank[0][0]*4])&1)?-1:1);
    m[0]++;m[1]+=!q.ok&&q.res;m[2]+=!q.ok&&!q.res;m[3]+=q.ok&&q.res;m[4]+=q.slots;m[5]+=q.w;m[6]+=(u64)q.w*q.w;m[7]+=sigmix(q);MH[min(31,(q.slots+c.mb-1)/c.mb)]++;
    bool exp=!q.ok||q.res||q.slots>cap&&cap>=0;auto i=G.find(fr);if(i==G.end())miss+=exp;else{if(!exp)extra++;if(!(i->second==q)){if(mis++<5)printf("frame %llu rtl slots %d res %d w %d ok %d | model %d %d %d %d\n",(unsigned long long)fr,i->second.slots,i->second.res,i->second.w,i->second.ok,q.slots,q.res,q.w,q.ok);}}}
  long cb=0;for(int i=0;i<8;i++)cb+=st[i]!=m[i];for(int i=0;i<32;i++)cb+=H[i]!=MH[i];if(miss&&miss==(long)st[8])miss=0; // records dropped on a full memory must equal the lost counter
  printf("{\"code\":\"%s\",\"p\":%g,\"twe\":%u,\"seed\":%g,\"base\":%llu,\"frames\":%ld,\"captured\":%zu,\"record_mismatch\":%ld,\"missing\":%ld,\"extra\":%ld,\"dup\":%ld,\"counter_mismatch\":%ld,\"detected\":%llu,\"detected_res0\":%llu,\"undetected\":%llu,\"lost\":%llu,\"avg_slots\":%.2f,\"avg_weight\":%.2f,\"sig\":\"%016llx\",\"cycles\":%ld,\"cyc_per_frame\":%.1f,\"inj\":%d,\"scalar\":%ld}\n",cn.c_str(),r.p,r.twe,kv("seed",1),(unsigned long long)base,F,got.size(),mis,miss,extra,dup,cb,(unsigned long long)st[1],(unsigned long long)st[2],(unsigned long long)st[3],(unsigned long long)st[8],(double)st[4]/F,(double)st[5]/F,(unsigned long long)st[7],c1-c0,(double)(c1-c0)/F,inj,scal);
  return mis||miss||extra||dup||cb;}
