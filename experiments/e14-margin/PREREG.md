# E14 事前登記

寫下時間：2026-12-26 10:06 UTC。此時已看過：E13 全部結果、協調者對 E13 的複核（`results/e13_recheck.csv`、`results/e13_check/`）、
E13 `p4f4c` 的 max-slew 違規清單（用 E13 舊模型重讀，717 筆，多數在 `ms_cnu.l` 輸出與第一段 repeater）。還沒有任何 E14 的新模型、RTL 或擺放結果。

## 做什麼
由 E13 的 `bp8c`／`p4f4c` 出發。新名稱：CL2 `bp8d`、min-sum `p4f4d`。單元的 RTL 與繞線原則上不改，只改頂層；若單元有改，另外記錄並重繞、重驗。

## 判準（之後不放寬）
- **M1 模型**：單元輸入的 setup 與 hold 用表格，資料 slew 20／100／200／320 ps、時脈 slew 至少兩點；輸出延遲用實測負載表。先用它重算 E13 兩個設計當基準。
  檢查：基準與協調者內插法（959／944 MHz）相差 ≤10 MHz 視為一致，否則說明原因。
- **E1 能量**：`bp8d` 每次迭代 ≤ 1.749 nJ（E11 的 1.590 +10%）；`p4f4d` ≤ 63.9 nJ（58.1 +10%）。計法與 E13 相同；repeater 密度用實際值，另列 E11 的密度。
- **L1 行為**：`bp8d` latency 維持 2 groups，解碼結果、迭代數、groups 對參考模型 0 不符。
- **T1 時序**：兩顆在 M1 模型下、RC×1.0、含控制路徑，setup ≥950 MHz；hold slack ≥0；max-slew、max-cap 違規 0；`check_placement` 通過。五項都要成立才叫 closed。
- **T2 餘裕**：repair 時訊號線 RC×1.1；報告 ×1.0／×1.1／×1.2 的 fmax。目標 ×1.1 ≥950 MHz，沒到就寫沒到。
- **T3 實際線長**：用 `gr.cpp` 每條 net 的繞線長（到每個 sink 的路徑）取代擺放估計，報告 fmax。只報告；以 ≥950 MHz 為期望。
- **P1 可繞**：overflow ≤0.1%，20/15% 與 31/21% 都要（open 模型）。
- **V1 功能**：RTL 與擺放後 netlist 都 0 不符；CL2 兩張表；新 seeds；每顆引擎至少 4 個 RBER、至少 20 個失敗幀；負控制要失敗。
- **V2 閘級亂數刺激**：改過的單元（若有），加上沿用的 lane、flane、synd、z lane、min-sum lane：0 不符，且每個單元 ≥5/6 的改壞複本被抓到。
- **N1 次數**：每顆引擎至多 4 次時序迭代（一次＝改 RTL、floorplan、限制或 repair 設定後重跑頂層擺放＋STA）。同一份擺放結果重讀不算。工具錯誤重跑不算，但要記錄。
- **S1 系統**：1＋1、1＋6、兩張表、RBER 0.2／0.4／0.6／0.8%，用 T1 的時脈與實際 cycle 數；另列 T3 的時脈。只報告。

## 預定的作法
- `flane` 的 latch enable：每條 lane 各自一份「該 column 任一 slice 有翻轉」的 OR，同一訊號也關掉該 lane 的目的層選擇。enable 只有半個 cycle，必要時延後 `flane` 的時脈。
- min-sum：複製 C2V 讀寫位址等大扇出暫存器；合法化後再做 slew 修正。

## 事前就知道的事
- E13 的 `bf_flane` 模型少了 `sh`→`q` 與 `sel`→`q` 兩條穿過 latch 的路徑，`en` 的 hold 值差一個 cycle（−960 應為約 +40 ps）。M1 會補上，因此基準可能比協調者的內插值更差。
- 頂層仍然沒有 detailed routing；只有 TT corner。
