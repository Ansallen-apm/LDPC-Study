// Encoder bench: random data, gaps, back-pressure and resets; every codeword is checked against H (all 5120 checks) and its first 130 columns against the data.
// Args: code frames seed mode (t = full speed, r = random, x = random with resets)
#include "Vldpc_enc.h"
#include "verilated.h"
#include "refmodel.h"
#include <deque>
#include <random>
int main(int ac,char**av){Code c;c.load(av[1],0);long F=atol(av[2]);int seed=atoi(av[3]);char mode=av[4][0];Verilated::randReset(2);Verilated::randSeed(seed);std::mt19937 g(seed);Vldpc_enc t;long cyc=0,bad=0,pr=0,n=0,rs=0,par=0;int bi=0,bo=0;const int KB=130;
  struct Fr{vector<u8> u;int tag;};deque<Fr> q;Fr cur;auto nw=[&]{cur.u.resize(KB*256);for(auto&x:cur.u)x=g()&1;if(g()%8==0)for(auto&x:cur.u)x=0;if(g()%8==0){for(auto&x:cur.u)x=0;cur.u[g()%cur.u.size()]=1;}cur.tag=g()&255;};nw();vector<u8> r(c.N);long t0=0,nxr=mode=='x'?200+g()%2000:-1;bool hold=false;
  t.clk=0;t.s_v=0;t.m_r=0;t.rst_n=1;t.eval();t.rst_n=0;t.eval();t.clk=1;t.eval();t.rst_n=1;
  while(n<F){if(nxr>=0&&cyc>nxr){t.rst_n=0;t.eval();if(t.s_r)pr++;for(int k=g()%3;k>0;k--){t.clk=0;t.eval();t.clk=1;t.eval();}t.rst_n=1;q.clear();bi=bo=0;hold=false;nw();rs++;nxr=cyc+200+g()%2000;if(true){t.clk=0;t.s_v=0;t.eval();t.clk=1;t.eval();}}
    bool v=mode=='t'||hold||g()%4;if(v){for(int k=0;k<256;k++){auto&w=t.s_d[k/32];w=(w&~(1u<<k%32))|((unsigned)cur.u[bi*256+k]<<k%32);}t.s_tag=bi?g():cur.tag;}t.s_v=v;t.m_r=mode=='t'||g()%4;t.clk=0;t.eval();bool a=t.s_v&&t.s_r;hold=v&&!a;
    if(t.m_v&&t.m_r){for(int k=0;k<256;k++)r[bo*256+k]=t.m_d[k/32]>>k%32&1;if((bool)t.m_last!=(bo==149))pr++;if(q.empty()&&bo){pr++;}int tg=bo<KB&&q.empty()?cur.tag:q.empty()?-1:q.front().tag;if(bo>=KB&&tg!=(int)t.m_tag)pr++;
      if(++bo==150){bo=0;if(q.empty()){pr++;}else{bool e=!c.synd(r)||!equal(q.front().u.begin(),q.front().u.end(),r.begin());bad+=e;for(int k=KB*256;k<c.N;k++)par+=r[k];q.pop_front();n++;if(n==1)t0=cyc;}}}
    if(a&&bi==0)q.push_back(cur);t.clk=1;t.eval();cyc++;if(a&&++bi==KB){bi=0;nw();}}
  printf("{\"enc\":1,\"mode\":\"%c\",\"seed\":%d,\"frames\":%ld,\"bad\":%ld,\"protocol_errors\":%ld,\"resets\":%ld,\"parity_ones\":%.3f,\"cyc_per_frame\":%.1f}\n",mode,seed,n,bad,pr,rs,par/(double)n/5120,(double)(cyc-t0)/max(1L,n-1));return bad||pr;}
