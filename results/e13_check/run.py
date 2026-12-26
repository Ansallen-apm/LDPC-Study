import json,subprocess,sys
T='/tmp/claude-0/s/274633766428/scratchpad/e13/top/'
d,ld,*a=sys.argv[1:];I=json.load(open(T+d+'/info.json'));o=[]
for l in open(T+d+'/pins.txt'):
    l=l.split()
    if l[1]=='ext.ld_d' and int(l[4])%6<6-int(ld): continue
    o.append(f'{(len(l)-2)//5} '+' '.join(' '.join(l[k+3:k+5]) for k in range(2,len(l),5)))
s=f"{I['W']} {I['H']} {len(I['items'])} {len(o)}\n"+'\n'.join(f"{m['x']} {m['y']} {m['w']} {m['h']}" for m in I['items'])+'\n'+'\n'.join(o)+'\n'
print(d,'ld',ld,'args',a,'area %.3f'%(I['area']/1e6),flush=True);print(subprocess.run(['./rt',*a],input=s,capture_output=True,text=True).stdout,flush=True)
