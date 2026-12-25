#!/bin/bash
# tighter pipelines, then soft-read waterfalls
W=${E9W:-/tmp/claude-0/s/274633766428/scratchpad/e9a}; while pgrep -f codesearch6 > /dev/null; do sleep 3; done; cd $W
s(){ seq -s, 0 1 $1; }
an(){ ./bin/codesearch6 --out codes/$1_0.txt --mb $2 --nb $3 --D 4 --T $4 --slots $5 --seed 47 --sec 2 --inisec 3 --allow6 1 --anneal6 240 2>&1 | grep -a "init\|out"; 
  C="--D 4 --T $4 --slots $5 --w58 1 --wh 0 --seed 47"; ./bin/codesearch --in codes/$1_0.txt --out codes/$1_1.txt $C --sec 80 --log 60 --t0 .3 --t1 .3 --pblock 1 --blk0 999 --blk1 999 --btotal 10000 --masks 300 --cap 2000 --budget 0 > log/$1.log 2>&1 && ./bin/codesearch --in codes/$1_1.txt --out codes/$1.txt $C --sec 40 --t0 .5 --t1 .3 --masks 60 --budget 0 >> log/$1.log 2>&1; echo $1 $(tail -n 1 log/$1.log | cut -c1-200); }
an P17b 17 147 17 $(s 16)
an P16b 16 146 18 0,1,2,3,4,5,6,7,9,10,11,12,13,14,15,16
cd "$(dirname "$0")"; cd /home/user/ldpc-study/experiments/e9a-dse-code/scripts
for c in C4 P20 P18 P22 C4-orth P15; do python3 wf.py $c tlc_MSB 1; done
