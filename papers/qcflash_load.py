import sys,openpyxl,numpy as np
from concurrent.futures import ProcessPoolExecutor
def f(p):
    wb=openpyxl.load_workbook(p,read_only=True,data_only=True);o=[]
    for ws in wb: o.append((ws.title,[r for r in ws.iter_rows(values_only=True)]))
    return p,o
import pickle
for p in sys.argv[1:-1]:
    p,o=f(p)
    print(p.split('/')[-1],[(t,len(r),len(r[0]) if r else 0) for t,r in o]);[print(t,r[:4]) for t,r in o]
    pickle.dump(o,open(sys.argv[-1]+'/'+p.split('/')[-1]+'.pkl','wb'))
