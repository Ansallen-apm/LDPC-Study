# LDPC 解碼演算法選型：高碼率（0.88–0.94）、長碼（1KB–4KB）QC-LDPC、dv = 3–6

## 0. 先看這裡：證據等級

本 session 的網路設定擋掉 arxiv.org（WebFetch 無法解析）、ieeexplore、MDPI、HAL、Semantic Scholar，因此**沒有讀到任何一篇論文全文**。本文的數字只有兩種來源：

| 標記 | 意義 |
|---|---|
| **[M]** | 本次自寫 Monte-Carlo 實測（條件見 §1）。可重現，但只有一組自建碼，未經第三方 simulator 交叉驗證 |
| **[S]** | 只在搜尋結果的摘要／片段看到，附 URL，**未核對全文，一律視為 unverified** |
| **[K]** | 憑記憶寫出的演算法知識，**unverified**；實作前請對照原論文 |

[M] 與 [S] 的 code、channel、iteration 都不同，不可直接相減比較。

## 1. 結論

### 1.1 建議 shortlist

「RBER@1e-2」是 FER = 1e-2 時可承受的 raw BER，越大越好。[M]，1KB 級 code，AWGN。

| Tier | 名次 | 演算法 | RBER@1e-2 | 儲存 (bit／code bit) | 用途 |
|---|---|---|---|---|---|
| Hard（1 read） | 1 | **Layered NMS，4-bit message，hard input** | 6.52e-3 | 約 11.3 | hard read 的最強選項，與 soft tier 共用硬體 |
| | 2 | **PGDBF**（p = 0.9，w = 1） | 4.95e-3 | 約 2.1 + RNG | 低功耗第一道 decoder |
| | 3 | GDBF（p = 1） | 4.22e-3 | 約 2.1 | 最小面積 baseline |
| | 4 | Gallager-B（b = dv−1） | 3.22e-3 | 約 5.1 | 只當 baseline |
| 2–3 bit | 1 | **Layered NMS，4-bit message，2-bit input** | 14.8e-3 | 約 11.3 | 主力 |
| | 2 | **RCQ 式 layered MS，C2V 存 3-bit** | 14.3e-3 | 約 11.1 | 減少 C2V 寬度與繞線 |
| | 3 | 同上，C2V 存 2-bit（magnitude 1 bit） | 13.0e-3 | 約 10.9 | 極省繞線 |
| | 4 | **PGDBF，2-bit input**（w = {0, 2}） | 10.9e-3 | 約 3.1 + RNG | 低功耗 soft 重試 |
| Full soft | 1 | **Layered NMS，α ≈ 0.7** | 18.7e-3 | 視量化而定 | 主力 |
| | 2 | Layered OMS，β ≈ 0.5–0.8 | 18.5e-3 | 同上 | 省乘法 |
| | 3 | Layered SCMS（α = 0.8）；只測 2-bit input | 15.6e-3 | 多約 8 | 無明顯增益，不優先 |
| | 參考 | Layered SPA | 19.2e-3 | 高 | 只當上界 |

### 1.2 設計上的重點

1. **多一次 soft 資訊比換 decoder 有用。** 同一個浮點 NMS，1-bit → 2-bit input 由 7.82 dB 降到 6.66 dB（**1.16 dB**）；2-bit → 3-bit 再省 0.25 dB；3-bit → 未量化再省 0.05 dB。[M]
2. **NMS 與 SPA 只差約 0.05 dB**（6.364 對 6.318 dB）。[M] 不值得為 SPA 付硬體成本。
3. **2-bit input 的 PGDBF 勝過任何 hard-input decoder**：10.9e-3，比 hard-input NMS 的 6.9e-3 高約 57%。[M] 建議列為重點研究項目。
4. **dc 很大時，縮短 C2V message 幾乎不省記憶體。** min-sum 每個 check 只存 min1、min2、index，成本由 sign bit 主導（§5）。低位元的好處在繞線、shifter 與比較器。
5. **Layered 是必選**：iteration 上限 5 次時比 flooding 好 0.52 dB，上限 40 次時差距消失（約 0.01 dB）。[M]
6. **Error floor 完全沒有驗證**。[M] 只到 FER 約 1e-3，離 UBER 要求差很多個數量級，因此排名只代表 waterfall 區。

## 2. 實測條件 [M]

