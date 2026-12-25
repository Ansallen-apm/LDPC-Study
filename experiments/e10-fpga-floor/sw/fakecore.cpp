// Software stand-in for the board: speaks the UART protocol of e10_top_uart on stdin/stdout and computes with the software twin. For testing host.py.
// fakecore ROOT CODE NCORE [flip=K]: flip=K corrupts the result of every K-th frame of core 0 (to test the health checks)
#include "model.h"
#include <unistd.h>
#include <deque>
struct Core{uint32_t reg[16]={0},Q[257]={0};deque<Rec> cap;vector<u64> cnt=vector<u64>(9),H=vector<u64>(32),sh=vector<u64>(9);};
int main(int ac,char**av){string root=av[1],cn=av[2];int nc=atoi(av[3]);long flip=ac>4?atol(av[4]+5):0,total=0;Code c;c.load(codefile(cn.c_str(),root.c_str()).c_str(),0);string t=root+"/experiments/e10-fpga-floor/tables/"+cn;Gen10 g(c,(t+".banks").c_str(),(t+".cw.hex").c_str());FDec d(c);vector<Core> C(nc);
  auto get=[](u8*b,int n){for(int i=0;i<n;){int k=read(0,b+i,n-i);if(k<=0)exit(0);i+=k;}};
  while(true){u8 b[7];get(b,3);int a=b[1]<<8|b[2],k=a>>10,r=a&1023;if(b[0]=='W'){get(b+3,4);uint32_t x=(uint32_t)b[3]<<24|b[4]<<16|b[5]<<8|b[6];if(k>=nc)continue;Core&m=C[k];if(r>=512)m.Q[r&511]=x;else if(r==14){if(m.cap.size())m.cap.pop_front();}else if(r==15)m.sh=m.cnt;else if(r<16)m.reg[r]=x;
      if(r==0&&(x&1)){RunCfg q;for(int i=0;i<4;i++)q.key[i]=m.reg[1+i];memcpy(q.Q,m.Q,sizeof q.Q);q.twc=m.reg[9];q.twe=m.reg[10];q.lst=m.reg[11]&31;q.lwk=m.reg[11]>>8&31;q.maxit=m.reg[11]>>16&255;g.cfg(q);m.cap.clear();fill(m.cnt.begin(),m.cnt.end(),0);fill(m.H.begin(),m.H.end(),0);u64 base=(u64)k<<41|(u64)m.reg[6]<<32|m.reg[5],n=(u64)m.reg[8]<<32|m.reg[7];
        for(u64 i=0;i<n;i++){g.frame(base+i);Rec y=d.run(g,base+i,q.maxit);if(flip&&!k&&++total%flip==0)y.slots++;bool bad=!y.ok||y.res;u64*v=m.cnt.data();v[0]++;v[1]+=!y.ok&&y.res;v[2]+=!y.ok&&!y.res;v[3]+=y.ok&&y.res;v[4]+=y.slots;v[5]+=y.w;v[6]+=(u64)y.w*y.w;v[7]+=sigmix(y);if(bad){if(m.cap.size()<60000)m.cap.push_back(y);else v[8]++;}m.H[min(31,(y.slots+c.mb-1)/c.mb)]++;}}
    }else{uint32_t x=0;if(k<nc){Core&m=C[k];if(r==0)x=m.cap.size()<<16|(m.reg[0]&2);else if(r==16)x=0x45313000|k;else if(r==17)x=g.NL<<24|c.mb<<16|4<<8|4;else if(r==18)x=c.N<<16|4<<8|9;else if(r>=20&&r<24&&m.cap.size()){auto&q=m.cap[0];uint32_t w[4]={(uint32_t)q.fr,(uint32_t)(q.fr>>32),(uint32_t)q.res<<16|q.w,(uint32_t)q.ok<<16|q.slots};x=w[r-20];}else if(r>=32&&r<50)x=m.sh[(r-32)/2]>>(r%2*32);else if(r>=64&&r<128)x=m.H[(r-64)/2]>>(r%2*32);}
      u8 o[4]={(u8)(x>>24),(u8)(x>>16),(u8)(x>>8),(u8)x};if(write(1,o,4)!=4)return 1;}}}
