"""extra tlc_MSB points so that FER 1e-4 is bracketed for P20 and P18"""
from lib import *
for n,r in(('P20',.0178),('P18',.0159)): mc(n,'tlc_MSB',r,2e6,9001,errs=80,tmax=300,file='wf.jsonl',grp='deep')
