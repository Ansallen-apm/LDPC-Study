#!/bin/bash
# direct MC of the floor, amp 7. interleaved chunks so that both codes always have similar frame counts
cd "$(dirname "$0")/.."; for s in 501 502 503 504 505 506 507 508; do for x in E5-U E5-P22; do ./bin/e3 mc --tag $x --code codes/$x.txt --amp 7 --p 0.0050 --frames 5e6 --seed $s --list data/${x}_w7.txt --a0 0.1 --umix 0.1 --share 0.85 --out data/mc_${x}_$s.txt >> data/mc.jsonl; done; done
