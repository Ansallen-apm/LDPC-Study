#!/bin/bash
# needs AVX-512 VBMI. Binaries go to $E12W/bin
set -e; H=$(cd "$(dirname "$0")/.."; pwd); W=${E12W:-/tmp/claude-0/s/274633766428/scratchpad/e12}; mkdir -p $W/{bin,raw,ch,log,out}; python3 $H/scripts/patch_src.py; cd $H/src
g++ -O3 -march=native -funroll-loops -std=c++17 -pthread -include array -w -o $W/bin/bf12 bf12.cpp
g++ -O3 -march=native -w -o $W/bin/e9 e9.cpp; g++ -O3 -march=native -std=c++17 -w -o $W/bin/cascade9 cascade9.cpp
