# points that ended below 100 errors: repeat with 45000 frames (same seed, so frames 0..24999 are identical)
eval "$(sed -n '/^S=/,/^code()/p' run.sh)"
for cc in C4 T20; do for pg in tlc_CSB tlc_MSB qlc_b0 qlc_b3; do r=${pg}_g_r1_0.0075; rm -f runs/${r}__$cc.json; sim ${r}__$cc $(code $cc) 45000 20 --chan file --dmc $S/$r.dmc; done; done
for cc in Z128 Z512 C4b; do rm -f runs/bsc_0.0075__$cc.json; sim bsc_0.0075__$cc $(code $cc) 30000 20 --p 0.0075; done
echo done2
