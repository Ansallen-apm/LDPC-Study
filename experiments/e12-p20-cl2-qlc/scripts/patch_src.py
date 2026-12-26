#!/usr/bin/env python3
"""Turns E9a's copy of fastbf.cpp into src/bf12.cpp: adds the commands tune12 (racing hill climbing on common random frames) and multi
(many tables on the same frames, paired statistics, u8 on frames that a table leaves unsolved, optional comparison with BfRef). Decoder core untouched."""
import os
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));s=open(H+'/src/fastbf.cpp').read()
def rep(a,b):
    global s;assert s.count(a)==1,(s.count(a),a);s=s.replace(a,b)
rep('grpSum+=gc;int w=rw;','grpSum+=gc;gcl=gc;int w=rw;')
rep('bool trace=false;vector<vector<int>> grp;','bool trace=false;vector<vector<int>> grp;long gcl=0;')
rep('int main(int ac,char**av){ if(ac<2)','#include "bf12.inc"\nint main(int ac,char**av){ if(ac<2)')
rep('  TuneArg ta(a);a.check();','  T12 t12(a);TuneArg ta(a);a.check();')
rep('  if(cmd=="tune"){','  if(cmd=="tune12"){tune12(c,g,prog,t12,pc,lat,seed);return 0;}\n  if(cmd=="multi"){multi(c,g,ch,big,cdf,t12,pc,lat,maxf,seed);return 0;}\n  if(cmd=="sweep1"){sweep1(c,g,prog,t12,pc,lat,seed);return 0;}\n  if(cmd=="tune"){')
open(H+'/src/bf12.cpp','w').write(s)