- **Code**：regular QC-LDPC，全由 weight-1 circulant 組成，隨機 shift，只排除 4-cycle，沒有最佳化 trapping set。design rate 皆為 8/9：
  - 主碼 dv = 4、dc = 36、Z = 256、n = 9216
  - dv = 3：dc = 27、Z = 341、n = 9207；dv = 5：dc = 45、Z = 205、n = 9225；dv = 6：dc = 54、Z = 171、n = 9234
  - 4KB：dv = 4、dc = 36、Z = 1024、n = 36864
- **Channel**：BPSK／AWGN，以 `p = Q(1/σ)` 對應 RBER。表中 dB 是 `10·log10(1/σ²)`，**不是 Eb/N0**。真實 NAND 的 Vth 分布不對稱，此模型未涵蓋。
- **Input**：1-bit 為 hard read；2-bit 為 3 個 threshold（0、±t）；3-bit 為 7 個 threshold。threshold 皆以最大化 mutual information 決定。浮點 decoder 使用各區間的真實 LLR。
- **Iteration 上限**：MS／SPA 20、GDBF 系列 100、Gallager-B 50；syndrome = 0 即停止。
- **統計**：每點收集約 25 個（最終確認 30 個）frame error 後內插。粗估 RBER 誤差約 1–3%，**差距小於 3% 的名次不可信**。多組參數中挑最佳者也有輕微的 selection bias。
- **對稱性檢查**：使用 all-zero codeword。過程中發現第一版把值為 0 的 message 當成正號，等於洩漏答案，使某個 2-bit 設定虛假地追平 full-soft SPA。已改為 0 取 channel sign，並用 all-one codeword 驗證兩者一致；受影響的批次已作廢重跑。**其他 simulator 若用 all-zero codeword，也應做同樣檢查。**

此 rate（8/9）的 Shannon limit（自行數值計算）：hard 14.8e-3（6.75 dB）、2-bit 25.1e-3（5.83 dB）、soft 29.3e-3（5.53 dB）。

## 3. 實測結果 [M]

### 3.1 主碼（1KB 級，dv = 4）與 4KB

| Decoder | Input | 1KB @1e-2 | 1KB @1e-3（獨立 seed） | 4KB @1e-2 |
|---|---|---|---|---|
| SPA | soft | 19.2e-3 | 17.9e-3 | 20.8e-3 |
| NMS α = 0.7 | soft | 18.7e-3 | 17.8e-3 | 20.4e-3 |
| NMS α = 0.7 | 3-bit | 18.2e-3 | 17.1e-3 | 19.7e-3 |
| NMS α = 0.7 | 2-bit | 15.7e-3 | 14.6e-3 | 17.3e-3 |
| NMS，4-bit message | 2-bit | 14.8e-3 | 13.8e-3 | 16.3e-3 |
| RCQ 式，3-bit C2V | 2-bit | 14.3e-3 | 13.5e-3 | 15.8e-3 |
| RCQ 式，2-bit C2V | 2-bit | 13.0e-3 | 11.9e-3 | 14.3e-3 |
| PGDBF w = {0, 2} | 2-bit | 10.9e-3 | 9.6e-3 | 11.8e-3 |
| NMS α = 0.7 | hard | 6.93e-3 | 6.25e-3 | 8.14e-3 |
| NMS，4-bit message | hard | 6.52e-3 | 5.90e-3 | 7.63e-3 |
| PGDBF w = 1 | hard | 4.95e-3 | 4.17e-3 | 5.62e-3 |
| Gallager-B b = 3 | hard | 3.22e-3 | 1.79e-3 | 3.67e-3 |

- 1KB → 4KB：NMS soft 改善約 0.15 dB；hard input 改善約 0.21 dB。
- Gallager-B 從 1e-2 到 1e-3 掉了約 44%，曲線明顯變平，不適合單獨使用。

### 3.2 Schedule（NMS α = 0.7，2-bit input，RBER@1e-2）

| 最大 iteration | Layered | Flooding | 差距 |
|---|---|---|---|
| 5 | 13.2e-3 | 9.2e-3 | 0.52 dB |
| 10 | 14.9e-3 | 13.3e-3 | 0.18 dB |
| 20 | 15.7e-3 | 15.1e-3 | 0.06 dB |
| 40 | 15.8e-3 | 15.7e-3 | 約 0.01 dB |

Layered 10 次就只比 40 次差 0.09 dB，**建議硬體以 8–12 次為設計點**。

### 3.3 Column weight（同為 rate 8/9、n ≈ 9.2k，取試過的最佳參數，RBER@1e-2）

