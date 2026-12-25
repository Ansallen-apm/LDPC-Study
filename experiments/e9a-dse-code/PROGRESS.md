# E9a PROGRESS
- Work dir /tmp/claude-0/s/274633766428/scratchpad/e9a (bin, codes, log, ch, out). Results are appended to data/*.jsonl.
- Workers: scripts/queueA.sh (BSC waterfalls, CL2), queueB.sh (tlc waterfalls), then 2x queueC.sh takes jobs from W/jobs.txt (append lines to add work; touch W/stop to end).
- 12:12 codes done, HANDOFF v2. Tables: scripts/summ.py. Floor runs: scripts/floor.py -> data/floor.jsonl, data/small_sets.jsonl.
- 13:05 jobs.txt filled with floor jobs; when they end: fresh-seed confirmation (seed 9901+), REPORT.md, dse_rows.csv.
