# E7 事前登記（在任何 u8 合成、功耗或時序結果之前寫下）

寫下時間：2026-12-25 08:50 UTC。已看過的資料：E6 全部結果，以及 E6 check node 的最差路徑（36 級 XNOR 串接的 sign parity，不是 min1/min2 tree）。

## 設定
- `old`：E6 的 ms_d4（amp 7、×12/16、D=4），同一流程重跑，作為 control。
- `u8`：只換 check node 輸出函數，其餘結構（D=4、parity 寫法、min tree）與 `old` 相同。**這是 ρ 與 A/B 的主設定**。
- `u8` 的 3-bit 索引編碼可以有等價寫法（|Q|=4 與 5 的輸出相同，可合併）。以 check node 單元的合成面積較小者為準，只看面積，
  在功耗之前決定。
- 取樣單元、frames（seed 2100、每 RBER 3 frames）、線長模型、library 均同 E6。CL2 數字沿用 E6，不重跑。

## 判準
| # | 條件 | 通過 |
|---|---|---|
| P1 | RTL 對參考模型（全部 posterior bits、停止 slot） | mismatch＝0；Z=256、C4、至少 4 個 RBER 點、至少 20 個解碼失敗 frames |
| P2 | 參考模型對凍結的 `sim/ldpcsim` | 每個驗證點、相同 seed 與 frames：frame errors 與平均迭代（列印的 3 位小數）相同 |
| P3 | gate-level 單元對 RTL trace | mismatch＝0 |
| P4 | control 重現 E6 | 0.4%、D=4 的能耗在 93.73 nJ/iteration ±1% 內；check node 面積 ±1% 內 |
| P5 | E6 能耗數字對 u8 是否仍可引用 | MS 每迭代能耗、MS 面積、每 frame A/B 三者相對 E6 的變化各自 ≤5% 為「可沿用」，否則「需更正」 |
| P6 | 架構 A 的判定（0.2、0.4、0.6% 分別判） | ρ 單因子範圍上端 ≤ 該 RBER 用 u8 平均迭代重算的「省一半」門檻 ρ*（B 取理想逐層停止、含 E6 實測初始 syndrome） |
| P7 | 時序修正（次要） | MS 所有取樣單元在 E6 的單元級流程中於 1000 ps WNS ≥ 0，且修正後 RTL 仍符合 P1、P3 |

- 敏感度：無 glitch、預設 delay、單元內導線×2、D=3 至少對 u8 重跑；其餘模型項以 u8 的單元結果重算。沒重跑的項目以 E6 比例帶入並註明。
- P7 依序嘗試：平衡 parity tree → 需要時再切一級（D=5）。所有試過的版本都列出。報告「能達到的時脈」時同時給出每 iteration cycles、面積與能耗。
- P7 的修正不會改寫 P4–P6 的主設定；若也列出修正版的 ρ，另行標示。

## 變更紀錄
- 2026-12-25 約 09:00，**只看過 check node 單元的面積與時序，尚無任何功耗結果**：
  - 編碼選擇：u8 照原表（8 級）868 µm²、合併級（7 級）854 µm²，依上面的規則採合併級（`ms_u8b`）為主設定。
  - 平衡 parity 後仍差 11 ps（old）與 33 ps（u8），卡在 min1/min2 tournament。P7 的嘗試順序在「切一級」之前插入「重構 min tree」
    （thermometer 碼的 any／at-least-two tree，`TREE=1`），理由：可能不加 cycle 就達標。D=5 仍會試，作為對照。
- 2026-12-25 約 10:35，**已看過原定結果之後**：seed 2100（3 frames）u8 對 old 的每迭代能耗為 +5.5／+4.3／+3.8%，另一個 seed 2200（3 frames，0.4%）為 +9.8%，
  frame 間雜訊與 P5 的 5% 門檻同級。因此加跑 seed 2300、每 RBER 12 frames（5 個取樣單元，old 與 u8 用相同 frames）。P5 仍依原定資料判定，
  加跑結果另列，並作為差異大小的較佳估計。