| dv | NMS soft（α = 0.65） | NMS 2-bit | NMS hard | PGDBF hard | PGDBF 2-bit | Gallager-B |
|---|---|---|---|---|---|---|
| 3 | 17.6e-3 | 14.6e-3 | 5.59e-3 | 3.12e-3 | 5.5e-3 | 0.76e-3 |
| 4 | 18.7e-3（α = 0.7） | 15.7e-3 | 6.93e-3 | 4.95e-3 | 10.9e-3 | 3.22e-3 |
| 5 | 17.4e-3 | 14.9e-3 | 6.86e-3 | 5.64e-3 | 10.0e-3 | 3.14e-3 |
| 6 | 15.5e-3 | 13.6e-3 | 6.45e-3 | 5.30e-3 | 9.9e-3 | 2.54e-3 |

**dv = 4 是 waterfall 的甜蜜點**；若 hard BF 是主要工作模式，dv = 5 更好。dv = 3 對 BF 很差。dv = 5–6 預期有較低 error floor [K]，但本次未驗證。

### 3.4 其他變體（dv = 4，1KB）

| 變體 | 結果 | 判斷 |
|---|---|---|
| Momentum，hard input | ρ = (2,1) 4.91e-3；(2,2,1,1) 4.65e-3；(4,3,2,1) 4.44e-3；無 momentum 4.95e-3 | 在 p = 0.9 之上**沒有增益**；p = 1 時 (4,3,2,1) 由 4.22e-3 升到 4.52e-3，可當作免 RNG 的替代 |
| Momentum，2-bit input | ρ = (2,1) 11.1e-3，無 momentum 10.9e-3 | 在誤差範圍內 |
| Tabu（剛翻轉的 bit 永久或 1 輪禁翻） | 永久 1.71e-3；1 輪再接 (2,1) 4.35e-3 | 此參數下變差；未完整搜尋 tabu list |
| PGDBF 最大 iteration | 20 次 3.79e-3、100 次 4.95e-3、300 次 5.24e-3 | BF 需要很多輪 |
| NGDBF（full-soft input） | w = 0.3：11.0e-3；w = 0.4：9.9e-3；w = 0.75：5.2e-3 | 最佳 w 仍在搜尋邊界，可能還有空間；未含 smoothing |
| One-minimum MS（min2 = min1 + d） | d = 2：13.6e-3；d = 3：13.7e-3；d = 1.5：9.3e-3 | 比 two-min 差約 0.22 dB，且對 d 非常敏感 |
| SCMS α = 0.8 | 15.6e-3，NMS 15.7e-3 | 無增益 |
| OMS β = 0.3／0.5／0.8 | 17.7／18.5／18.5e-3 | 與 NMS 相當 |
| 3-bit 線性 NMS（V、R 皆 ±3，lv = {1, 4}） | 13.2e-3 | 輸給 3-bit 非均勻 RCQ |

未實測：FAID、TBF、column-layered、informed dynamic scheduling、neural MS、後處理。

## 4. 可直接實作的更新式

符號：`N(c)`、`M(v)` 為鄰居集合；`L_v` 為 channel LLR；`R_cv` 為 C2V；`Q_vc` 為 V2C；`s_c ∈ {0,1}` 為 syndrome；`sgn(0)` **取 channel sign**。

### 4.1 Layered NMS／OMS（主力）

```
初始化：P_v = L_v ; R_cv = 0
每個 layer 的每個 check c：
  Q_vc = sat_q(P_v − R_cv)
  S    = ∏ sgn(Q_vc)
  min1, min2, idx = |Q_vc| 的最小、次小、最小位置
  m_v  = (v == idx) ? min2 : min1
  R'_cv = S · sgn(Q_vc) · f(m_v)
  P_v  = sat_a((P_v − R_cv) + R'_cv)
  R_cv = R'_cv
NMS：f(m) = α·m          OMS：f(m) = max(m − β, 0)
停止：所有 check 的 parity 為 0
```

實測過的定點設定（`round(x) = floor(x + 0.5)`，f(m) = round(0.75·m)）：

| 項目 | Hard input | 2-bit input |
|---|---|---|
| Channel LLR 整數值 | ±5 | 弱 ±2、強 ±7 |
| Q 飽和（4-bit） | ±7 | ±7 |
| P 飽和（6-bit） | ±31 | ±31 |

