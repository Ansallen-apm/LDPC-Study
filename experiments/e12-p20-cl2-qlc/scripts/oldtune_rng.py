"""Shows the seeding fault of tuneMain (E1 fastbf.cpp, used for all earlier CL2 tables): noise of consecutive tuning frames, BSC 0.6 %, seed 7."""
M=(1<<64)-1;G=0x9E3779B97F4A7C15;N=37376
def nxt(s):
    s=(s+G)&M;z=s;z=((z^z>>30)*0xBF58476D1CE4E5B9)&M;z=((z^z>>27)*0x94D049BB133111EB)&M;return s,z^z>>31
def frame(f,p=.006):
    s=(7*77777+G*(f+1))&M;s,_=nxt(s);e=set()
    for i in range(N):
        s,v=nxt(s)
        if (v>>32)>=(1-p)*4294967295: e.add(i)
    return e
a=[frame(f) for f in range(4)];print('errors per frame',[len(x) for x in a])
for f in range(3): print(f'frame {f+1} shifted by one position vs frame {f}: common errors',len({i+1 for i in a[f+1]}&a[f]),'of',len(a[f]))
