cd /tmp/claude-0/s/274633766428/scratchpad/build/gsfc_own
for l in 5 4; do for e in 3.6 3.8 4.0 4.2; do ./o$l/Vgsfc_top $e 20 1500 50 1; done; done
./o5/Vgsfc_top 4.0 10 1500 50 0
./o5/Vgsfc_top 4.0 10 1500 50 1
