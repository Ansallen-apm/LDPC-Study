// Fast software twin of the test core. mc ROOT CODE key=value...
//  p=RBER | soft=pwc:pwe:pse   frames, seed, base, core, maxit, threads(1), out=FILE (failure records as text), sim=1: also apply the stop rule of
//  sim/ldpcsim to the same frames, zero=1: also decode the same noise on the all-zero codeword (symmetry test), errs: stop after so many failures
#include "model.h"
static map<string,string> KV;static double kv(const char*k,double d){auto i=KV.find(k);return i==KV.end()?d:atof(i->second.c_str());}
int main(int ac,char**av){string root=av[1],cn=av[2];for(int i=3;i<ac;i++){string s=av[i];auto e=s.find('=');KV[s.substr(0,e)]=s.substr(e+1);}
  Code c;c.load(codefile(cn.c_str(),root.c_str()).c_str(),0);string t=root+"/experiments/e10-fpga-floor/tables/"+cn;RunCfg r;r.seed((u64)kv("seed",1));if(KV.count("soft")){double a,b,e;sscanf(KV["soft"].c_str(),"%lf:%lf:%lf",&a,&b,&e);r.setp(a+b+e,a,b);}else r.setp(kv("p",.01));r.maxit=kv("maxit",20);
  long F=kv("frames",1e4),emax=kv("errs",1e18);u64 base=((u64)kv("core",0)<<41)|(u64)kv("base",0);int nt=kv("threads",1),sim=kv("sim",0),zero=kv("zero",0);FILE*fo=KV.count("out")?fopen(KV["out"].c_str(),"w"):0;
  atomic<long> next{0},done{0},fe{0},det0{0},und{0},ssim{0},both{0},sund{0},zf{0},zboth{0};atomic<u64> sig{0},sl{0},sw{0},sw2{0};vector<atomic<long>> H(41),HS(41);vector<thread> T;
  for(int k=0;k<nt;k++)T.emplace_back([&]{Gen10 g(c,(t+".banks").c_str(),(t+".cw.hex").c_str(),(int)kv("seg",4));g.cfg(r);FDec d(c);while(fe<emax){long a=next.fetch_add(256);if(a>=F)break;for(long i=a;i<min(F,a+256);i++){g.frame(base+i);Rec q=d.run(g,base+i,r.maxit);bool bad=!q.ok||q.res;fe+=bad;det0+=!q.ok&&!q.res;und+=q.ok&&q.res;sl+=q.slots;sw+=q.w;sw2+=(u64)q.w*q.w;sig+=sigmix(q);H[(q.slots+c.mb-1)/c.mb]++;done++;
        if(bad&&fo)fprintf(fo,"%llu %d %d %d %d\n",(unsigned long long)q.fr,(int)q.ok,q.slots,q.res,q.w);
        if(sim){int it=d.runsim(g,r.maxit);bool b=it<0||d.resid(g);ssim+=b;both+=b&&bad;sund+=it>=0&&b;HS[it<0?r.maxit:it]++;}
        if(zero){fill(g.x.begin(),g.x.end(),0);Rec z=d.run(g,base+i,r.maxit);bool b=!z.ok||z.res;zf+=b;zboth+=b&&bad;}}}});for(auto&x:T)x.join();if(fo)fclose(fo);
  long n=done;printf("{\"code\":\"%s\",\"p\":%g,\"soft\":\"%s\",\"seed\":%g,\"base\":%llu,\"frames\":%ld,\"fail\":%ld,\"fail_res0\":%ld,\"undetected\":%ld,\"avg_slots\":%.3f,\"mean_w\":%.4f,\"var_w\":%.3f,\"sig\":\"%016llx\"",cn.c_str(),r.p,KV["soft"].c_str(),kv("seed",1),(unsigned long long)base,n,fe.load(),det0.load(),und.load(),(double)sl/n,(double)sw/n,(double)sw2/n-(double)sw/n*sw/n,(unsigned long long)sig.load());
  if(sim){double s=0;for(int i=0;i<41;i++)s+=(double)i*HS[i];printf(",\"sim_fail\":%ld,\"both\":%ld,\"sim_undetected\":%ld,\"sim_avgit\":%.4f",ssim.load(),both.load(),sund.load(),s/n);}if(zero)printf(",\"zero_fail\":%ld,\"zero_both\":%ld",zf.load(),zboth.load());printf(",\"hist\":[");for(int i=0;i<=min(40,r.maxit);i++)printf("%s%ld",i?",":"",H[i].load());puts("]}");}
