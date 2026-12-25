# E9a PROGRESS
- Work dir /tmp/claude-0/s/274633766428/scratchpad/e9a (bin, codes, log, ch, out). Results are appended to data/*.jsonl.
- Workers: scripts/queueA.sh (BSC waterfalls, CL2), queueB.sh (tlc waterfalls), then 2x queueC.sh takes jobs from W/jobs.txt (append lines to add work; touch W/stop to end).
- 12:12 codes done, HANDOFF v2. Tables: scripts/summ.py. Floor runs: scripts/floor.py -> data/floor.jsonl, data/small_sets.jsonl.
- 13:05 jobs.txt filled with floor jobs; when they end: fresh-seed confirmation (seed 9901+), REPORT.md, dse_rows.csv.
- 13:32 a7 P18@0.6%: 20/1e7, all (5,8), matches condfail (1.85e-6). The 9 u8 "stuck_small" frames in the waterfall region all converge at iteration 201 (scripts/longrun.py): not trapping sets.
- 14:10 HANDOFF v3. Recommendation by PREREG rule so far: power P22 (edge of range; P20 close), throughput P20. Confirmation jobs (seed 9901) are in jobs.txt.
- 14:35 fw analysis (P(fail|w), scripts/fwfer.py) validated: 3/3 PREREG checks OK after infill (2nd table had P20 OUT). Waterfall-only RBER at 3.3e-11: C4 0.585, P18 0.698, P20 0.811 %. P22, P15 low-w points still in jobs.txt.
- ~15:10 container died. Lost: P20 a7 0.6% seed 9111 (partial 4/1.26e7, discarded, rerun in full), P15 fw w=280..268. 16:04 requeued both plus P20 u8 0.8%, P22 u8 0.88%, P20 tlc u8, P15 u8. Dropped: P22 a7 0.8%.
- fresh-seed confirmation of P20 and P22 (seed 9901) complete and OK. Report: scripts/{summ,tables,rows,fwfer,theory}.py give every table.
