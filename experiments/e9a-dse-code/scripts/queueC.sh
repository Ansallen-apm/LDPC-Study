#!/bin/bash
# usage: queueC.sh pid_to_wait_for : runs jobs from jobs.txt (one per line), shared by the workers through a lock file
W=${E9W:-/tmp/claude-0/s/274633766428/scratchpad/e9a}; cd "$(dirname "$0")"
while kill -0 "$1" 2>/dev/null; do sleep 5; done
while true; do J=$(flock $W/jobs.lock bash -c "head -n 1 $W/jobs.txt; sed -i 1d $W/jobs.txt"); [ -z "$J" ] && { sleep 15; [ -f $W/stop ] && exit; continue; }; echo "$(date -u +%T) $J"; python3 $J; done
