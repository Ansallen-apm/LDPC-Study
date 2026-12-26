# E13 進度（可續跑）
scratch：`$S/e13`（`env.sh` 設環境）。時間為 UTC，2026-12-26。
- 06:42 開始；06:46 PREREG 寫好。
- 06:50–07:06 RTL 寫好（`rtl/`）：min-sum `p4f4c`、CL2 `bp8c`；兩個 top 用 yosys 合成可過。
- 07:00 min-sum 硬／軟載入的初步驗證 0 不符（`results/verify_interim.jsonl`；其中 bp8c 的列是 bf_phase 改寫前的 RTL，不當正式結果）。
- 07:06 bf_phase 重寫（最後一級加法拆開，act 線有整拍），正式驗證重跑中（`log/ver.sh` → `verify.jsonl`）；min-sum 單元繞線中（`log/route.sh`）。
- 07:15 bp8c 樓面 g4.32_12.96（0.316 mm²）：自製繞線器 overflow 0.019 %（20/15）、0.042 %（31/21）。
- 07:20 bp8c 頂層 STA 第 1 次：904 MHz（含全部控制路徑；唯一超過的是 slice.flip→flane→synd −106 ps），hold −10 ps。下一步：synd 時脈加有用偏斜（useful skew）。
- 07:25 正式驗證全部 0 不符（bp8c 失敗幀 102，見 verify.jsonl；兩張 CL2 表；p4f4c 硬／軟載入）。bp8c STA 第 2 次（synd 時脈偏斜 HB4+BUFx4f）：967 MHz，hold +11 ps，中繼器合法擺放。slice／phase 單元仍是擺放估計，繞線中（`log/r2.log`）。
- 07:29 p4f4c 樓面 g1.08_9.72w（0.652 mm²）overflow 0.004 %（20/15）。
- 07:36 閘級模擬抓到 `ms_col35` 12 個不符：yosys 0.33 把 `~PW'(A1)` 的 `~` 丟掉，載入強度沒有取補數。RTL 改用整數常數，重新合成；舊版繞線作廢（移到 scratch `old/`）。
- 07:44 RTL 改後重跑 min-sum 驗證（硬載入 126 幀、26 失敗；軟載入 46 幀、17 失敗），0 不符。
- 07:43 p4f4c 頂層 STA 第 1 次（中繼器未合法擺放）：987 MHz。寫好自製合法化 `scripts/legal.cpp`。
- 08:00 新增檢查：擺放後的頂層 netlist（控制邏輯＋中繼器＋時脈樹＋hold buffer）接單元 RTL，用同一個 testbench 跑（`scripts/gatetop.py`）；bp8c 10 幀 0 不符。
- 08:06 p4f4c 頂層 STA 第 2 次（93,848 個元件自製合法化後 `check_placement` 通過，hold 已修）：991 MHz，hold +11.7 ps，樓面 0.655 mm²。
- 08:10 錄製的軌跡對 slice 的檢出力太低（故意改壞 12 個只抓到 0–2 個），加做亂數刺激的閘級對 RTL 比對（`scripts/gaterand.py`）：slice／cnu／cmem／col37 0 不符，改壞的 24 個抓到 23 個。
- 08:23 bf_phase 詳細繞線失敗兩次（pin 落在繞線盒邊界；一個 cell pin 沒有接入點）。改 pin 列與使用率 60 % 後第三次進行中（`log/r3.log`）。
- 08:30 擺放後 p4f4c 頂層 netlist 跑 8 幀 0 不符。
