#include "Vgsfc_top.h"
#include "verilated.h"
#include <random>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <algorithm>
#ifndef LW
#define LW 5
#endif
static const int Hb[2][16][2]={{{0,176},{12,239},{0,352},{24,431},{0,392},{151,409},{0,351},{9,359},{0,307},{53,329},{0,207},{18,281},{0,399},{202,457},{0,247},{36,261}},
{{99,471},{130,473},{198,435},{260,478},{215,420},{282,481},{48,396},{193,445},{273,430},{302,451},{96,379},{191,386},{244,467},{364,470},{51,382},{192,414}}};
int synd(const std::vector<int>&c,int sgn){int bad=0;for(int r=0;r<2;r++)for(int z=0;z<511;z++){int s=0;for(int t=0;t<16;t++)for(int w=0;w<2;w++)s^=c[t*511+((z+sgn*Hb[r][t][w])%511+511)%511];bad+=s;}return bad;}
Vgsfc_top*t;long cyc=0;
void half(int c){t->clk=c;t->eval();}
int main(int a,char**v){double eb=atof(v[1]);int nit=atoi(v[2]),maxf=atoi(v[3]),maxe=atoi(v[4]);int fm=atoi(v[5]);
 std::mt19937_64 g(12345+(int)(eb*1000));std::normal_distribution<double>N;t=new Vgsfc_top;
 t->rst=1;t->niter=nit;t->fmode=fm;t->ival=0;t->eival=0;for(int i=0;i<6;i++){half(0);half(1);}half(0);t->rst=0;
 double sig=std::sqrt(1.0/(2*0.875*std::pow(10,eb/10)));int fe=0,rawn=0,fr=0,sb1=0,sb2=0;long be=0,rawe=0,lat=0;int flag=0,und=0;
 for(;fr<maxf&&fe<maxe;fr++){
  std::vector<int>u(7154),c;for(auto&x:u)x=g()&1;
  for(int i=0;i<8176||c.size()<8176;i++){half(0);if(t->eooval)c.push_back(t->eodat);t->eival=i<8176;t->eisop=i==0;t->eieop=i==7153;t->eieof=i==8175;t->eidat=i<7154?u[i]:0;t->eval();half(1);cyc++;if(i>9000){puts("enc timeout");return 1;}}
  if(fr<20){sb1+=synd(c,1)>0;sb2+=synd(c,-1)>0;}
  std::vector<int>L(8176);const int M=(1<<(LW-1));
  for(int i=0;i<8176;i++){double y=(c[i]?1:-1)+sig*N(g);rawe+=(y>0)!=c[i];rawn++;double s=std::min(2047.0,std::max(-2047.0,std::floor(y*1024+.5)));L[i]=(int)std::floor(s/(4096.0/(2*M)));}
  std::vector<int>o;bool done=false,df=0;long st=cyc;int w=0;
  for(long k=0;!done;k++){half(0);if(k>400000){puts("dec timeout");return 1;}
   if(t->oval){for(int b=0;b<7;b++)o.push_back((t->odat>>b)&1);if(t->oeop){done=true;df=t->odecfail;}}
   bool s=w<1168;t->ival=s;t->isop=w==0;t->ieop=w==1167;if(s){unsigned long x=0;for(int b=0;b<7;b++)x|=((unsigned long)(L[w*7+b]&(2*M-1)))<<(b*LW);t->llr=x;w++;}
   t->eval();half(1);cyc++;}
  lat+=cyc-st;int e=0;if(o.size()!=7154){printf("bad len %zu\n",o.size());return 1;}for(int i=0;i<7154;i++)e+=o[i]!=u[i];be+=e;fe+=e>0;flag+=df;und+=(e>0&&!df);
 }
 printf("EbN0 %.2f LW %d it %d fmode %d frames %d FE %d FER %.2e BER %.2e rawBER %.3e avgcyc/frame %.0f decfail %d err&!decfail %d enc-synd-bad(+/-) %d/%d of first %d\n",eb,LW,nit,fm,fr,fe,(double)fe/fr,(double)be/fr/7154,(double)rawe/((double)fr*8176),(double)lat/fr,flag,und,sb1,sb2,std::min(fr,20));
}
