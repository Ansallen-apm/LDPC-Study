# E12 PROGRESS
- 工作目錄 `scratchpad/e12`（bin、raw=codeword pool、ch、log、out）。結果逐點附加到 `data/*.jsonl`，已有的點會跳過，所以重跑同一指令即可續作。
- [00:50] 工具建好（scripts/build.sh）；multi 與 fastbf sim 同 seed 完全一致；開始調參。
- [01:05] 進行中：`scripts/qtune.sh`（10 次調參，每次 8 分鐘；完成者在 `$E12W/log/*.done`）、`scripts/qwf.sh`（QLC waterfall → data/wf.jsonl）。
  之後依序：`queue2.sh`（check12 → screen → select → final → ret12 → qlc → stats12 → rtl12 → system12）。
- [02:10] 調參全部完成，check12 與 screen 完成：0.8% 失敗率可降到 0.10–0.29 倍，但 0.2–0.6% 迭代幾乎不變（舊表已在局部最佳）。select → final 進行中。
- [02:45] select 選出 p8_bal_7 → luts/CL2_P20_pc8.lut；final 進行中（A2 過、A1 不過）；queue3.sh（探索）等 WFEND。
- [02:57] waterfall 全部完成（data/wf.jsonl）；final 8 完成。剩 q2：ret12 P20 → qlc → stats12 → rtl12 → system12 → pc4 → ret12 C4-orth；q3：sweep1、free 版。之後：tables12、rows12、REPORT。
- [03:55] 剩 pc4 screen/select/final 與 ret12 C4-orth（q2）；報告撰寫中。
