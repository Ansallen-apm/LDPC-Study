import numpy as np,sys
for f in sys.argv[1:]:
    a=np.array([[int(x) for x in l.split()[7:9]] for l in open(f)]);v=a[:,0]/a[:,1]
    print(f,len(v),np.histogram(v,bins=np.linspace(0,1,11))[0],'mean %.4f var %.4f binomial var %.4f sum %.0f'%(v.mean(),v.var(),(v*(1-v)).mean()/(a[0,1]-1),v.sum()))
