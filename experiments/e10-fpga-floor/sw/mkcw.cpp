// mkcw CODE OUT.hex: first 16 codewords of the frozen simulator's pool (encoder(64,123)), one hex line per word, bit 0 = MSB of the first digit.
#define main ldpcsim_main
#include "../../../sim/ldpcsim.cpp"
#undef main
int main(int,char**v){Code c;c.load(v[1]);c.encoder(64,123);FILE*f=fopen(v[2],"w");for(int k=0;k<16;k++){for(int i=0;i<c.N;i+=4){int x=0;for(int j=0;j<4;j++)x=x*2+c.pool[k][i+j];fprintf(f,"%x",x);}fprintf(f,"\n");}fclose(f);fprintf(stderr,"N %d rank %d\n",c.N,c.rank);}
