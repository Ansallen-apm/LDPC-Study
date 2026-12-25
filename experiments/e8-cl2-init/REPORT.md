# E8：降低 CL2 初始 syndrome pass 的能耗

標記：[測] RTL／gate-level 模擬量測；[合] 合成＋placement 估計線長＋實際 toggle；[模] 模型。沒有 P&R。channel 為合成的 BSC，刺激一律是**隨機 codeword 加錯誤**。

## 1. 結論

1. **最好的設計 `bf_d` 把初始 pass 從 12.75 降到 5.92 nJ/frame（0.46 倍），通過「至少減半」判準** [合]。CL2 面積 −2.5%，載入 cycles 不變。
2. **其他三個候選都沒過減半判準**：`bf_g` 0.61、`bf_n` 0.53、`bf_r` 0.51 倍。`bf_d` 的最後一步是看過 `bf_g` 結果後才加的，不是事前指定。
3. **解碼能耗同時降到 0.52–0.56 倍**，每次迭代 3.36→1.75 nJ（0.2%）。這比初始 pass 的節省更大，原本不在目標內。
4. **A/B 每 frame 能耗（E6 min-sum、理想逐層停止）：0.168／0.128／0.155 → 0.082／0.064／0.093**（0.2／0.4／0.6%）[模]。
5. **減半的結論依賴單元間導線模型。** 導線長度減半時為 0.54 倍，導線設為 0 時為 0.68 倍，兩者都不過門檻。
6. **Weight popcount 切成 pipeline 後在單元層級達到 1.04 GHz**（原約 0.43 GHz），每次非 kick 迭代多 1 cycle。計入 syndrome 到該單元的延遲後估計約 0.98 GHz，**1 GHz 沒有餘裕**。

## 2. 12.75 nJ 花在哪裡（基準重跑，0.2%）[合]

E6 為 12.80，本次重新合成與模擬得 12.75（−0.4%）。

| 部分 | nJ | 其中 glitch |
|---|---|---|
| 寫回 shifter 到 syndrome 的導線 | 4.61 | 3.07 |
| 寫回 shifter（17 條） | 2.40 | 0.96 |
| Syndrome register 與 XOR | 2.02 | 0.60 |
| y 儲存與載入資料輸入 | 1.12 | 0 |
| Syndrome 到讀 shifter 的導線（載入時無用） | 1.10 | 0 |
| 讀 shifter 內部（載入時無用） | 0.79 | 0 |
| Clock root 與 tree | 0.33 | 0 |
| flip／載入資料到 shifter 的導線 | 0.27 | 0 |
| Weight 單元輸入（載入時無用） | 0.11 | 0 |

- E6 的 RTL **本來就是載入時順便累積 syndrome**，沒有另外讀一次陣列，所以這個候選方向沒有剩餘空間。
- 最大宗是寫回路徑（55%），glitch 占全部 36%。純粹無用的讀取側 toggle 占 16%。

## 3. 設計與結果 [合]

| 設定 | 內容（逐步累加） | init nJ | 倍率 | 解碼倍率 | 面積 |
|---|---|---|---|---|---|
| `bf0` | E6 原設計 | 12.75／12.84／12.77 | 1 | 1 | 97.4k µm² |
| `bf_g` | 載入時隔離 syndrome 輸出；寫回 shifter 後加 low-phase latch；無 flip 時不更新 shift | 7.81／7.81／7.81 | 0.61 | 0.67–0.71 | +1.6% |
| `bf_n` | ＋每個 column slot 一條固定 shift 的 lane，rotator 17→12（讀、寫皆是） | 6.83／6.82／6.82 | 0.53 | 0.61–0.65 | −3.9% |
| `bf_r` | ＋radix-4 one-hot shifter | 6.58／6.57／6.57 | 0.51 | 0.52–0.56 | −2.2% |
| **`bf_d`** | ＋layer 選擇移到 shifter 端；同 slot 的 lane 用 OR 合併、只在 slot 間 XOR | **5.92／5.91／5.91** | **0.46** | **0.52–0.56** | **−2.5%** |

