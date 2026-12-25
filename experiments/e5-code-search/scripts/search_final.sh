#!/bin/bash
# commands that produced the delivered codes (time-limited: another machine gives different codes with similar counts).
# start codes: gunzip start/UT_1.txt.gz and start/P_b.txt.gz into data/ first (UT_1: 240 s run from scratch, seed 13, --w58 1 --wh 0 --btotal 6000;
cd "$(dirname "$0")/.."; S=./bin/codesearch; T22="--D 4 --T 22 --slots 0,1,2,4,5,6,8,9,11,12,13,15,16,17,19,20"; H="--w58 1 --wh 0"
$S --in data/UT_1.txt --out data/UT_2.txt $H --seed 31 --sec 240 --t0 .5 --t1 .5 --pblock 1 --blk0 146 --blk1 146 --btotal 20000 --masks 400 --cap 3000 --budget 0 > data/UT2.log 2>&1
$S --in data/P_b.txt --out data/P_c.txt $T22 $H --seed 32 --sec 200 --t0 1.5 --t1 .5 --masks 140 --budget 2 --total 1500 --k0 3 --k1 7 --fin .5 --btotal 6000 --pen 5 > data/P3.log 2>&1
$S --in data/P_c.txt --out data/P_d.txt $T22 $H --seed 33 --sec 150 --t0 .4 --t1 .4 --masks 140 --budget 0 --pblock .4 --blk0 4 --blk1 60 --btotal 10000 --cap 3000 >> data/P3.log 2>&1
