# E10 事前判準（寫於決定性模擬與任何上板量測之前；修改一律附時間與理由）

日期：2026-12-25 17:25 UTC。解碼器 `u8`（E4／COMMON3），上限 20 次迭代。
寫這份時已看過：1 次 RTL 對模型 100 frames 的除錯執行、2 萬 frames 的軟體試跑（P20 1.04%，seed 1）、數次 2–5 萬 frames 的產生器試跑（seed 7–9）。以下正式數字都用其他 seed。

## A. 上板 floor 量測（本實驗沒有執行，留給有板子的人）

**定義**
- *失敗*＝20 次內沒有停止，或停止但與送出的 codeword 不同。分開計數：detected、detected 但殘留 0（只是來不及確認收斂）、undetected。判定時三者**全部算失敗**。
- 停止條件與 `sim/ldpcsim` 不同：硬體要連續一整輪 layers 都滿足且無翻轉。因此「殘留 0」那類在 ldpcsim 會算成功，硬體的 FER 只會偏高（保守）。
- 每個執行點的 frames 數事先固定，跑完才判定；中途只看健康檢查，不看失敗數決定何時停。

**測試點**（waterfall 預測取自 E9a §5 的 P(失敗｜錯誤數) 曲線，**不含 floor**；C4-orth 用 C4 的曲線代替，兩者 waterfall 在 E9a 相同）

| 點 | 碼 | BSC RBER | frames | 純 waterfall 預測 | 目的 |
|---|---|---|---|---|---|
| M1 | P20 | 0.75% | 9.2e10 | 4e-15 | 主判定（建議碼） |
| M2 | C4-orth | 0.55% | 9.2e10 | 1.4e-13 | 主判定（現行規格） |
| S1 | P20 | 0.85% | 1e10 | 4e-9（約 40 個失敗） | 靈敏度：證明系統在低 FER 真的抓得到失敗，並檢查外插 |
| S2 | C4-orth | 0.60% | 9.2e10 | 2.8e-10（約 26 個失敗） | 同上 |
| X1、X2 | 兩碼 | M 點的 RBER | 1e10 | – | 3-read soft（TLC MSB t10，對稱化），選做，FER 上限 3e-10 |

- 理由：主判定點選在 waterfall 預測比目標低 200 倍以上、又盡量高的 RBER。floor 隨 RBER 增加而上升，所以在較高 RBER 通過，也支持較低 RBER；反之不成立。
- 只對 BSC 與這兩個 RBER 有效；不能推論到 soft read 或真實 NAND。

**判定（M1、M2 各自判定，k＝失敗數）**

| 結果（N＝9.2e10） | 判定 |
|---|---|
| k＝0 | **通過**：FER 的 95% 單側上限 3.26e-11 ≤ 3.3e-11 |
| k＝1–6 | **未定**：用**新 key** 另跑 N＝2.4e11，只看這第二批：k≤3 通過（上限 3.23e-11）；k≥14 不通過（下限 >3.3e-11）；其他為未定，報區間。兩段合起來誤判通過的機率 ≤10% |
| k≥7 | **不通過**：95% 單側下限 3.57e-11 |

- 任一 undetected 失敗：單獨報告，不論是否通過，都要重播確認並分析。
- 每個失敗都用 `sw/replay` 重播並分類（slow／stuck-small／stuck-large，定義同 E9a，殘留 ≤20 bits 為小型）。S1、S2 若出現 ≥3 個 stuck-small 且以新 key 重現，即為看到 floor，M 點的結論要一併註明。
- S1、S2 的失敗數若落在預測的 1/5–5 倍以外，先停下來查系統與外插，再解讀 M 點。

**排除重複與相關亂數**
1. 雜訊由 Speck64/128 counter mode 產生，輸入＝{core 6 bits, index 41 bits, segment 3 bits, draw 14 bits}。同一 key 下每個輸入只用一次，cipher 是 permutation，所以同一 key 內不可能有兩個 frame 用到相同的輸出區塊序列。
2. 每個測試點、每批都用不同的 128-bit key，記在 log；同一 key 下 (core, index) 範圍不得重疊。腳本拒絕重複的 key＋範圍。不同 RBER 用同一 key 會得到高度相關的 frames，因此禁止。
3. 沒有自由振盪器或時脈決定的亂數；frame 內容與時脈、中斷、重跑無關。
4. **健康檢查**：開始、每 1e9–1e10 frames、結束時，重跑一段固定的 1e6 frames，64-bit signature 必須等於軟體算的值；每段的總錯誤數要在 N·p 的 ±4 sigma 內，Σw² 也要相符。任何一次不符，該段作廢並重跑（不看失敗數就決定作廢）。
5. 若 capture 記憶體滿而有 lost>0，計數仍有效；但該段失敗要用 index 範圍重跑找回。

## B. 本實驗的模擬驗證（沒有板子也要通過）

| 編號 | 檢查 | 通過條件 |
|---|---|---|
| V1 | 完整 `e10_core` RTL 對軟體模型 | 兩個碼、F=4，每碼 ≥1000 frames 且 ≥100 個失敗 frames；每筆紀錄（index、layers、殘留、錯誤數、ok）、計數器、直方圖、signature 都 0 mismatch。另含 3-read、index 跨 2^32、F=8 或 F=2 |
| V2 | 軟體模型對 E9b 的 scalar 參考模型 | ≥1000 frames，layers／殘留／ok 0 mismatch |
| V3 | 注入錯誤 | 翻轉參考位元 → 每個被注入的成功 frame 都報 undetected 且殘留恰為 1；卡住一個 sign → 失敗數大增；capture 溢位 → 紀錄數＋lost＝失敗數 |
| V4 | 產生器統計（≥3e6 frames × 3 seeds） | 所有 p-value 做 Bonferroni 後 ≥0.01；RBER 相對誤差在 4 sigma 內 |
| V5 | FER 對凍結的 `sim/ldpcsim`（獨立 seed） | 每碼 ≥3 個 RBER、每點兩邊各 ≥100 個失敗；用 ldpcsim 的停止規則比較，two-proportion z 的 p-value 做 Bonferroni 後 ≥0.01。硬體停止規則的差異另外列出 |
| V6 | Replay | 由 RTL capture 讀出的失敗，100% 重現 |

全零 codeword：不採用。先前註明 `u8` 的 0 視為 +0，不對稱；只做一次比較，當作說明。

## 補充 1（17:40 UTC，已看過 V4 的 5 個 seeds；V4 原判準不變）
「錯誤數 ≥ 平均＋3 sigma」的 frames 5 次合併偏多 z≈2.0（單次最大 1.9）。單看不到 Bonferroni 門檻，但 `u8` 的失敗正是由特別重的 frames 主導，所以加做一次：
新 seed 40301，P20 0.75%，2e7 frames，只看錯誤數分布的 ≥3、≥4 sigma 尾端。兩者 |z|<3 即通過；不通過則查產生器並重做 V1、V4、V5。

## 補充 2（18:46 UTC，已看過 V4 的 6 個 seeds）
C4-orth 三個 seeds 的 `z_chi2`（錯誤在 circulant 內位置的均勻性）p＝0.023、0.22、0.025，合併 0.006；這是 28 個合併值中最小的，修正後約 0.18，不顯著。
仍以新 seed 40302 跑 2e7 frames 確認一次：該項 p≥0.01 即視為巧合；否則查產生器。結果無論如何都寫入報告。
