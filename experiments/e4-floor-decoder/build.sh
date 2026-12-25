#!/bin/bash
# needs AVX-512 VBMI. Builds e4, unpacks lists into raw/, checks bit-exactness against the frozen simulator's MS decoder (all "mismatch" must be 0).
set -e; cd "$(dirname "$0")"; mkdir -p raw; g++ -O3 -march=native -w -o e4 src/e4.cpp; E=../e3-error-floor/data
for n in C4_ts orth_ts C4_w0 C4_wsoft orth_w0; do zcat $E/$n.txt.gz > raw/$n.txt; done
for f in data/w_*.txt.gz; do zcat $f > raw/$(basename ${f%.gz}); done
./e4 verify --code ../../sim/codes/C4.txt --specs specs2.txt --p 0.0077 --frames 250 --seed 9
