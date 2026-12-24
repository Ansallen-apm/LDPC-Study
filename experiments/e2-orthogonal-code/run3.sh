until grep -q done2 logs/run2.log; do sleep 5; done
eval "$(sed -n '/^S=/,/^code()/p' run.sh)"
st(){ sim $1__stale_$2 $3 $4 $5 --slots $6 --T $7 --D $8 "${@:9}"; }
for p in 0.0075 0.0078; do st bsc_$p T20_D4T16 codes/C4-orth.txt 20000 20 $S16 16 4 --p $p; st bsc_$p T20_D6T20 codes/C4-orth.txt 20000 20 $P5 20 6 --p $p; st bsc_$p T20_D6T16 codes/C4-orth.txt 20000 20 $S16 16 6 --p $p; done
for p in 0.004 0.006; do st bsc_$p T20_D4T16 codes/C4-orth.txt 4000 20 $S16 16 4 --p $p; st bsc_$p T20_D6T16 codes/C4-orth.txt 4000 20 $S16 16 6 --p $p; st bsc_$p T20_D6T20 codes/C4-orth.txt 4000 20 $P5 20 6 --p $p; st bsc_$p C4_D6T16 codes/C4-reord-D6.txt 4000 20 $S16 16 6 --p $p; done
sim bsc_0.0075__n144 codes/C4-orth-n144.txt 20000 20 --p 0.0075
sim bsc_0.0082__n144 codes/C4-orth-n144.txt 8000 20 --p 0.0082
echo done3
