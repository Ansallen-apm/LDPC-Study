#!/bin/bash
# or.sh script.tcl log : OpenROAD with capped log. THR = threads
S=/tmp/claude-0/s/274633766428/scratchpad; W=$S/e6; export LD_LIBRARY_PATH=$W/mamba/envs/or/lib PYTHONHOME=$W/mamba/envs/or TCL_LIBRARY=$W/mamba/envs/or/lib/tcl8.6 QT_QPA_PLATFORM=offscreen
stdbuf -oL $W/dl/orpkg/bin/openroad -no_splash -threads ${THR:-1} -exit $1 2>&1 | grep --line-buffered -v STA-1212 | stdbuf -o0 head -c 30000000 > $2; exit ${PIPESTATUS[0]}
