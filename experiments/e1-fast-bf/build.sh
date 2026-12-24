#!/bin/bash
cd "$(dirname "$0")"; python3 patch.py && g++ -O3 -march=native -funroll-loops -std=c++17 -pthread -include array -w -o fastbf.new fastbf.cpp && mv fastbf.new fastbf
