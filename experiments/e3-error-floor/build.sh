#!/bin/bash
# needs AVX-512 VBMI. Checks bit-exactness against the frozen simulator's MS decoder.
set -e; cd "$(dirname "$0")"; gunzip -kf data/*.txt.gz
g++ -O3 -march=native -w -o e3 src/e3.cpp; g++ -O3 -march=native -w -o enumts src/enumts.cpp
for b in e3_bsc e3_is2 e3_soft e3_c4 e3_c4b; do cp e3 $b; done   # names used by the run scripts
./e3 verify --code codes/F1.txt --amp 4 --p 0.005 --frames 5000; ./e3 verify --code ../../sim/codes/C4.txt --amp 7 --p 0.0075 --frames 1000
