. $W/env.sh
export RLIM=bf_synd.q:950,bf_slice.flip:1150,ld:1500 RUSE=.33,.225 RLB=rdlane.q:12,sellane.q:60 GRCWL=.6 GRHOT=1
$PY $X/scripts/rtop.py . bp8d g4.32_12.96t --out _i4 --skew "$SK" --opt 3 --hm 20 > log/i4_bf.log 2>&1