- 0.75 = `m − (m >> 2)`，只需一個加法器。
- P 縮到 5-bit（±15）時，lv = {2, 7} 會掉到 10.1e-3；必須改用 {1, 5} 才回到 13.9e-3（此組來自作廢批次，僅供參考，需重測）。
- **Channel LLR 的取值比 message 位元數更敏感**：hard input 由 ±5 改 ±3，RBER 由 6.52e-3 降到 5.72e-3。
- Message 由 4-bit 加到 5-bit（P 7-bit）**完全沒有改善**（14.83e-3 對 14.82e-3）。
- 浮點 α 建議：dv = 4 用 0.7；dv = 3 用 0.75；dv = 5–6 用 0.5–0.6。

### 4.2 RCQ 式低位元 layered MS

與 4.1 相同，但 Q 內部保留 5-bit（±15），C2V 只存 magnitude 的 index：

| C2V 寬度 | Channel LLR | m 的分段 threshold | 重建值 |
|---|---|---|---|
| 3-bit | {2, 7} | 1, 3, 6 | 0, 1, 3, 5 |
| 2-bit | {1, 5} | 4 | 1, 3 |

即 `m < 1 → 0`、`1 ≤ m < 3 → 1`，依此類推。這是**手調、不隨 iteration 改變**的表。正規 RCQ／MIM 以 density evolution 或 mutual information 為每個 iteration（或 layer）設計表格 [K]，理應更好，是值得做的下一步。

2-bit C2V 搭配 hard input 不好：最佳只有 4.35e-3，輸給 PGDBF。

### 4.3 PGDBF／GDBF／momentum

```
y_v = channel hard bit ; x_v = y_v ; w_v = channel 權重 ; l_v = ∞
每次 iteration：
  s_c = XOR_{v∈N(c)} x_v ;  全為 0 則停止
  E_v = w_v·(1 − 2(x_v ⊕ y_v)) + Σ_{c∈M(v)} (1 − 2 s_c) + ρ[l_v]
  E_th = min_v E_v + δ
  若 E_v ≤ E_th，以機率 p 翻轉 x_v，並令 l_v = 0；否則 l_v = l_v + 1
```

- 此形式與公開程式碼的 momentum GDBF 實作一致（https://github.com/paunovicbranko/decoding_LDPC_codes ，已讀原始碼；該 repo 是學生專案，不是原作者）。
- **建議**：p = 0.9、δ = 0、ρ = 0。Hard input：w = 1（dv = 3–4），w = 2（dv = 5–6）。2-bit input：弱 0、強 2（dv = 4–5）；dv = 6 用 0、3。
- w 選錯代價很大：dv = 4、2-bit input 下 {0, 3} 只剩 4.4e-3，{0, 2} 為 10.9e-3。
- δ = 1 變差（配 ρ = (4,3,2,1)，w = 1：4.44e-3 → 3.98e-3）。
- 硬體代價：全域 `min_v` 需要一棵大型比較樹。E 只有少數離散值，可改成 one-hot OR 或上一輪 threshold；後者的損失尚未測。

### 4.4 NGDBF

```
E_v = x_v·y_v + w·Σ_c s_c + q_v ,   x, s ∈ {±1} ,  q_v ~ N(0, η²σ²)
E_v < θ_v → 翻轉 ；否則 θ_v ← λ·θ_v
```

本次用 w = 0.3、η = 0.8、θ = −0.7、λ = 0.99、y 截到 ±2.5。文獻對 PEGReg504x1008（rate 1/2）用 T = 300、w = 0.816、λ = 0.98、θ = −0.6、η = 0.75 [S]（https://digitalcommons.usu.edu/cgi/viewcontent.cgi?article=8583&context=etd 或同次搜尋的相關論文）。**該參數不適用本碼率**：我們測到 w 越小越好。

### 4.5 Gallager-B

```
C2V：r_cv = XOR_{v'≠v} q_v'c
V2C：q_vc = y_v ⊕ [ Σ_{c'≠c} (r_c'v ≠ y_v) ≥ b ]
判決：x_v = y_v ⊕ [ Σ_c (r_cv ≠ y_v) ≥ floor(dv/2) + 1 ]
```

高 dc 下**一定要用 b = dv − 1 起步**。dv = 4 一開始就用 b = 2 會發散。

### 4.6 其他（更新式為 [K]，未實測或未核對）

