# usage: run.sh ; single thread; report seed 2026, common random numbers, fixed frame count (no early stop)
S=../../sim/channels; P5=0,1,2,3,5,6,7,8,10,11,12,13,15,16,17,18; S16=$(seq -s, 0 15); S32=$(seq -s, 0 2 30)
sim(){ # tag code frames iters extra...
  t=$1;c=$2;n=$3;i=$4;shift 4;[ -s runs/$t.json ]&&return
  ./ldpcsim_e2 sim --code $c --dec nms --qm 4 --qp 6 --amp 7 --iters $i --frames $n --errs 100000000 --threads 1 --seed 2026 --paired 1 --tag $t --flog runs/$t.err "$@" > runs/$t.tmp && mv runs/$t.tmp runs/$t.json; }
C4=../../sim/codes/C4.txt
code(){ case $1 in C4) echo $C4;; T20) echo codes/C4-orth.txt;; T22) echo codes/C4-orth-T22.txt;; T28) echo codes/C4-strict-T28.txt;; Z128) echo codes/C4-orth-Z128.txt;; Z512) echo codes/C4b-strict-Z512.txt;; C4b) echo ../../sim/codes/C4b.txt;; n144) echo codes/C4-orth-n144.txt;; T20D6) echo codes/C4-orth-D6order.txt;; esac; }
for p in 0.0075 0.0078; do for c in C4 T20 T22 T28; do sim bsc_${p}__$c $(code $c) 30000 20 --p $p; done; done
# 3 reads, t10 (main) : both codes, 4 pages
for pg in tlc_CSB tlc_MSB qlc_b0 qlc_b3; do for r in 0.0145 0.0150 0.0155; do
  [ $pg = qlc_b3 -a $r = 0.0145 ]&&continue; [ $pg != qlc_b3 -a $r = 0.0155 ]&&continue
  n=25000;for c in C4 T20; do sim ${pg}_t10_r3_${r}__$c $(code $c) $n 20 --chan file --dmc dmc/${pg}_t10_r3_$r.dmc; done; done; done
# 1 read (Gaussian pages)
for pg in tlc_CSB tlc_MSB qlc_b0 qlc_b3; do for r in 0.0075 0.0080; do n=25000;[ $r = 0.0080 ]&&n=5000
  for c in C4 T20; do sim ${pg}_g_r1_${r}__$c $(code $c) $n 20 --chan file --dmc $S/${pg}_g_r1_$r.dmc; done; done; done
# pipeline without stalls on C4 (stale reads, delta write-back): D=4,6 F=1 ; F=2 (own layers every 2 cycles) D=4,6 ; and 20-cycle period
st(){ sim $1__stale_$2 $3 $4 $5 --slots $6 --T $7 --D $8 "${@:9}"; }
for p in 0.0075 0.0078; do
 st bsc_$p C4_D4T16 codes/C4-reord-D4.txt 20000 20 $S16 16 4 --p $p
 st bsc_$p C4_D4T16_it30 codes/C4-reord-D4.txt 20000 30 $S16 16 4 --p $p
 st bsc_$p C4_D4T20 codes/C4-reord-D4.txt 20000 20 $P5 20 4 --p $p
 st bsc_$p C4_D6T16 codes/C4-reord-D6.txt 20000 20 $S16 16 6 --p $p
 st bsc_$p C4_F2D4 codes/C4-reord-D2.txt 20000 20 $S32 32 4 --p $p
 st bsc_$p C4_F2D6 codes/C4-reord-D3.txt 20000 20 $S32 32 6 --p $p
 sim bsc_${p}__T20D6 codes/C4-orth-D6order.txt 20000 20 --p $p
done
for r in 0.0145 0.0150; do st tlc_CSB_t10_r3_$r C4_D4T16 codes/C4-reord-D4.txt 20000 20 $S16 16 4 --chan file --dmc dmc/tlc_CSB_t10_r3_$r.dmc
 st tlc_CSB_t10_r3_$r C4_D4T16_it30 codes/C4-reord-D4.txt 20000 30 $S16 16 4 --chan file --dmc dmc/tlc_CSB_t10_r3_$r.dmc;done
# low-RBER iteration counts (throughput)
for p in 0.004 0.006; do for c in C4 T20; do sim bsc_${p}__$c $(code $c) 4000 20 --p $p; done
 st bsc_$p C4_D4T16 codes/C4-reord-D4.txt 4000 20 $S16 16 4 --p $p; st bsc_$p C4_F2D4 codes/C4-reord-D2.txt 4000 20 $S32 32 4 --p $p; done
for p in 0.0075 0.0078; do for c in Z128 C4b Z512 n144; do sim bsc_${p}__$c $(code $c) 20000 20 --p $p; done; done
# Gaussian 3-read cross-check, one page
for r in 0.0160 0.0170; do for c in C4 T20; do sim tlc_CSB_g_r3_${r}__$c $(code $c) 10000 20 --chan file --dmc $S/tlc_CSB_g_r3_$r.dmc; done; done
echo done
