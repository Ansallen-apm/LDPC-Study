# own router on the final segments: own net dump, every net of the finished database
import json,subprocess,sys
S='/tmp/claude-0/s/274633766428/scratchpad/';
for k,d in (('bp','bp8d/g4.32_12.96t'),('ms','p4f4d/g1.08_9.72w')):
    I=json.load(open(S+'e15/top/'+d+'/info.json')); o=[]
    for l in open(S+'e15chk/'+k+'.nets'):
        l=l.split(); c=[float(x)/1e3 for x in l[2:]]
        if len(c)>=4: o.append(f'{len(c)//2} '+' '.join(map(str,c)))
    s=f"{I['W']} {I['H']} {len(I['items'])} {len(o)}\n"+'\n'.join(f"{m['x']} {m['y']} {m['w']} {m['h']}" for m in I['items'])+'\n'+'\n'.join(o)+'\n'
    for g in ('8',):
        for u in (('.2','.15'),('.31','.21')):
            print(k,g,u,flush=True); print(subprocess.run(['./rt',g,'40',*u,'1'],input=s,capture_output=True,text=True,cwd=S+'e15chk').stdout,flush=True)