三個數字依序為 RBER 0.2／0.4／0.6%。`bf_n` 起的面積含 pipelined weight 單元。

- **固定 shift 的代價是把每個 block column 的 bit 重新編號**（旋轉）。碼相同、只是位置改名，但 encoder 與 min-sum 的首次 shift 表要用 `C4z.txt`。
  已確認 min-sum 只有 `MS_SH1` 一張表改變，E6 的 min-sum RTL 用新表 40 frames mismatch 0 [測]。
- `bf_d` 剩餘的 5.92 nJ：shifter 2.14、y 儲存 1.13、syndrome 0.98、導線 1.32、clock 0.34。

### 沒有採用的想法

| 想法 | 結果 |
|---|---|
| 挑選 column 順序讓 partial syndrome 安靜 | 無效。隨機資料每次 XOR 都約翻轉一半；200 種隨機分組中最好的只少 13%，來自同組撞到同一 row [測] |
| Row-wise 累積，每個 syndrome bit 只寫一次 | 未實作。register toggle 可降到 1%，但每個 edge bit 仍要經過 shifter，且需要約 37 條 lane 或把 y 重讀約 4 次；能省的 register 部分在 `bf_d` 已只剩約 1 nJ [模] |
| 用 all-zero codeword 估能耗 | 不可。toggle 只有真實值的 1% [測] |

## 4. 判準（PREREG）

| 判準 | `bf_g` | `bf_n` | `bf_r` | `bf_d` |
|---|---|---|---|---|
| C0 基準重現 ≤3%（實測 0.4%） | 過 | 過 | 過 | 過 |
| C1 init ≤0.50 | **未過** 0.61 | **未過** 0.53 | **未過** 0.51 | 過 0.46 |
| C2 面積 ≤ +5% | 過 | 過 | 過 | 過 |
| C3 bit-exact | 過 | 過 | 過 | 過 |
| C4 解碼能耗 ≤1.02 | 過 | 過 | 過 | 過 |
| C5 cycles 不增加（weight 除外） | 過 | 過 | 過 | 過 |
| C6 路徑不慢超過 5% | **未過** +13% | **未過**（寫回路徑同 `bf_g`） | **未過** 約 +13–15% | 過 −5% |
| P1 weight slack ≥0，≤2 cycles | – | 過 | 過 | 過（+38 ps，+1 cycle） |

**驗證 [測]**：每個設定 Z=256、1050 frames（0.2／0.4／0.6／0.75%，含 75 個解碼失敗），對原碼的 E6 參考模型比較載入後 syndrome、hard decision、
迭代數、group 數與成功旗標，mismatch 全為 0。最終 RTL 以新 seed 對五個設定各再跑 220 frames，也是 0。所有 gate-level 單元對 RTL trace mismatch 為 0。
負向對照（不還原 bit 編號）3/3 frames 不符，表示檢查有效。`bf_d` 第一版有錯（參數沒傳進子模組），由這個檢查抓到並修正。

## 5. 時序與延遲 [合]

| 路徑（1 GHz，不含單元間導線） | `bf0` | `bf_g` | `bf_r` | `bf_d` |
|---|---|---|---|---|
| flip → shifter → syndrome register，剩給導線的 slack | 262 ps | 164 ps | 152 ps | 299 ps |
| syndrome → 讀 shifter → register | 487 ps | 464 ps | 474 ps | 474 ps |

- Latch 在後半 cycle 才打開，因此 `bf_g`／`bf_r` 的寫回路徑變慢；`bf_d` 的 syndrome 合併邏輯較快，補回來。
- Latch hold 餘裕約 160 ps（未含 clock skew）。Clock gate 太慢會出現 race，第一版就發生過，P&R 時要特別約束。
- Weight：`bf0` slack −1.3 ns；新設計三級，+38 ps。第三級與下一輪第一組讀取重疊，所以只多 1 cycle。從 syndrome 輸入到第一級的 slack 為 183 ps，
  估計外部延遲約 205 ps，因此約差 20 ps。再切一級（多 2 cycles）可解，未做。
