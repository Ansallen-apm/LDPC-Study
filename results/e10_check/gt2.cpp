// reduced gentest: rate, lag chi2 (fixed / centred on observed rate), gap chi2 (fixed / centred). ctl=1: non-Speck control random numbers
#include "model.h"
#include <cmath>
static double gq(double a,double x){double z=(pow(x/a,1/3.)-(1-1/(9*a)))/sqrt(1/(9*a));return .5*erfc(z/sqrt(2.));} // Wilson-Hilferty, x=chi2/2,a=df/2
int main(int ac,char**av){string root=av[1],cn=av[2];double p=atof(av[3]);long F=atof(av[4]);Code c;c.load(codefile(cn.c_str(),root.c_str()).c_str(),0);string t=root+"/experiments/e10-fpga-floor/tables/"+cn;RunCfg r;r.seed(atoll(av[5]));r.setp(p);
 Gen10 g(c,(t+".banks").c_str(),(t+".cw.hex").c_str());g.cfg(r);const int N=c.N;vector<u64> lag(1025),gap(N+1);double ones=0;vector<int> q;
 for(long f=0;f<F;f++){g.frame(f);q.clear();for(int i=0;i<N/64;i++){u64 d=g.e[i];while(d){q.push_back(i*64+__builtin_ctzll(d));d&=d-1;}}ones+=q.size();for(size_t i=0;i<q.size();i++){if(i)gap[q[i]-q[i-1]-1]++;for(size_t j=i+1;j<q.size()&&q[j]-q[i]<=1024;j++)lag[q[j]-q[i]]++;}}
 double ph=ones/(F*(double)N),out[4],mx=0;for(int m=0;m<2;m++){double P=m?ph:p,x=0,y=0;for(int L=1;L<=1024;L++){double e=F*(double)(N-L)*P*P,z=(lag[L]-e)/sqrt(e);x+=z*z;if(m&&fabs(z)>fabs(mx))mx=z;}for(int d=0;d<800;d++){double e=F*(double)(N-1-d)*P*P*pow(1-P,d),z=(gap[d]-e)/sqrt(e);y+=z*z;}out[2*m]=gq((1024-m)/2.,x/2);out[2*m+1]=gq((800-m)/2.,y/2);}
 printf("%s %s seed %s frames %ld rate_z %.2f | lag fixed %.4f centred %.4f max_z %.2f | gap fixed %.4f centred %.4f\n",CTL?"CONTROL":"SPECK",cn.c_str(),av[5],F,(ones-F*(double)N*p)/sqrt(F*(double)N*p*(1-p)),out[0],out[2],mx,out[1],out[3]);}
