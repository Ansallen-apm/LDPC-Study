# E9b 事前登記

寫下時間：2026-12-25（UTC），尚未產生任何 E9b 的合成、功耗或 CL2 分組效能結果。已看過的資料：E6–E8 的全部結果，
以及由 E7 trace 算出的 `l` bus toggle 數（用來決定要試哪些省電做法；結論是廣播改為逐目的地 gating 且 magnitude 反相時，加權 toggle 約少 25–30%）。
排程的 cycle 數（`gen9.py`）是精確計算，也已看過：C4-orth 每 cycle 兩層在 D=3／4 並不比一層快（16／20 cycles）。

## 共同定義
- 流程、函式庫、stimulus、seed 2100、3 frames（CL2 6）、縮放公式全同 E7／E8。主指標：nJ/iteration（16 層或一次 CL2 迭代）、標準元件面積、cycles、跨單元 fmax。
- 控制組：以本資料夾的 RTL 關閉所有新選項重跑 `ms_u8h`（m0）與 `bf_d`（b4o）。**C0**：m0 對 E7「5 units」的能耗、b4o 對 E8 的 init／解碼能耗，差距都要 ≤3%；否則先查原因。
- **C1**：每個新 RTL 對參考模型 mismatch 必須為 0（隨機 codeword，含解碼失敗的 frames）；gate-level 對 RTL trace 也是 0。

## 1. min-sum 省電（公平比較）
- 逐步累加：latch → radix-4 → magnitude 反相 → 目的地 gating。每一步採用條件：0.4% 的 nJ/iteration 降低 ≥2%，面積增加 ≤5%，且 1 GHz 跨單元 slack ≥0。不符合就退回，下一步從前一個採用的版本累加。
- 架構判定（A＝CL2＋min-sum，B＝最佳 min-sum，理想逐層停止，三個 RBER 分別判）：
  A/B ≤0.5「至少減半」；0.5–1「省電但不到一半」；>1「A 不省電」。同樣三級用在「全部不利 A」角落（E6 定義：CL2 用 library 預設 delay、
  導線加倍、clock tree ×5、單元內導線 ×2；min-sum 無 glitch、導線減半、C2V 儲存免費）。
  **角落的 A/B 在任一 RBER >1，就要說「A 的優勢不穩健」；在 0.5–1 之間就說「不保證減半」。**

## 2. min-sum 平行度
- 候選：D=4／D=3（registered C2V read）、每層 2 或 4 cycles、2–4 frames 交錯、C4-orth。全部用第 1 節採用的省電選項。
- 「可用」：跨單元 slack（不含導線）≥0 @1 GHz；否則用實際 fmax 計算。導線延遲以 0.4 ps/µm × 模型平均距離另列（×0／0.5／1／2），排名若因此改變就明說。

## 3. CL2 平行度
- 同一 LUT 直接用於每 cycle 2／4／8 columns（更新延遲固定 2 groups）。每點至少 2 萬 frames（seed 3107；調參只用 seed 7）。
- 判準：FER 1e-2 的 RBER 損失 ≤1%（相對），且 0.2–0.6% 平均迭代增加 ≤5%，才算「解碼效能不變」。
- 若 8 columns 未過，重新調一次 LUT（seed 7，至多 20 分鐘），以新 seed 驗證；兩個結果都報告。
- Popcount 第四級：syndrome 輸入路徑扣除外部延遲（E8 估 205 ps）後 slack ≥0，且每次迭代能耗、面積各增加 ≤1% 才算「便宜」。

## 4. 系統
- 省電推薦：RBER 0.2／0.4／0.6% 平均 pJ/bit 最低、且單顆在 0.4% 平均吞吐量 ≥8 GB/s 的組合。
- 吞吐量推薦：0.4% 時 GB/s/mm² 最高，且所含 min-sum 在 0.8% 仍能處理所有 frames（A 需說明 0.8% 時的吞吐量）。
- 導線 ×0／×0.5／×2 各重算一次；若推薦改變，兩個都列出。
- 共用比（一顆 min-sum 服務幾顆 CL2）：min-sum 使用率 ≤70% 且等待時間 99.9 百分位 ≤1 個 min-sum 最長解碼時間。

## 變更紀錄
- 看過 8 columns 的結果後加做：4 與 2 columns 也用同一配方重新調 LUT（seed 7，各至多 20 分鐘）。理由：重調後的 8-column LUT 在 0.2% 的迭代數
  反而比原 4-column LUT 少，可見原 LUT 在低 RBER 沒調好，只重調 8 columns 會偏袒它。判準不變，原 LUT 與重調的結果都報告。
- 功耗 stimulus：主要設定跑三個 RBER，其餘設定只跑 0.4%（時間限制）。
- 看過 C4／C4-orth 的平行度結果與 E9a HANDOFF 後加做：P20（碼率 0.867）的 min-sum F=1／2／4 與 CL2 4／8 columns，以及 C4-orth 的 CL2。判準與選擇規則不變。
- 吞吐量規則沒有把「0.8% 時的下限」寫清楚，結果 CL2 顆數越多越好，停在掃描上限 32 顆。照規則的結果照實列出；另列一個「共用條件在 0.8% 也成立」的實用版本，屬事後增加的條件。
- 16:02 container 重啟：c3f2c2 的 timing 與驗證整個重跑，其餘完整的結果沿用。
