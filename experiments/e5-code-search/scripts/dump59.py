import sys;from k23list import *
c=Code(sys.argv[1])
for T in k23(c)[0]: print(5,c.ab(T)[1],*T)