- **SCMS**：若 `sgn(Q_new) ≠ sgn(Q_old)` 且 `Q_old ≠ 0`，則 Q_new = 0。規則本身有 [S] 佐證（https://arxiv.org/pdf/0803.1090 ）。每 edge 多 2 bit。
- **One-min MS**：`min2 ≈ min1 + d`，在浮點 LLR 尺度下 d ≈ 2。
- **FAID（3-bit、dv = 3）**：`Φ_v` 為查表，check 端與 MS 相同。沒有取得原始 LUT，**本文不提供表格**，以免誤導。
- **SP-MS**：message 不取 0，sign 由 channel sign 打破平手 [S]。精確公式未取得。
- **Neural MS**：`f(m) = α^(t)·m`，α 依 iteration 或 check 是否滿足而定；離線訓練，推論硬體等同 NMS 加一個小表。
- **Bias 後處理**：NMS 卡住後，將 unsatisfied check 的 `|R|` 調大、相鄰 satisfied check 的 `|R|` 調小，再跑數次。
- **Backtracking**：卡住後選一個與 unsatisfied check 相鄰的 bit，翻轉其 channel 值並重啟，失敗則換下一個。

## 5. 每 edge 成本

以 n = 9216、dv = 4、dc = 36 推算（自行計算，**非合成結果**）。Check 狀態 = min1 + min2 + 6-bit index + 36 sign。

| 演算法 | Check 狀態 | 每 edge | 加上 bit 端 | 合計／code bit |
|---|---|---|---|---|
| Layered NMS 4-bit | 3+3+6+36 = 48 | 1.33 b | P 6 b | 11.3 |
| Layered RCQ 3-bit | 2+2+6+36 = 46 | 1.28 b | P 6 b | 11.1 |
| Layered RCQ 2-bit | 1+1+6+36 = 44 | 1.22 b | P 6 b | 10.9 |
| One-min MS 4-bit | 3+6+36 = 45 | 1.25 b | P 6 b | 11.0 |
| SCMS 4-bit | 48 | 1.33 + 2 b | P 6 b | 19.3 |
| Gallager-B | 1 b／edge | 1 b | y 1 b，syndrome 0.11 | 5.1 |
| GDBF hard | 只有 syndrome | 0.03 b | x、y 各 1 b | 2.1 |
| GDBF 2-bit input | 只有 syndrome | 0.03 b | x、y、可靠度各 1 b | 3.1 |
| 未壓縮 5-bit SPA | 5 b／edge | 5 b | P 約 7 b | 27 |

- 不含 input double buffer、pipeline register、code parameter ROM。
- MS 每 edge 邏輯：1 個減法、1 個 min1／min2 比較單元、1 個加法、2 次 barrel shift。α = 0.75 的乘法每個 check 只需做 2 次。
- GDBF 每 edge 邏輯：1 個 XOR 加上 1-bit 累加；每 bit 一個約 3–4 bit 的 E 與 threshold 比較。
- **從 NMS 換成 GDBF，記憶體降為約 1/3.6（2-bit input）到 1/5.4（hard input）；從 4-bit NMS 換成 2-bit C2V 只省約 4%。**

## 6. 文獻數據 [S]（全部未核對全文）

