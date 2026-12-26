# E13 進度（可續跑）
scratch：`$S/e13`（`env.sh` 設環境）。時間為 UTC，2026-12-26。
- 06:42 開始；06:46 PREREG 寫好。
- 06:50–07:06 RTL 寫好（`rtl/`）：min-sum `p4f4c`、CL2 `bp8c`；兩個 top 用 yosys 合成可過。
- 07:00 min-sum 硬／軟載入的初步驗證 0 不符（`results/verify_interim.jsonl`；其中 bp8c 的列是 bf_phase 改寫前的 RTL，不當正式結果）。
- 07:06 bf_phase 重寫（最後一級加法拆開，act 線有整拍），正式驗證重跑中（`log/ver.sh` → `verify.jsonl`）；min-sum 單元繞線中（`log/route.sh`）。
- 07:15 bp8c 樓面 g4.32_12.96（0.316 mm²）：自製繞線器 overflow 0.019 %（20/15）、0.042 %（31/21）。
- 07:20 bp8c 頂層 STA 第 1 次：904 MHz（含全部控制路徑；唯一超過的是 slice.flip→flane→synd −106 ps），hold −10 ps。下一步：synd 時脈加有用偏斜（useful skew）。
