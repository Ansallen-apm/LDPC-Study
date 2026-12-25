#!/bin/bash
# additions requested after E4 (PREREG record 5), then the preregistered amp-5 IS
cd "$(dirname "$0")/.."; python3 scripts/wf_u8.py 1e5 2027
for x in E5-P22 E5-U; do ./bin/e4 mc --tag u8_floor --code codes/$x.txt --specs specs_u8.txt --only u8 --p 0.0055 --frames 6e6 --seed 511 --out data/mcu8_$x.txt >> data/mc_u8.jsonl; done
for x in E5-U E5-P22; do ./scripts/floor.sh codes/$x.txt $x 5 0.0050 1e5; done; echo done
