// vcdcount VCD OUT : per-net transition count and high time, split by the 2-bit testbench signal "ph" (1,2). One line per net bit:
// name  toggles_ph1 highfrac_ph1 toggles_ph2 highfrac_ph2 ; header line gives the total time in each phase.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std; typedef unsigned long long u64;
// With SETTLED=1 only settled values are compared (sampled just before each clock edge of the testbench): no glitches, clocks still give 2 per cycle.
struct Bit{string n;char s='x';bool m=false;long t[4]={0,0,0,0};u64 h[4]={0,0,0,0};u64 last=0;char v='x';};
int main(int c,char**a){FILE*f=fopen(a[1],"r");static char l[1<<20];vector<Bit> b;struct Var{int first,w;};unordered_map<string,Var> id;string phid;bool SE=getenv("SETTLED")!=nullptr;vector<Bit*> tl;long nx=0;auto edge=[](long k){return 1000000ull+5000000ull*(k/2)+((k&1)?4999500ull:2999500ull);};int depth=0,dut=-1;u64 now=0,ps=0,tt[4]={0};int ph=0;
  while(fgets(l,sizeof l,f)){ if(l[0]=='$'){ if(!strncmp(l,"$scope",6)){depth++;char k[64],n[4096];sscanf(l,"$scope %63s %4095s",k,n);if(!strcmp(n,"dut")&&dut<0)dut=depth;}
      else if(!strncmp(l,"$upscope",8)){if(depth==dut)dut=-2;depth--;}
      else if(!strncmp(l,"$var",4)){char k[64],i[64],n[8192];int w;char r[64]="";sscanf(l,"$var %63s %d %63s %8191s %63s",k,&w,i,n,r);string s=n;if(!strcmp(n,"ph")&&dut==-1)phid=i;
        if(depth==dut&&!id.count(i)){if(s[0]=='\\')s=s.substr(1);Var v{(int)b.size(),w};int hi=w-1,lo=0;bool rng=sscanf(r,"[%d:%d]",&hi,&lo)==2;for(int q=0;q<w;q++){Bit x;x.n=(w>1||rng)?s+"["+to_string(hi-q)+"]":(r[0]=='['?s+r:s);b.push_back(x);}id[i]=v;}}
      continue;}
    if(l[0]=='#'){now=strtoull(l+1,0,10);if(SE&&now>=edge(nx)){while(now>=edge(nx))nx++;for(auto x:tl){x->m=false;if((x->v=='0'||x->v=='1')&&(x->s=='0'||x->s=='1')&&x->v!=x->s)x->t[ph]++;x->s=x->v;}tl.clear();}continue;}
    auto set=[&](Bit&x,char v){if(v==x.v)return;if(x.v=='1'){u64 s=max(x.last,ps);x.h[ph]+=now-s;}if((v=='0'||v=='1')&&(x.v=='0'||x.v=='1')&&!SE)x.t[ph]++;if(SE&&!x.m){x.m=true;tl.push_back(&x);}x.v=v;x.last=now;};
    char*val,*i;int n;if(l[0]=='b'){val=l+1;i=strchr(l,' ');n=i-val;i++;}else if(strchr("01xz",l[0])){val=l;n=1;i=l+1;}else continue;i[strcspn(i,"\n")]=0;
    if(phid==i){int p=0;for(int k=0;k<n;k++)p=p*2+(val[k]=='1');if(p!=ph){for(auto&x:b)if(x.v=='1')x.h[ph]+=now-max(x.last,ps);tt[ph]+=now-ps;ps=now;ph=p;}continue;}
    auto q=id.find(i);if(q==id.end())continue;Var v=q->second;for(int k=0;k<v.w;k++){int d=k-(v.w-n);set(b[v.first+k],d>=0?val[d]:(val[0]=='1'?'0':val[0]));}}
  for(auto&x:b)if(x.v=='1')x.h[ph]+=now-max(x.last,ps);tt[ph]+=now-ps;
  FILE*o=fopen(a[2],"w");fprintf(o,"# %llu %llu\n",tt[1],tt[2]);for(auto&x:b)fprintf(o,"%s %ld %.4f %ld %.4f\n",x.n.c_str(),x.t[1],tt[1]?(double)x.h[1]/tt[1]:0.,x.t[2],tt[2]?(double)x.h[2]/tt[2]:0.);fclose(o);}
