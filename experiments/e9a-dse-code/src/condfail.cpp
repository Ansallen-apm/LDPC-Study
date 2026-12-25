// P(decoder fails | the 5 bits of a (5,8) set are wrong, all other bits BSC(p)), n decodes per set. usage: condfail run --code --list --amp --p --n --out [--num ..]
#include "fast.h"
#include "mix.h"
#include <fstream>
int main(int ac,char**av){Args a(ac,av);Code c;c.load(a.s("code",""));int amp=a.i("amp",7),num=a.i("num",12),iters=a.i("iters",20),qp=a.i("qp",6),qm=a.i("qm",4),n=a.i("n",32);string in=a.s("list",""),out=a.s("out","");int want=a.i("b",8);u64 seed=a.f("seed",7);FChan f(makeChan(a),amp,(1<<(qm-1))-1);a.check();
  c.encoder(64,123);FastMS d(c,qp,qm,num,iters);Sampler S(c,f);Xo g(seed,31);ifstream fi(in);FILE*fo=fopen(out.c_str(),"w");string l;double tot=0;long ns=0;
  while(getline(fi,l)){stringstream s(l);int x,b;s>>x>>b;if(x!=5||b!=want)continue;vector<int>t(5);for(int&v:t)s>>v;int nf=0;for(int r=0;r<n;r++){int sh=g.next()%c.Z;S.word(g);S.noise(g);size_t k=0;vector<int> q;for(int v:t)q.push_back(v/c.Z*c.Z+(v+sh)%c.Z);for(auto&e:S.ev)if(find(q.begin(),q.end(),e.first)==q.end())S.ev[k++]=e;S.ev.resize(k);for(int v:q)S.ev.push_back({v,(u8)f.good[1-S.bit(v)]});S.loadL(d);Res o=d.run();nf+=!o.ok||S.wrong(d);}
    fprintf(fo,"5 %d %d %d %d %d %d %d %d\n",want,t[0],t[1],t[2],t[3],t[4],nf,n);tot+=(double)nf/n;ns++;}
  fclose(fo);printf("{\"sets\":%ld,\"sum_condfail\":%.1f,\"mean\":%.4f,\"fer_58_union\":%.4g}\n",ns,tot,tot/ns,tot*c.Z*pow(f.ch.rber,5));}
