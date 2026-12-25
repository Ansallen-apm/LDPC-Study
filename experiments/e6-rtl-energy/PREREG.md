# E6 事前登記（在任何功耗結果產生之前寫下）

寫下時間：2026-12-25 UTC，尚未合成、尚未跑任何 power。

## 定義
- ρ = e(CL2)/e(MS)。e = 解碼期間總能量 ÷ 迭代次數，同一 RBER、同一製程庫、同一電壓、含 storage、shifter、clock pin。
- 主設定（nominal）：CL2 Pc=4、更新延遲 2；MS qm=4、qp=6、amp 7、0.75、每 cycle 一層；C4；ASAP7 RVT TT 0.7 V；
  flop-based storage＋clock gating；含 wire model；toggle 取自實際解碼。
- CL2 初始 syndrome pass 不算進 ρ，但算進每 frame 能耗曲線（另列）。
- MS 的實作選擇（數值格式、pipeline 深度）若有多種，主設定取 **MS 能耗較低**者（對 A 保守）。
- 不確定範圍 = 敏感度項目（storage 種類、wire、glitch、clock tree、pipeline、數值格式、製程庫、3-bit MS）單獨改變時 ρ 的最小到最大，
  另報一個「全部不利 A」的合併角落。

## 判準（來自任務與 E1 §4.2，不是本實驗訂的）
| 條件（每個 RBER 分別判） | 結論 |
|---|---|
| ρ 範圍上端 ≤ 0.20 | A 通過保守門檻：能耗至少減半 |
| ρ 範圍上端 ≤ 0.26 | A 通過名目門檻 |
| ρ 範圍下端 > 0.40 | A 比單獨 MS 差，選 B |
| 範圍跨過任一門檻 | 對該門檻 **undecided**，並說明什麼能定案 |

以 0.2、0.4、0.6% 量測；另以 E1 量測的平均迭代與失敗率重算 E_A/E_B，0.6% 的門檻依 E1 為 0.20（名目）／約 0.17（保守）。

## Bit-exact 驗證判準
RTL 對 C++ 參考模型：hard decision、迭代（或 layer）數、MS posterior 全部相同，mismatch 必須為 0；gate-level 單元輸出須與 RTL trace 相同。
參考模型本身須與 `fastbf`／`ldpcsim` 在相同 frame 上一致。
