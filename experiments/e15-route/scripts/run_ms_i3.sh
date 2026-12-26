. $W/env.sh
export RLIM=ld:1700,orlane.q:1450,ms_cnu.l:2000,ms_colsel.q:900 RUSE=.33,.225 RLB=ms_cnu.l:20,ms_cnu.wr:35,ms_cmem.rd:25,ms_colsel.q:25 GRCWL=.6 GRHOT=1 GRDEN=.5
$PY $X/scripts/rtop.py . p4f4d g1.08_9.72w --out _i3 --hm 12 --ldskew HB4xp67,HB4xp67,BUFx8 > log/i3_ms.log 2>&1
