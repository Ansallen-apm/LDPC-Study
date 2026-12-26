import re,sys,collections
t=open(sys.argv[1]).read(); n=[0]; bad=collections.Counter()
for m in re.finditer(r'pin \((\S+?)\) \{ direction : input;.*',t):
    for q in re.findall(r'timing \(\) \{ related_pin : "clk"; timing_type : (\w+); rise_constraint \(tk\) \{ values \((.*?)\); \}',m[0]):
        v=[float(x) for x in re.findall(r'-?\d+\.\d+',q[1])]
        if any(x<-5000 for x in v): bad[(m[1].split('[')[0],q[0],'mixed' if not all(x<-5000 for x in v) else 'all')]+=1
print(sys.argv[1].split('/')[-1],dict(bad))
def r(m): n[0]+=1; return m[1]+'}'
t=re.sub(r'(pin \(iso\) \{ direction : input; max_transition : 320; capacitance : [\d.]+; )timing.*',r,t); print('iso pins',n[0]); open(sys.argv[2],'w').write(t)
