#!/bin/bash
# needs AVX-512 VBMI
set -e; cd "$(dirname "$0")"; mkdir -p bin data; for f in e3 enumts condfail codesearch brute order schedule; do g++ -O3 -march=native -w -o bin/$f src/$f.cpp; done