| 主題 | 數字與條件 | 來源 |
|---|---|---|
| RCQ | (9472, 8192)：3-bit layered RCQ 對 5-bit OMS，LUT 與繞線減少 >10%、register 減少 >6%，效能相當 | https://arxiv.org/abs/2111.08920v2 |
| RCQ FPGA | (16384, 8192)：4-bit 比 OMS 好 0.03 dB，register 少 12%；3-bit 差 0.09 dB，LUT 少 15%、register 少 18% | https://arxiv.org/abs/2104.09480v1 |
| MIM-QMS | rate 0.84：(4,12) 與 4-bit LUT decoder 差 <0.05 dB | https://arxiv.org/pdf/2011.13147 |
| SP-MS | 對 OMS 最多 0.43 dB，記憶體／繞線最多省 40%；3-bit SP-MS 約等於 5-bit OMS；code 不明 | https://ieeexplore.ieee.org/document/9493163 |
| NMS／OMS | α = 1.25（除數）、β = 0.15 時與 BP 差約 0.05 dB；code 不明 | https://www.researchgate.net/publication/3161690_Reduced-Complexity_Decoding_of_LDPC_Codes |
| One-min 改良 | (2048, 1723)：面積約省 35%，頻率約高 57% | https://dspace.networks.imdea.org/bitstream/handle/20.500.12761/706/SMA_BIN_CSSP.pdf?sequence=1 |
| FAID | (7807, 7177)、180 nm：同 throughput 只需 MS 的 52% 面積，error floor 更好 | https://repository.arizona.edu/bitstream/10150/641969/1/Finite%20Alphabet%20Iterative%20Decoders%20for%20LDPC%20codesOptimization,%20Architecture%20and%20Analysis.pdf |
| NGDBF | 與 BP 差 0.5 dB 以內（數個測試碼） | https://arxiv.org/pdf/1402.2773 |
| GDBF + momentum | 接近浮點 BP，error floor 可更好；測試碼 z = 54、12×24，屬 rate 1/2 短碼 | https://arxiv.org/pdf/2204.02359 |
| UP-GDBF | 4KB NAND decoder，19.3 Gb/s，可承受 138 個 error bit，宣稱無 error floor；rate 與 dv 未知 | https://ieeexplore.ieee.org/document/9902993 |
| Multi-column 平行 | rate 0.9、4-bit、90 nm：3.49 Gb/s、2.93 mm² | https://www.jstage.jst.go.jp/article/elex/15/10/15_15.20180397/_pdf |
| Hard／soft 差距 | 廠商投影片：BF 比 NMS 差約 1 dB；加 1 個 soft bit 約 +1.2 dB、3 個約 +1.5 dB | https://www.inc.cuhk.edu.hk/wp-content/uploads/INC/default/files/seminars/slides/SSD_LDPC%20Talk.pdf |
| Bias 後處理 | 802.3an (2048, 1723)：極低 BER 區改善超過 2 個數量級，BER 1e-12 以下無 floor | https://web.eecs.umich.edu/~zhengya/papers/zhang_globecom08.pdf 及同作者後續文件 |
| Quasi-uniform 量化 | (640, 192)：(3+1)-bit 的 floor 低於 8-bit uniform | https://arxiv.org/pdf/1212.6465 |
| SP-MS error floor | 802.3ca EPON：對 dv = 3 節點加權，floor 降低超過 3 個數量級 | https://arxiv.org/abs/2206.11532 |
| Neural MS | WiMAX n = 576、rate 3/4：floor 起點 FER 改善超過 2 個數量級（二手摘要） | https://arxiv.org/pdf/2310.07194 ；程式碼 https://github.com/ghy1228/LDPC_Error_Floor |
| VCRBP | 最多 8 iteration、FER 1e-4：比 RBP 好約 0.3 dB；code 不明 | https://ieeexplore.ieee.org/abstract/document/4895535/ |

交叉對照：廠商投影片的「加 1 個 soft bit 約 +1.2 dB」與本次 [M] 的 1.16 dB 相近；3 個 soft bit 的 1.5 dB 對應 [M] 的 3-bit input 1.41 dB，但兩者量化定義可能不同。

## 7. 各類別的取捨

- **Hard**：PGDBF 是低功耗首選；真的只剩 hard read 時，用 NMS 可再多約 0.33 dB（4-bit 定點，7.90 對 8.23 dB）。Momentum 的文獻增益主要在短碼與 rate 1/2，在本碼上未重現；ρ 只試了 5 組，不能說它無效。
- **Schedule**：row-layered。Column-layered 適合逐 column 讀入的低延遲架構 [K]，未測。Informed dynamic scheduling 需要全域搜尋最大 residual，和 QC 平行架構衝突，不建議。
- **Learned**：只把訓練當作離線調 α 的工具，不改 datapath。
- **後處理**：先做 bias 或 backtracking，兩者能重用 NMS 硬體。OSD 對 n > 9k 需要約 1000 × 9216 以上的 GF(2) 消去，不建議放進 datapath。Erasure／genie 式解碼需要外部資訊（例如 RAID），屬系統層。

## 8. 建議下一步

1. 用 AFF3CT 或另一套獨立 simulator 重現 §3.1 的至少 3 個點。
2. 換成有最佳化 girth 與 trapping set 的碼，在 FPGA 或 importance sampling 下測到 FER ≤ 1e-9，再決定 dv = 4 或 5。
3. 用 density evolution 設計每 iteration 的 RCQ 表，取代 §4.2 的手調表。
4. 對 2-bit input PGDBF 做深入搜尋：p、w、非全域 threshold、減少 iteration。
5. 以不對稱 NAND Vth 模型與 read-reference 偏移重測。
6. 開放 arxiv.org 等網域後，核對 §6 所有數字，並取得 FAID LUT 與 SP-MS 公式。
