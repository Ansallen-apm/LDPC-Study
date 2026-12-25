# E5 事前判準（2026-12-25，搜尋工具完成前、任何新碼產生前寫下）

已知（探索，只用既有 E3 資料）：E3 說的 1,830／2,154 是「5 個 bit 全錯會卡住」的 (5,8) 子集；圖上的 (5,8) 總數是 4,727（C4）與 6,063（C4-orth）。
孤立的 5-VN 模型只看 layer 順序即可重現此分類（recall 99%，precision 100%）。以下稱 total 與 harmful(amp 7)。

- 基準 decoder：layered NMS，qm4 qp6 num12 iters20，amp=7；另報 amp=5。所有 floor 只對所寫 decoder 與所寫 layer 順序成立。
- **P1 計數器**：至少 3 個小碼與暴力法完全相同；C4、C4-orth 的 (4,8)、(5,8) 與 E3 清單完全相同。
- **P2 成功（兩個家族分開判定）**，全部成立才算：
  1. BSC RBER 0.5%、amp 7 的 IS floor（seed 301、302 合併）≤ C4 同工具值的 1/10，即 ≤1.0e-7。
  2. 直接 MC（seed 501 起，目標 ≥4e7 frames）：FER 點估計 ≤9.7e-8（C4 合併 MC 9.7e-7 的 1/10），且 95% 單側上限 ≤1.9e-7（1/5）。
     上限也 ≤9.7e-8 時才寫「已直接證實 ≥10 倍」。
  3. Waterfall：BSC、FER 1e-2 內插 RBER 損失（相對 C4、同亂數、seed 2026）≤2%，以 95% CI 下端判定。
  4. girth 8、K≥33280、circulant 可編碼、max row weight ≤37。
  5. 重新列舉全部清單；MC 失敗中清單漏掉的比例要報告。
  6. 只對 pipeline 家族：D=4 精確排程 ≤22 cycles（F=1）。
- **P3 (5,8) 能否歸零**：若在多個 seed 與不同時間預算下最低 total 仍明顯 >0，且 first-moment 估計也 >0，寫「未能去除」，並標明是啟發式證據而非證明。
- 搜尋可用任何 seed；挑選只看圖計數（與 5-VN 模型）與 seed 7 的試跑。最後判定用的 MC、IS、waterfall seed 不得用於挑選。
- 之後的任何更動記在本檔下方。

## 記錄 1（搜尋結束、IS／MC／waterfall 尚未看過之前寫下）
- 搜尋停在 harmful(amp 7)：不受限家族 838、pipeline 家族（T=22）1,092；C4 為 1,814。多種搜尋法都停在相近的值，**預期 P2 第 1、2 項（10 倍）不會通過**。
- 事前預測：若 floor 與 harmful 數成正比，amp 7、BSC 0.5% 的 FER 約為 C4 的 0.46 倍（E5-U，約 4.7e-7）與 0.60 倍（E5-P22，約 6.1e-7）。MC 用來檢驗這個預測；判準不變。
- pipeline 家族改用 T=22（可用 mask 140 個，T=20 只有 82 個），仍在 ≤22 cycles 的判準內。

## 記錄 2（看過 E5-U 的 amp 7 IS 之後）
- E5-U 的 IS 為 8.0e-7，只比 C4 低約 20%，**記錄 1 的預測（4.7e-7）錯誤**。harmful 少了 54%，但 floor 幾乎跟著 (5,8) 總數走
  （FER／total：C4 2.2e-10、C4-orth 2.2e-10、E5-U 2.1e-10）。原因：外部 check 平均有約 15% 帶錯誤號，無雜訊的 crit 分類在有背景雜訊時幾乎沒有鑑別力。
- 因此停止評估 E5-U／E5-P22，改用含背景雜訊的權重 w = P(失敗 | 5 bits 錯、背景 RBER p) 重新搜尋。P2 判準與保留的 seed 不變；E5-U 的 seed 301、302 已看過，新碼不受影響（不同碼）。

## 記錄 3（新碼的 IS／MC／waterfall 之前）
- 直接量測條件失敗率（`condfail`，C4、amp 7、p=0.5%、seed 7）：4,727 個 (5,8) 平均 0.263，分布很窄；含一個 weight-5 column 的 322 個 (5,9) 只有 0.0035。
  所以目標改為「全由 weight-4 columns 組成的 K2,3 總數」（ts58），預測 floor ≈ 0.263 × ts58 × 256 × p^5 = 2.1e-10 × ts58。
- 新的主候選：E5-U（ts58 3,069，預測 6.5e-7）、E5-P22（3,569，預測 7.5e-7）。依此預測 10 倍判準不會通過。
- Side study（任務允許）：加入少數 weight-5 columns。這會讓 max row weight >37，**違反 P2 第 4 項**，所以只能以「另一個取捨點」報告，不算 P2 成功。
  其他判準（floor ≤1/10、waterfall ≤2%）照用。

## 記錄 4（只看過 E5-U 第一個 MC 區塊 5/5e6 之後）
- MC 只有約 10 kfps，在時間內到不了每碼 4e7 frames。0.65 倍（E5-U）與 1 倍在 2e7 frames 內分不開，所以剩餘 MC 主要給預測降幅最大的 E5-M14（目標 2e7）；
  E5-U 1e7、E5-P22 5e6 只作為參考。P2 第 2 項因此**未完成**，不論 IS 結果如何都不能判定通過。

## 記錄 5（協調者要求的追加項目；u8 任何執行之前寫下）
- E4 結束後，預設 decoder 改為 u8（amp 7、4-bit message、6-bit posterior、非均勻 R 表）。Amp 7 的判準與結果維持不變，以下是追加，不影響 P2 判定。
- u8 waterfall：C4、E5-U、E5-P22、E5-M14；BSC 0.0077／0.0081 各 1e5 frames，TLC MSB 3-read t10 0.0145／0.0150 各 1e5 frames；seed 2027；paired bootstrap。沿用「損失 ≤2%」（CI 下端）。
- u8 floor MC：BSC 0.55%，E5-U 與 E5-P22 各約 6e6 frames，seed 511，只報上限。C4 已有 0/7.0e7，故此樣本數**不可能**顯示新碼較好；事前即不作 floor 優勢的主張。
- 決定規則：u8 之下若 waterfall 沒有可測改善、floor 又量不出差別，就寫「新碼沒有已證明的價值」。

## 記錄 6（結束時）
- Amp 5 IS 因排程錯誤延到最後才跑，樣本數 1e5（amp 7 為 3e5）；E5-P22 的兩個 seed 都不符最大權重占比門檻。
- P2：兩個家族都**失敗**（第 1 項不符，第 2 項未完成）。
