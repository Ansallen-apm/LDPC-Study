"""average u8 iterations of every code at fixed BSC RBERs. usage: avg.py seed code..."""
import sys;from lib import *
for n in sys.argv[2:]:
    for r in(.002,.004,.006): mc(n,'bsc',r,50000,int(sys.argv[1]),'u8',file='avg.jsonl',grp='avg')
