#!/bin/bash
# needs AVX-512 VBMI; binaries go to $E9W/bin
set -e; cd "$(dirname "$0")/../src"; W=${E9W:-/tmp/claude-0/s/274633766428/scratchpad/e9a}; mkdir -p $W/{bin,out,ch,raw,log,codes}
for f in codesearch schedule enumts condfail e9; do g++ -O3 -march=native -w -o $W/bin/$f $f.cpp; done; cp $W/bin/codesearch $W/bin/codesearch6
g++ -O3 -march=native -funroll-loops -std=c++17 -pthread -include array -w -o $W/bin/fastbf fastbf.cpp
