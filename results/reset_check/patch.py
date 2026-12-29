import re
C='''std::mt19937 rg(getenv("RS")?atoi(getenv("RS")):1);auto ev=[](const char*e,int d){return getenv(e)?atoi(getenv(e)):d;};const int RL=ev("RL",-1),IR=ev("IR",2);long badr=0,hang=0,nrst=0,midrun=0;'''
def go(k):
    f=f'h/tb/tb_{k}.cpp'; t=open(f).read(); t=t.replace('#include <map>','#include <map>\n#include <random>',1)
    t=t.replace('int main(int ac,char**av){','int main(int ac,char**av){Verilated::randReset(2);Verilated::randSeed(getenv("RS")?atoi(getenv("RS")):1);',1)
    r='t.rst=1;'; assert t.count(r)==1; t=t.replace(r,C+r)
    a='tick();tick();t.rst=0;'; assert t.count(a)==1; t=t.replace(a,'if(!IR)t.rst=0;for(int i=0;i<IR;i++)tick();t.rst=0;')
    w='while(t.busy)tick();'; assert t.count(w)==1; t=t.replace(w,'while(t.busy&&cyc-c0<20000)tick();if(t.busy){hang++;t.rst=1;tick();tick();tick();t.rst=0;}')
    ld={'bf':'t.clr=1;tick();t.clr=0;int nb=rg()%2?(c.nb+pc-1)/pc:rg()%20;for(int g=0;g<nb;g++){t.ld=1;t.ld_g=g;for(int i=0;i<pc*Z/32;i++)t.ld_d[i]=rg()&rg()&rg();tick();}bool hold=rg()%4==0;if(!hold){t.ld=0;tick();tick();}',
        'ms':'int nb=rg()%2?(c.nb+pc-1)/pc:rg()%20;for(int g=0;g<nb;g++){t.ld_m=1;t.ld_s=1;t.ld_w=0;t.ld_g=g;for(int i=0;i<pc*Z/32;i++)t.ld_d[i]=rg()&rg()&rg();tick();}bool hold=rg()%4==0;if(!hold){t.ld_m=t.ld_s=0;tick();}'}[k]
    off={'bf':'t.ld=0;','ms':'t.ld_m=t.ld_s=0;'}[k]
    ab='if(RL>=0){'+ld+'if(!hold&&rg()%8){t.start=1;tick();t.start=0;int n=rg()%80;for(int i=0;i<n;i++)tick();}midrun+=t.busy;t.rst=RL>0;for(int i=0;i<RL;i++)tick();'+off+'t.rst=0;nrst++;t.eval();badr+=RL>0&&(t.busy||t.ok);}'
    p={'bf':'auto s=frame(c,p,seed,f,x);','ms':'t.max_slots=20*NS;nb++;'}[k]; assert t.count(p)==1; t=t.replace(p,p+ab)
    q='printf("{\\"dec\\"'; assert t.count(q)==1; t=t.replace(q,'printf("RST resets %ld busy_at_reset %ld status_bad %ld hang %ld | ",nrst,midrun,badr,hang);'+q)
    t=t.replace('puts("}}");return bad','puts("}}");return hang||badr||bad'); open(f,'w').write(t)
go('bf');go('ms')
