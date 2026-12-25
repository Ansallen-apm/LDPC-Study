"""Heuristic estimate of the smallest reachable count (first moment, Poisson, independent structures). NOT a proof.
ln E[#codes with <=x bad orbits] = S - (mu - x + x ln(x/mu)), S = ln(#labelled girth-8 codes with one gauge per column).
usage: first_moment.py mb nb Z dv mu_total harmful_fraction"""
import sys
from math import log,lgamma,comb
mb,nb,Z,dv=map(int,sys.argv[1:5]);mu,frac=float(sys.argv[5]),float(sys.argv[6])
npair=comb(mb,2);lam=nb*comb(dv,2)/npair                      # columns per row pair
c4=npair*lam**2/2/Z; c6=comb(mb,3)*lam**3/Z                    # expected 4-/6-cycle orbits of a random code
shift=nb*(dv-1)*log(Z); mask=nb*log(comb(mb,dv))-lgamma(nb+1); S=shift+mask-c4-c6
def solve(m,S):
    if m<=S: return 0.
    lo,hi=0.,m
    for _ in range(100):
        x=(lo+hi)/2
        if m-x+(x*log(x/m) if x else 0)>S: lo=x
        else: hi=x
    return hi
print(f'columns/row pair {lam:.2f}; random 6-cycle orbits {c6:.0f}; entropy {S:.0f} nats (shifts {shift:.0f}, masks {mask:.0f})')
print(f'mu(total)={mu:.0f}: first-moment lower estimate {solve(mu,S):.0f}, shifts only {solve(mu,S-mask):.0f}; mu(harmful)={mu*frac:.0f}: {solve(mu*frac,S):.0f}, shifts only {solve(mu*frac,S-mask):.0f}')
