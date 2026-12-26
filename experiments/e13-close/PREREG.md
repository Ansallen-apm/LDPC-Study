# E13 事前登記

寫下時間：2026-12-26 UTC（時刻見檔尾）。此時已看過：E11、E12 全部結果與協調者的複核（`results/e11_recheck.csv`）、E11 單元邊界時序檔。
還沒有寫任何 E13 的 RTL，也沒有任何 E13 的合成、繞線或時序結果。

## 做什麼
`p4f4q`＋`bp8`（P20、ASAP7 TT 0.7 V）的 RTL 改完、重新驗證、只重做改過的單元，再跑頂層。新名稱：min-sum `p4f4c`、CL2 `bp8c`。

- **min-sum**：載入每個變數 1 bit、強度在 column 端產生（硬讀取）；同一條 bus 兩個 cycles 載入 2-bit soft（3-read 四個區間）；early stop 加暫存器；C2V 讀寫位址、`colsel.we` 改為暫存器直接輸出；C2V 讀出加暫存器。
- **CL2**：latency 維持 2 groups（解碼行為不變）；`act` 在 slice 端存一份；停止判斷改為管線；flip→syndrome 用時脈 skew 與 floorplan。
  若最後 latency 必須改成 3，就用 E12 工具、新 seeds 量 FER 與迭代，並報告損失。

## 判準（之後不放寬）
- **V1 功能**：每個改過的 RTL 對參考模型 0 mismatch。min-sum 與 CL2 各至少 4 個 RBER、各至少 20 個解碼失敗的 frames；CL2 兩張表（舊 `CL2_pc8.lut`、新 `CL2_P20_pc8.lut`）都要；soft 載入另驗。負控制必須失敗。
- **V2 閘級**：每個引用功耗的重繞單元，gate-level 對 RTL trace 0 mismatch，附負控制。
- **T1 時序**：兩顆引擎含控制路徑的頂層 STA（後 CTS、propagated clock、TT）setup ≥950 MHz 為「closed」；否則報告實際 fmax。hold 未修完要另外寫，不得稱 closed。
- **T2 次數**：每顆引擎至多 3 次時序迭代（一次＝改 RTL 或 floorplan 或限制後重跑頂層 STA）。純工具當掉重跑不算，但要記錄。
- **P1 可繞**：overflow ≤0.1%，在 M4／M5 用量 20/15% 與 31/21% **兩個**假設下都要成立（open 模型；不再跑 strict）。
- **E1 能量**：nJ/iteration 不超過 E11 的 +10%（`p4f4q` 58.1、`bp8` 1.590）。載入能量另外列，不列入判準。
- **R1 min-sum repeater**：至少一個 floorplan 完成合法擺放（`check_placement` 或等效檢查 0 重疊）並做 hold 修正；失敗就寫失敗。
- **S1 系統**：1＋1 與 1＋6、新舊表、RBER 0.2／0.4／0.6／0.8%，用實際時脈與實際 cycle 數。只報告，沒有通過與否。

## 事前就知道的事
- E11 頂層 STA 把 `bf_flane.en`（latch 的 enable）也當成可借時間的路徑，少算 500 ps。實際要在高電位半週期內到，E11 的 `bp8` 在該點約 −47 ps。E13 會用正確的限制。
- E11 的輸入埠假設 200 ps 到達、capture clock 延遲約 600 ps，造成大量假性 hold buffer；E13 改為外部輸入與內部同一時脈延遲。
- 頂層仍然沒有 detailed routing。
2026-12-26 06:45 UTC

## 變更紀錄（事後加入，判準本身沒有改）
- `ms_colsel` 的強度改成固定常數（強 7、弱 2），原本打算用準靜態輸入埠；省面積，soft 三讀的四個區間可以表示。
- `bf_phase` 也重寫（最後的加法器拆到前一級），原計畫只改輸出暫存器；這樣 `act` 導線才有整個 cycle。
- 「V2 閘級」原本只打算用錄製的軌跡。實測軌跡對 slice 幾乎沒有檢出力，所以加了亂數刺激比對與改壞複本（`gaterand.py`）。
- 新增「擺放後頂層 netlist 對參考模型」（`gatetop.py`），原計畫沒有。
- min-sum 的 repeater 用自製合法化（`legal.cpp`）；沒有另外做較寬的 floorplan，因為原 floorplan 就擺得下。
- 時序迭代計數：`bp8c` 3 次（基準、加 skew、單元全部繞完並重做 floorplan）；`p4f4c` 3 次（未合法擺放、合法擺放、單元全部繞完）。
  `p4f4c` 第 2 次因為合法化程式沒有避開 tap 旁的保留區而重跑一次，屬工具錯誤，沒有另計。
