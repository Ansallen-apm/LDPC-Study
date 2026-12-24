"""Builds fastbf.cpp = verbatim copy of ../../sim/ldpcsim.cpp + the E1 additions (LB decoder, pair mode, tune mode)."""
import os,re
d=os.path.dirname(os.path.abspath(__file__));s=open(d+'/../../sim/ldpcsim.cpp').read()
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a);s=s.replace(a,b)
rep('int main(int ac,char**av){',open(d+'/lutbf.inc').read()+'\nint main(int ac,char**av){')
rep('if(g.dec=="spa")d=new SPA(c,g);','if(g.dec=="lut")d=new LB(c,g,prog,pc,lat);else if(g.dec=="spa")d=new SPA(c,g);')
rep('string tag=a.s("tag","");a.check();','string tag=a.s("tag","");\n  Prog prog;string lf=a.s("lut","");if(lf.size())prog.load(lf);int pc=a.i("pc",1),lat=a.i("lat",0),pair=a.i("pair",0);\n  TuneArg ta(a);a.check();')
rep('atomic<long> next{0}','if(cmd=="tune"){tuneMain(c,g,prog,ta,pc,lat,cdf[0],ch.q,seed,nth);return 0;}\n  Cfg g2=g;g2.dec="nms";g2.iters=20;g2.qm=4;g2.qp=6;g2.num=12;g2.off=0;g2.flood=g2.single=g2.scms=0;g2.thr.clear();g2.rec.clear();for(int i=0;i<ch.q;i++){int v=lround(ch.llr[i]*7/big);if(!v)v=ch.llr[i]>=0?1:-1;g2.llr[i]=max(-7,min(7,v));}\n  vector<atomic<long>> J(pair?(g.iters+2)*22:0);for(auto&h:J)h=0;\n  atomic<long> next{0}')
rep('ds.push_back(d);}','ds.push_back(d);} vector<Dec*> d2;if(pair)for(int t=0;t<nth;t++)d2.push_back(new MS(c,g2));')
rep('Res o=ds[t]->run(sym.data(),r.next());','u64 ds_=r.next();Res o=ds[t]->run(sym.data(),ds_);\n        if(pair){Res q=d2[t]->run(sym.data(),ds_);bool bad2=!q.ok;for(int i=0;i<c.N&&!bad2;i++)bad2=d2[t]->hd[i]!=x[i];J[(o.ok?o.it:g.iters+1)*22+(bad2?21:q.it)]++;}\n        ')
rep('printf("]}\\n");}','printf("],\\"hist\\":[");for(int i=0;i<=g.iters;i++)printf("%s%ld",i?",":"",hist[i].load());printf("]");\n  if(pair){printf(",\\"joint\\":[");bool f=1;for(size_t i=0;i<J.size();i++)if(J[i]){printf("%s[%zu,%zu,%ld]",f?"":",",i/22,i%22,J[i].load());f=0;}printf("]");} printf("}\\n");}')
rep('c.encoder(64,123);int er','loadPool(c,a.s("code","code.txt"));int er')
rep('rotw(&L[e.c*Z],t,e.s,Z);}}}\n      if(g.flood)','rotw(&L[e.c*Z],t,e.s,Z);}} if(layerStat){for(int i=0;i<c.N;i++)hd[i]=L[i]<0;if(synd()){layerSum+=(it-1)*c.mb+r+1;return{it,true};}}}\n      if(g.flood)')
rep('struct Res{int it;bool ok;};','struct Res{int it;bool ok;};static bool layerStat=false;static atomic<long> layerSum{0};')
rep('Prog prog;string lf','layerStat=a.i("layerstat",0);Prog prog;string lf')
rep('printf("],\\"hist','printf("],\\"avgcyc\\":%.3f,\\"avglay\\":%.3f,\\"hist',1) if 0 else rep('printf("],\\"hist\\":[");','printf("],\\"avggrp\\":%.3f,\\"avglay\\":%.3f,\\"hist\\":[",(double)grpSum/done,(double)layerSum/done);')
open(d+'/fastbf.cpp','w').write(s)
