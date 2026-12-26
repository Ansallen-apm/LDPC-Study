# E14 進度（可續做）
scratch：`/tmp/claude-0/s/274633766428/scratchpad/e14`（`. env.sh` 後執行；log 在 `log/`）。時間為 UTC。
- 10:06 開始，寫 PREREG。
- 10:10 `unitlib.py` 改成表格（setup／hold 對資料 slew 4 點、時脈 slew 2 點；輸出對負載 5 點；穿過單元的組合或 latch 路徑），15 個單元量完。
- 10:15 `maclib.py`（Liberty）、`topeval.py`（重讀 odb）完成，E13 基準：bp8c 938 MHz、hold −6.0；p4f4c 963 MHz、hold +1.2、slew 違規 421、cap 違規 296。
- 10:15 發現 E13 的 STA 漏了一條真路徑：`run`→`bf_synd.iso`→`bf_phase.s`，在開始解碼的那個 cycle 是單 cycle 路徑，只有 710 MHz。RTL 改成提早至少一個 cycle 打開。
- 10:20 RTL：flane 以「該 column 有翻轉」控制；iso 提早；min-sum `clean` 先各自暫存。`log/ver.sh bf|ms` 驗證中。
- 10:25 `clone.py`（大扇出暫存器複製）、新 `topsta.py`（repeater 改 BUFx12f）。bp8d 第 1 次時序迭代執行中（`_i1`；先前一次因 clone 沒追過 BUF 而中止，未得結果，不計）。
- 11:12 時序迭代帳（依 PREREG N1）：
  - bp8d 4 次用完，全部中途停止、沒有收斂：i1 −478、i2 −148、i3 −146、i4 −166 ps（T=1000、RC×1.1；i4 為 useful skew 之後仍未改善，關鍵路徑 slice.flip→flane latch→synd.f）。
  - p4f4d：i1 −458、i2 −363（中止）；i3 setup +35.1、hold −22.8（跑完 repair，最後因 `report_cell_usage` 參數錯誤中斷）。改了 hold 修復迴圈後重跑，算第 4 次（最後一次）；檔名仍是 `_i3`，會蓋掉第 3 次的 log。
  - i4 之後 bp8d 又改 RTL（閒置 lane 的 shift／select 歸零、synd select 加 act 遮罩、載入暫存器 clock gating）。只做了合成。第 5 次時序迭代超過上限，已問協調者，未獲同意前不跑。
- 11:12 bp8d 能量（i4 的 RTL、e14t 繞線估計）1.788 nJ／迭代，超過 E1 的 1.749。
- 11:20 **檢查錯誤（自己找到）**：OpenSTA 不會把 library 的 `default_max_transition` 套在 macro 輸入 pin，所以先前的 max-slew 檢查與 `repair_design` 都漏掉 macro 輸入。已在 `maclib.py` 逐 pin 加上限、`topsta.py`／`topeval.py` 加 `set_max_transition`。
  - 基準更正（RC×1.0）：p4f4c slew 違規 421→2653（最差 603 ps）；bp8c 0→8（最差 366 ps）。setup／hold／cap 不變。
  - bp8d i4 的 −166 ps：6896 個 pin 超過 320 ps（最差 1154），違規的 synd.f 路徑全部經過這些沒被修的線；其餘 synd.f 路徑在 RC×1.1 最差 +17.6 ps。i1–i3 也用同一個有洞的檢查，但沒有重讀，不下結論。
  - p4f4d 第 4 次在更正前已開跑，依規定不重跑，跑完用更正後的檢查評。
