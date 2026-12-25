# E9a 事前判準（寫於決定性模擬之前；修改一律附時間與理由）

日期：2026-12-25 11:29 UTC。payload 4KB＋512 bits（K=33280），dv=4，Z=256，kb=130 block columns；碼率只由 block rows 數 mb 改變。

## 定義
- `u8`：COMMON3 的參考解碼器，20 次迭代。`a7`：舊解碼器（amp 7、×12/16、20 次）。
- **可用的碼**：girth 8、可編碼（系統位元 ≥33280）、FER 1e-2 有量到。做不出 girth 8 的碼率照實列為「沒有可用碼」；若用 girth 6 的碼補點，必須標明。
- **P 碼**：D=4 時相鄰 layer 不衝突的 pipeline 碼。**U 碼**：不限制 layer 重疊。
- 缺口 gap = MI(FER 1e-2 的 RBER) − 130/nb。只用 130/nb，不把 rank deficiency 算成碼率。

## 失敗分類（每一個 u8 失敗都做）
同一個 frame 用上限 20、40、200 重解，不改 seed：
- `slow`：200 次內解開 → 迭代不足。
- `stuck-small`：200 次仍失敗，最後 10 次迭代的最小殘留 ≤20 bits → **floor 型**。
- `stuck-large`：200 次仍失敗，殘留 >20 bits → **waterfall 型**。
- `undetected`：syndrome 為 0 但碼字錯 → 單獨回報。
stuck-small 另外算 (a,b) 並檢查是否含 (5,8)。a7 的失敗以 20 次時最小殘留 ≤20 bits 且含一個 (5,8) 算「(5,8) 型」。

## 判準
| 編號 | 問題 | 判準 |
|---|---|---|
| H1 | a7 的 FER／(5,8) orbit 數是否為常數 | 同一 RBER（BSC 0.6%），各碼 (5,8) 型失敗數除以 (frames × orbits)。以 C4 的 E4 資料（43/1.83e7，4727 orbits）＝5.0e-10 為參考。各碼 Poisson 95% CI 涵蓋參考值的 [0.67, 1.5] 倍範圍，且合併值落在此範圍 → **成立**；任一碼 CI 完全在範圍外 → **不成立**；其他 → 未定 |
| H2 | E5 推論「碼率 0.867 的 a7 floor 約為 C4 的 1/11」 | 直接模擬的比值，95% CI 涵蓋 1/11 且上限 <1/5 → 支持。注意 RBER 用 0.6% 而非 0.5% |
| H3 | u8 在任何碼率是否看得到 floor | 任一點有 ≥3 個 `stuck-small`，且用新 seed 重現 → 有 floor。否則報 `stuck-small` 的 95% 上限 |
| H4 | 建議設定 | 用新 seed 重跑，RBER@FER 1e-2 與第一次相差 ≤1%；CL2 升級率 95% CI 重疊 |

## 建議設定的選法（事先固定）
- 限制：不可看到 u8 floor；FER 1e-2 的 RBER ≥ C4／u8 的 98%（benchmark v1 的 2% 規則，此處以 C4 自己的 u8 為準）。更高碼率若達不到此限制，只列為取捨點。
- 省電：在符合限制者中，使 RBER 0.4% 的「CL2 平均迭代 × edges ÷ payload」與升級率最低；增加 parity 必須換到至少等比例的好處，否則選 parity 少者。
- 吞吐量：使 RBER 0.6% 的「平均 u8 迭代 × pipeline cycles/iter」最低；同值時選 parity 少者。
- 只從糾錯端判斷，不含面積與時脈。

## Seeds
調整與試跑 7；主掃描 9001 起；floor 9101 起；驗證 9901 起。每點附 Clopper-Pearson 95% CI；0 錯誤報上限。
IS 不使用（舊清單不適用於 u8）。

## 補充 1（13:36 UTC，已看過 u8 waterfall 與 P20 0.9% 的 18 個失敗，尚未跑 fw）
- 觀察：P20 在 0.9% 的 18 個 u8 失敗，錯誤 bit 數全部在 424–443（平均值 346，標準差 18.5），也就是「雜訊特別重的 frame」。
- 新增分析：BSC 上 FER(p)=Σ_w Binomial(w;N,p)·P(失敗|w) 恆成立。直接模擬固定錯誤數 w 的 frames（`e9 fw`，seed 9401＋w）得到 P(失敗|w)，再算各 p 的 waterfall FER。這不用 trapping set 清單。
- 判準：由曲線算出的 FER 要落在直接 MC 的 95% CI 內：P20 0.90%、P18 0.78%、C4 0.66%（E4：7/6.5e6）。不符就不引用外插值。
- 限制（事先寫明）：w 低於量測範圍的部分用下降曲線外插，不能排除低 w 的 floor；所以結果只是「waterfall 本身的 FER」，不是 floor 估計。
- `stuck-small` 的定義修正：200 次時殘留小但再多跑就解開者（`scripts/longrun.py`，2000 次）改列 slow。理由：9 個這種 frame 全部在第 201 次解開，只是剛好在上限時快收斂。
- 13:55 補跑 P20 a7 0.6% 第二個 seed（9111，2.5e7 frames）：第一次 7 個失敗，H2 的上限 <1/5 統計力不足。兩次一律合併計算。
