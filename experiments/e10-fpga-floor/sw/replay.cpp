// replay ROOT CODE key=value... < records      records: "frame ok slots residual weight" (lines from the host script or from mc out=)
//  p|soft, seed (or key=w0:w1:w2:w3 hex), maxit : must be those of the run. Regenerates every frame, checks weight, layers and residual against the
//  record, then classifies as E3/E9a: decode again with 40 and 200 iterations (simulator stop rule); slow = solved by then; stuck-small = smallest
//  residual of the last 10 iterations <= 20 bits; stuck-large otherwise. For stuck-small prints (a,b): bits in error, odd-degree checks, and the bits.
#include "model.h"
static map<string,string> KV;static double kv(const char*k,double d){auto i=KV.find(k);return i==KV.end()?d:atof(i->second.c_str());}
int main(int ac,char**av){string root=av[1],cn=av[2];for(int i=3;i<ac;i++){string s=av[i];auto e=s.find('=');KV[s.substr(0,e)]=s.substr(e+1);}
  Code c;c.load(codefile(cn.c_str(),root.c_str()).c_str(),0);string t=root+"/experiments/e10-fpga-floor/tables/"+cn;RunCfg r;r.seed((u64)kv("seed",1));if(KV.count("key"))sscanf(KV["key"].c_str(),"%x:%x:%x:%x",r.key,r.key+1,r.key+2,r.key+3);
  if(KV.count("soft")){double a,b,e;sscanf(KV["soft"].c_str(),"%lf:%lf:%lf",&a,&b,&e);r.setp(a+b+e,a,b);}else r.setp(kv("p",.01));r.maxit=kv("maxit",20);Gen10 g(c,(t+".banks").c_str(),(t+".cw.hex").c_str(),(int)kv("seg",4));g.cfg(r);FDec d(c);
  unsigned long long fr;int ok,sl,res,w;long n=0,mis=0;map<string,long> C;while(scanf("%llu %d %d %d %d",&fr,&ok,&sl,&res,&w)==5){n++;g.frame(fr);Rec q=d.run(g,fr,r.maxit);bool m=q.slots==sl&&q.res==res&&q.w==w&&q.ok==(bool)ok;mis+=!m;
    string cls="undetected";int mr=q.res,i40=0,i200=0;vector<int> bits;if(!q.ok){i40=d.runsim(g,40);i200=i40>=0?i40:d.runsim(g,200);if(i200>=0)cls=d.resid(g)?"undetected-later":(i40>=0?"slow40":"slow200");else{mr=d.minres;cls=mr<=20?"stuck-small":"stuck-large";if(mr<=20)for(int i=0;i<c.N;i++)if((d.minhd[i/64]^g.x[i/64])>>(i%64)&1)bits.push_back(i);}}
    C[cls]++;printf("%llu %s w=%d slots=%d res=%d class=%s minres=%d",fr,m?"MATCH":"MISMATCH",q.w,q.slots,q.res,cls.c_str(),mr);if(bits.size()){map<int,int> ck;for(int b:bits)for(int i:c.col[b/256]){auto&e=c.e[i];ck[e.r*256+((b%256-e.s+256)&255)]++;}int o=0;for(auto&x:ck)o+=x.second&1;printf(" (a,b)=(%zu,%d) bits=",bits.size(),o);for(int b:bits)printf("%d,",b);}puts("");}
  fprintf(stderr,"{\"replayed\":%ld,\"mismatch\":%ld",n,mis);for(auto&x:C)fprintf(stderr,",\"%s\":%ld",x.first.c_str(),x.second);fprintf(stderr,"}\n");return mis!=0;}
