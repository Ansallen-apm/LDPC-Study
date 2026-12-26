# 路線圖（第三輪起）

每 6 小時定時檢查一次；本檔是接續工作的依據。狀態：待辦／進行中／完成／需使用者決定。

| 順序 | 項目 | 狀態 | 完成條件 |
|---|---|---|---|
| E7 | 合成 `u8` check node，重算 min-sum 能耗、面積、時脈與 ρ | 完成 | RTL 與參考模型 0 mismatch；與舊 check node 用同一流程比較 |
| E8 | 最佳化 CL2 初始 syndrome 計算（占架構 A 在 RBER 0.2% 能耗的 55%） | 完成（`bf_d` 過；`bf_g`／`bf_n`／`bf_r` 未過） | 至少兩種做法有實測能耗、面積與延遲；RTL 0 mismatch |
| E9a | DSE 糾錯端：碼率、迭代次數、`u8` 在其他碼率的 floor | 完成（0.90 以上沒有合格的碼；`u8` floor 上限仍寬） | 每個碼率有 waterfall 與 floor 證據；勝出設定以新 seed 重跑 |
| E9b | DSE 硬體端：平行度、D、CL2 columns/cycle；把 E8 技巧用到 min-sum 求公平比較 | 完成（D=3 與 8-column CL2 未過判準） | 省電與吞吐量各有面積／能耗／吞吐量 Pareto；RTL 0 mismatch |
| E9c | 合併 E9a、E9b，選出省電與吞吐量兩個設定 | 完成（兩者都用 P20，見 `experiments/e9c-selection/`） | 兩個設定的完整數字與不確定範圍 |
| E10 | FPGA floor 驗證規劃與 RTL 準備（約 9.2e10 frames） | 完成（準備工作；上板量測需使用者決定） | 資源與時間估算；可合成的雜訊產生、解碼、錯誤收集 RTL，模擬驗證 |
| E11 | min-sum 與 CL2 的佈局繞線（P20 選型 `p4f4`、`p4`、`bp8`） | 進行中（使用者 12-26 同意） | 單元完成 detailed route 與寄生參數抽取；跨單元導線有實際繞線；更新時脈、面積、能耗與 A/B |
| E12 | P20 專用 CL2 查表；P20 的 QLC（硬讀取與 3 次讀取） | 進行中（使用者 12-26 同意） | 新表與舊表以獨立 seed 比較迭代與升級率；QLC 各頁有 waterfall、升級率與系統數字 |

## 規則
- 共用規則：`experiments/COMMON.md`、`COMMON2.md`、`COMMON3.md`。結果先獨立抽查，再寫入 `00-overview.md`。
- 沒過的判準照實記錄，不事後放寬。
- 隨時 commit 並 push（使用者要求）。實驗進行中每 20 分鐘自動保存；標題為 `WIP` 的 commit 尚未驗證，不可引用其數字。

## 需要使用者決定（不阻擋上面的工作）
- 省電或吞吐量優先；目前兩種都保留。
- NAND spare 區能否放下 P20 多出的約 2.7% cells；不行就維持碼率 0.89（C4-orth）。
- 實體 FPGA 平台：建議 VU9P 以上（P20 主判定點約 22 小時，四點約 2.5 天 [估]），需要 Vivado 與元件授權；ZCU102 級約 15 天。並決定 P20 或 C4-orth 先跑。
- 真實 NAND 資料；目前全部是合成通道。
