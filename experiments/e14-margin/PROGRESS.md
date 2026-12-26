# E14 進度（可續做）
scratch：`/tmp/claude-0/s/274633766428/scratchpad/e14`（`. env.sh` 後執行；log 在 `log/`）。時間為 UTC。
- 10:06 開始，寫 PREREG。
- 10:10 `unitlib.py` 改成表格（setup／hold 對資料 slew 4 點、時脈 slew 2 點；輸出對負載 5 點；穿過單元的組合或 latch 路徑），15 個單元量完。
- 10:15 `maclib.py`（Liberty）、`topeval.py`（重讀 odb）完成，E13 基準：bp8c 938 MHz、hold −6.0；p4f4c 963 MHz、hold +1.2、slew 違規 421、cap 違規 296。
- 10:15 發現 E13 的 STA 漏了一條真路徑：`run`→`bf_synd.iso`→`bf_phase.s`，在開始解碼的那個 cycle 是單 cycle 路徑，只有 710 MHz。RTL 改成提早至少一個 cycle 打開。
- 10:20 RTL：flane 以「該 column 有翻轉」控制；iso 提早；min-sum `clean` 先各自暫存。`log/ver.sh bf|ms` 驗證中。
- 10:25 `clone.py`（大扇出暫存器複製）、新 `topsta.py`（repeater 改 BUFx12f）。bp8d 第 1 次時序迭代執行中（`_i1`；先前一次因 clone 沒追過 BUF 而中止，未得結果，不計）。
