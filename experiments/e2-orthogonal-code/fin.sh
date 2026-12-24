python3 finalize.py codes/cand/T20_2.txt codes/C4-orth.txt
python3 finalize.py codes/cand/T22_1.txt codes/C4-orth-T22.txt
python3 finalize.py codes/cand/T28_1.txt codes/C4-strict-T28.txt
python3 finalize.py codes/cand/Z512_T20_1.txt codes/C4b-strict-Z512.txt
python3 finalize.py codes/cand/n144_T20_1.txt codes/C4-orth-n144.txt
python3 finalize.py codes/cand/Z128_T20_1.txt codes/C4-orth-Z128.txt
python3 check.py ../../sim/codes/C4.txt ../../sim/codes/C4b.txt codes/C4*.txt > check.jsonl
