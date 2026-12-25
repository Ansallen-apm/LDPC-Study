# E4 事前判準（2026-12-25，在決定性執行之前寫下）

## 候選與基準
- 基準：layered NMS 4-bit message、6-bit posterior、12/16、20 iterations、amp 7（spec `a7`）。候選不得更改碼。
- 單段設定、兩段式（失敗後由通道值重解）、同一次執行內切換，全部用同一判準。

## 判準
1. **Waterfall**：以同一批 frames 比較，FER 1e-2 處的 RBER（log FER 線性內插）比 a7 低不超過 2%。BSC 與 3-read（t10；TLC MSB、QLC b0）、C4 與 C4-orth 都要符合；用非 seed 7 的 seed 判定。
2. **Floor（hard read，RBER 0.5%）**：FER 1e-8 以上看不到 floor。
   - 直接 MC：floor 型失敗（最後 10 次迭代的最小殘留 ≤20 bits）的 FER 點估計須 <1e-8。同時報告 95% 單側上限；只有 0 錯誤且 frames ≥3e8 才可寫「MC 已證明 <1e-8」，否則寫「MC 只到 X」。
   - IS（兩個 seed，相對誤差 ≤20%、最大權重占比 ≤10%）清單內集合的 FER <1e-8。IS 只能否決，不能單獨證明通過。
3. **3-read**：RBER 0.8–1.2% 的 IS <1e-8，且直接 MC 沒有 floor 型失敗高於 1e-8 的證據。
4. **Undetected error**：任何直接 MC 中不得多於 a7。
5. 清單檢查：對最終候選收集直接 MC 的 floor 型失敗（必要時提高 RBER），報告清單漏掉的比例。

判定用語：符合＝1–4 全過；「有條件」＝沒有違反，但 MC 未到 1e-8；其餘為不合格，即使只差一點。

## Seeds
調參 7；真實失敗的收集（discovery）21、22；waterfall 判定 101；floor MC 111、112；IS 301、302。勝出者以新 seed 重跑。

## 補充 1（00:45，決定性執行之前）
- 掃描（seed 7）後的決選名單：`u8`（單段，非均勻 message 表：|Q|→0,1,1,2,3,3,4,5,5,5,5,8（|Q|≥11 為 8））、`a7+u8` 與 `a7+a5`（兩段）、`sw10u8` 與 `sw10a5`（第 10 次迭代後切換）；對照 `a7`、`a7i40`、`a5`、`a6`、`a7n11`、`a5n11`。`q5a10n11`（5-bit message）只看 waterfall 與 IS。
- 主要 MC（u8）改在 **RBER 0.55%** 跑：5–7 個錯誤型的 floor 在 0.55% 比 0.50% 高 1.6–1.9 倍，偵測力較高。上限直接適用於 0.55%；引用到 0.50% 時需要「FER 隨 RBER 單調」的假設，會註明。0.55% 的 u8 waterfall 估計遠低於 1e-8；若出現 waterfall 型失敗，另外列出。
- 本機實測約 1.0–1.4e4 frames/s/thread，時限內總計約 2e8 frames，**到不了 3e8**，因此 hard read 的判定最多是「有條件」。先寫明，不事後放寬。
- 兩段式與切換用同一批 a7 frames 評估（共用前 10 或 20 次迭代，逐 frame 精確）。
- 離群值：以機率 eps 把 cell 強制讀成強錯誤（最壞假設，兩側都算錯）：1.2e-4 為實測值，1.2e-3 為壓力測試；LLR 不重新校正。

## 補充 2（02:10）
- 第一次 soft 校準點（TLC 1.0%＋eps 3e-3）選錯：RBER 變成 1.30% 且多為強錯誤，a7 的 FER 為 0.27（waterfall），無法檢查 floor。該 IS 記錄保留（tag `calib`），MC 中途停止、未採用。
- 改用 TLC 0.5%＋eps 4e-3（總 RBER 0.90%，seed 7 的 2 萬 frames 無錯誤）比較 a7 的 IS 與 MC（tag `calib2`）。這是人工壓力通道，不代表離群值的實測量。

## 補充 3（03:25）
- 清單檢查（C4、u8、RBER 0.74%、seed 22）：≤20 bits 的 14 個失敗中有 13 個不含清單內集合，且全部在 22 次迭代內可解完，屬於迭代次數不足。因此 u8 的 IS 值**不能代表它的 floor**，判定只依 MC；IS 只說明「原本的 (5,8) 類集合已不再卡住」。
- 因此縮減 u8 專用清單的 soft IS：只完成 C4 seed 301（權重占比超標），其餘取消，時間改給 soft 的 IS／MC 校準（calib2）。
- 5 個單段決選者中，a5n11 沒有做 floor MC（時間不足），只能列為未驗證的備案。
