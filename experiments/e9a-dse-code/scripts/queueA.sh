#!/bin/bash
# main sweep, one thread
cd "$(dirname "$0")"
for c in P17 P15; do python3 finalize.py ${E9W:-/tmp/claude-0/s/274633766428/scratchpad/e9a}/codes/$c.txt ../codes/$c.txt; done
time python3 wf.py C4 bsc 1
for c in P20 P18 P22 C4-orth P15 P17; do python3 wf.py $c bsc 1; done
for c in C4 P20 P18 P22 C4-orth P15 P17; do python3 cl2.py $c; done
