# E12 PROGRESS
- 工作目錄 `scratchpad/e12`（bin、raw=codeword pool、ch、log、out）。結果逐點附加到 `data/*.jsonl`，已有的點會跳過，所以重跑同一指令即可續作。
- [00:50] 工具建好（scripts/build.sh）；multi 與 fastbf sim 同 seed 完全一致；開始調參。
- [01:05] 進行中：`scripts/qtune.sh`（10 次調參，每次 8 分鐘；完成者在 `$E12W/log/*.done`）、`scripts/qwf.sh`（QLC waterfall → data/wf.jsonl）。
  之後依序：`queue2.sh`（check12 → screen → select → final → ret12 → qlc → stats12 → rtl12 → system12）。
