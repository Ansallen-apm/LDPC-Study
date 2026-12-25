#!/bin/bash
# side study: a few weight-5 columns (max row weight 39)
cd "$(dirname "$0")/.."; S=${S:-./bin/codesearch}; H="--w58 1 --wx 0.01 --wmax 39 --btotal 2000 --masks 400 --cap 1000 --budget 0 --hk 16"
$S --in data/UT_2.txt --out data/M_1.txt $H --heavy 40:5 --hsec 240 --seed 51 --sec 100 --log 20 --t0 .5 --t1 .4 --pblock .3 --blk0 10 --blk1 40 > data/M.log 2>&1
$S --in data/M_1.txt --out data/M_2.txt $H --heavy 40:5 --hsec 90 --seed 52 --sec 90 --log 20 --t0 .5 --t1 .4 --pblock .3 --blk0 10 --blk1 40 >> data/M.log 2>&1