- 每 frame cycles：109.1→111.1、165.8→168.4、383.0→388.4（+1.4–1.8%）[測]。不影響載入時間。

## 6. A/B 每 frame 能耗 [模]

公式（nJ，`scripts/ab_energy.py`，min-sum 能耗為輸入）：
`E_A = it_CL2·e_CL2 + e_init + fb·e_MS + esc·e_load`；`E_B = (layers/16)·e_MS + e_load`

| RBER | A，`bf0` | A，`bf_d` | B | A/B 舊 | **A/B 新** | init 占 A |
|---|---|---|---|---|---|---|
| 0.2% | 23.2 | 11.4 | 137.8 | 0.168 | **0.082** | 52% |
| 0.4% | 28.4 | 14.3 | 221.7 | 0.128 | **0.064** | 41% |
| 0.6% | 58.9 | 35.4 | 379.7 | 0.155 | **0.093** | 17% |

- `bf_d` 的 ρ 為 0.019–0.021（原 0.036–0.038）。
- 代入 E7 **尚未定稿**的 `u8b` 數字：A/B 為 0.075／0.060／0.088。定稿後用 `--ms`、`--lay`、`--fb` 重算。
- **載入成本的公平性**：B 也付載入，E6 量得 5.6 nJ/frame，已計入 B，與 `bf_d` 的 5.9 nJ 相當。兩邊都漏算載入匯流排：CL2 約 0.23 nJ（含輸入 register），
  min-sum 約 2.1 nJ，補上後對 A 更有利。
- **最佳化不對稱**：latch、隔離與 radix-4 shifter 也能用在 min-sum，這裡沒做。若 min-sum 能去掉全部 glitch（E6 的 0.72 倍），0.2% 的 A/B 約 0.11。
- E6 的「不利假設全疊加」角落沒有重算。

## 7. 敏感度與限制

| 假設（0.2%，相對同假設的 `bf0`） | `bf_g` | `bf_r` | `bf_d` init | `bf_d` 解碼 |
|---|---|---|---|---|
| nominal | 0.61 | 0.52 | **0.46** | 0.52 |
| 單元間導線 ×0.5 | 0.71 | 0.60 | **0.54** | 0.57 |
| 單元間導線 0 | 0.88 | 0.74 | **0.68** | 0.62 |
| 單元間導線 ×2 | 0.51 | 0.43 | **0.39** | 0.45 |
| Clock tree ×5 | 0.63 | 0.54 | **0.49** | 0.60 |
| 無 glitch（兩者） | 0.78 | 0.68 | **0.63** | 0.68 |

- `bf_d` 的寫回匯流排由 12 條多扇出改為約 74 條單扇出（每條 256 bits）。總線長較短，但**繞線擁塞沒有評估**，要 P&R 才知道。
- 跨單元 glitch 檢查：把一個 syndrome layer 與其 7 條 lane 合成在一起，載入能耗是分開計算的 0.97（`bf0`）、0.98（`bf_g`）、0.78（`bf_d`）倍，前兩者沒有漏算。
  `bf_d` 的比值較低是因為合成在一起的版本只有一個輸出目的地，少了其他 layer 的 gate，因此只能說沒有看到漏算。
  `bf0` 解碼則為 1.16 倍，表示 E6 稍微低估基準的解碼能耗。
- 每個 RBER 只有 6 frames，且三個 RBER 用相同的 6 個 codeword，沒有信賴區間。只做 ASAP7 與 C4；Nangate45、C4-orth、其他平行度沒做。
- 控制邏輯、shift 與 select 的 register 未計（與 E6 相同）；`bf_d` 每條 lane 多出的 select latch 已計入。

## 8. 檔案

`reproduce.sh E6WORK WORK ORFS` 重跑全部。結果：`e8_energy.csv`、`breakdown.csv`、`ab_energy.csv`、`verify.jsonl`、`dse_rows.csv`。
RTL 以參數 `ISO`、`LATCH`、`WP`、`DMX`、`ORD`、`OM` 切換，全為 0 即 E6 設計。工具與函式庫同 E6，未放入 repo。
