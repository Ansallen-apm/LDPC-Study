Order: `../build.sh`; `run_bsc.sh` (round 1 IS + validation MC), `run_bsc_is2.sh` (round 2 IS), `run_soft.sh`, `run_c4.sh`, `run_c4b.sh`, `run_orth.sh`; then `results.py`, `compare.py`, `cover.py`.
Lists/weights: `enumts` -> `e3 crit` -> `e3 pilot` -> `mkweights.py`. The run scripts append to data/*.jsonl: move the old files first.
The per-failure IS dumps (about 150 MB) were deleted after `data/coverage.txt` and `results.csv` were made, so results.csv must not be regenerated from this folder without rerunning IS (defensive_share would be blank).
