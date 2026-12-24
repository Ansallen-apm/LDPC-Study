M="--tframes 1200 --resample 400"
(./tune.sh CL2 luts/v1_c2n.lut 4 2 0.006 900 $M --tps 0.004,0.0055,0.006 --nochan 1; ./tune.sh FL2 luts/f2.lut 146 0 0.006 500 $M --tps 0.004,0.005,0.0055) &
(./tune.sh CL1 luts/n1.lut 4 2 0.006 900 $M --tps 0.004,0.0055,0.006 --onebit 1; ./tune.sh FL1 luts/f1.lut 146 0 0.006 500 $M --tps 0.004,0.0045,0.005 --onebit 1) & wait
