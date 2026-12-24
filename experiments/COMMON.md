# Shared rules for experiments E1-E3

- Assumptions: 4KB payload, rate ~0.89, dv=4, ASIC target. Focus: TLC and QLC.
- Baseline code `sim/codes/C4.txt` (16x146, Z=256). Baseline decoder D-hw: layered NMS, 4-bit message, 6-bit posterior,
  0.75 scaling, 20 iterations: `--dec nms --qm 4 --qp 6 --amp 7 --iters 20`.
- Channels: `sim/channels/*.dmc` from `sim/channels.py` (`--chan file --dmc ...`), listed in `sim/channels/index.csv`.
  Names: `{tlc_MSB,tlc_CSB,tlc_LSB,qlc_b0,qlc_b3}_{g,t6}_r{1,3}_{page RBER}`; retention: `..._ret{S}_{stale,llrfix,recal}`.
  They are SYNTHETIC. Never describe a result as valid for a real device. For Student-t (t6) use the same file convention.
- `sim/ldpcsim.cpp` is shared and FROZEN: never edit it. Copy it into your own experiment folder and change the copy.
  A copy with the same options must reproduce the original's numbers before you trust it.
- Use random codewords. Tune with seed 7, report with a different seed. Report frames, frame errors and 95% CI (Clopper-Pearson).
  Points with <30 errors are indicative only; 0 errors means FER < 3/frames.
- State clearly: measured / modelled / assumed. Negative results are results. No claim about error floor beyond the FER actually measured.
- CPU: 4 cores shared. E1 may use 2 threads, E2 1, E3 1. Run long jobs in the background; keep single runs around a minute where possible.
- Do not run git commands; do not publish anything. Write reports in Traditional Chinese (English technical terms).
