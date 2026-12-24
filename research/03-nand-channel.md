# 03 — NAND flash channel model、soft information 與 LDPC 測試基準

日期：2026-12-24。範圍：評估 LDPC decoder 用的 TLC/QLC 3D NAND 通道、讀取/LLR 模型、可實作 benchmark。

## 0. 證據等級（請先讀）

本次環境的網路政策擋住 arxiv、usenix、microarch、illinois.edu、futurememorystorage 等網站，**沒有讀到任何一篇論文全文**。因此：

| 標記 | 意義 |
|---|---|
| **[S]** | 僅見於搜尋引擎摘要/片段；附來源 URL，但**未經全文核對**，視為 unverified |
| **[M]** | 憑記憶，未查證，不可引用 |
| **[C]** | 本文自行計算（閉式解；TLC 硬讀與 2-bit 軟讀的三個條件另以 2×10⁷ cell Monte Carlo 核對） |
| **[X]** | 本文自訂的合成參數，**不代表任何真實晶片** |

要在正式文件引用任何 [S] 數字前，須先開原文核對。

## 1. 重點結論

1. **沒有找到可直接下載、公開的 TLC/QLC Vth 原始資料集**，也沒有找到「Vth 模型 + LDPC」的現成開源工具（只能說「搜尋未找到」）。建議自建參數化模型，日後以實測資料替換。
2. Gaussian 適合當 baseline；尾部應另以 Student-t 或 normal-Laplace 測試，因為「強信心但錯誤」的 bit 才是 soft decoder 的主要壓力來源 [推論]。
3. 只報 RBER 不夠。同一 RBER 下，0→1/1→0 比例、strong error 比例、頁型、read offset 都會改變 decoder 可用資訊。每個測點應同時記錄 mutual information (MI) 或 GMI。
4. R=0.90 的 asymptotic 上限（BI-AWGN 產生的通道）[C]：硬讀 RBER 1.30e-2、每邊界 3 reads 2.24e-2、無限精度 2.63e-2。**3 reads 已取得大部分增益**，與文獻結論同向（§5）。
5. 讀取電壓偏移比 LLR table 過期更傷。本文合成 TLC 在 shift=0.2 時：固定讀壓 GMI 0.951；同讀壓但換成正確 LLR 0.955；重新校正讀壓 0.980 [C]。因此「read-retry/校正」與「decoder 演算法」必須分開計分。

## 2. Vth 分布模型

| 模型 | 已發表結論 | 用途建議 [X] |
|---|---|---|
| Gaussian | 對 1X-nm MLC 被評為較不準 [S][1]；另一篇 3D charge-trap 研究稱優於 Beta/Gamma、近似常態，但實際分布會左右傾斜 [S][2]；另有 3D NAND 論文稱 Gaussian+additive noise 準確度 >95% [S][3] | baseline，可閉式計算 |
| Normal-Laplace | 準確但計算時間為 Gaussian 的 10.7 倍 [S][1] | 離線擬合真實資料 |
| Modified Student-t | 平均建模誤差約 0.68%，比 normal-Laplace 快 4.41 倍；加 power law 預測 20K P/E 分布的誤差 2.72% [S][1] | 重尾壓力測試 |
| Exponentially modified Gaussian / skew-normal | 曾被提出描述單側尾部 [S][2] | retention 左尾 |
| cVAE-GAN | 以 1X-nm TLC 實測資料訓練，可涵蓋 inter-cell interference (ICI) [S][4] | 需要 pattern-dependent 錯誤時 |

**證據互相衝突**：[4] 的摘要指 normal-Laplace 最佳，而 Student-t 在其 P/E 條件下**高估**錯誤數；[1] 則稱兩者準確度相近。前者 TLC、後者 MLC，指標也不同，不能直接當成 TLC/QLC 的定論。

## 3. 劣化機制與公開數值

| 效應 | 公開資訊 | 模型中的作法 [X] |
|---|---|---|
| P/E | 3D MLC 中 P2/P3 隨 P/E 往低電壓移動，planar 則往高電壓 [S][5]。TLC 研究：MSB 的 ER↔P1 錯誤約 6K 為交叉點、8K 成為主導 [S][5] | 增加 σ；ER 上移 |
| Retention | log(RBER) 與 Vth 皆對 log(t) 近似線性 [S][6]；寫入後約 3 小時內 retention error rate 增加一個數量級 [S][7] | 各 state 下移，高 state 較多，並加寬 |
| Vopt 漂移 | 4000 s 後 Vb、Vc 的最佳讀壓變動 8 與 11 個 voltage steps [S][8]（step 為晶片內部單位） | read-voltage shift 測試 |
| Read disturb | RBER 隨讀取次數線性上升，低 Vth cell 較敏感（MLC）[S][5] | ER 與低 state 上移 |
| Layer variation | 某 MSB page 中間層 RBER 為第 0 層的 **21 倍** [S][7]；使用 variation-aware Vopt 後，最差頁仍 >2 倍於 block 平均 [S][6] | 每頁 RBER 乘 {0.5,1,2} |
| 溫度 | 低溫寫入/高溫讀取時，charge loss 造成的 Vth shift 最多 30% [S][9]；補償後 RBER 最多降 61.34%，測試範圍 −40~120 °C [S][10] | 等效為整體 offset + 加寬 |
| QLC retention 加速 | 單一 Ea 的 Arrhenius 對 3D QLC 不準，Ea 應依溫度與 P/E 變動 [S][11] | 不由 Ea 直接推 benchmark |

### RBER 範圍

- LDPC 常用於 RBER 約 1e-3~1e-2 [S][6]。
- 48-layer 3D TLC 論文使用的 ECC 能力為 72 bits/1 KiB，並以 63 bits/1 KiB 為 RBER 需求 [S][12]；換算分別約 8.79e-3 與 7.69e-3（以 8192 bits 為分母）[C]。前者是**論文假設的 ECC 能力**，不是 LDPC 的 waterfall。
- 同一批 160 顆 3D TLC：0 P/E、3 個月 retention 平均需 4.5 個 retry steps [S][13]。另一篇稱既有方法在 3K P/E 時平均已超過 3 次 retry [S][14]。
- MLC 舊研究以 2.6e-3 作 baseline RBER [S][15]。
- **沒有取得**可信的「TLC/QLC × P/E × retention → RBER」表；QLC 絕對 RBER 尤其缺乏。§8 掃描點因此只以 RBER 命名，不宣稱對應某 P/E 或保存月數。

## 4. Gray mapping 與每頁 reads

| 種類 | 每頁讀壓數 | 備註 |
|---|---|---|
| TLC 1-2-4 | LSB 1、CSB 2、MSB 4 [S][5] | 頁間 RBER/latency 不平衡 |
| TLC 2-3-2 | 兩頁各 2、CSB 3；例：{R1,R5}、{R2,R4,R6}、{R3,R7} [S][16] | 建議主基準 |
| QLC balanced | 3-4-4-4（不同頁序也寫成 4-3-4-4）；每頁最多 4 次 [S][17] | 建議主基準 |

2-3-2 具體 mapping（ER, A…G）：`111 011 001 000 010 110 100 101`，順序 MSB-CSB-LSB [S][18]。以此計算，MSB={R1,R5}、CSB={R2,R4,R6}、LSB={R3,R7} [C]；**不同文獻的 LSB/MSB 命名相反**，程式應以讀壓集合辨識頁型。

QLC mapping（本文搜尋產生的合法 balanced Gray，非廠商 mapping）[X]：

```
S0..S15 = 1111 1110 1100 1101 1001 1000 0000 0100
          0110 0010 1010 1011 0011 0001 0101 0111
b0:{R1,R3,R5,R11} b1:{R2,R8,R13,R15} b2:{R4,R7,R9,R14} b3:{R6,R10,R12}
```

## 5. 讀取流程、軟讀與讀壓放置

典型流程：hard read → hard decode →（失敗）read-retry/校正讀壓 → 2-bit soft → 3-bit soft →（RAID 等，超出本文範圍）。本文術語統一為：

| 模式 | 每個邊界 reads | 每 bit 傳輸 | 輸出字母數 |
|---|---:|---:|---:|
| hard | 1 | 1 | 2 |
| 2-bit soft（1 HB+1 SB） | 3（−d, 0, +d） | 2 | 4 |
| 3-bit soft（1 HB+2 SB） | 7 | 3 | 8 |

同頁各邊界的區間會合併成 HB/SB symbol，所以控制器通常**不知道錯誤來自哪個 R**；cell-level 或三頁聯合資訊應視為額外功能，不可混入基準。

**MMI 放置**：最大化量化通道的 MI。Wang 等人指出少數額外 reads 即取得大部分增益，且對設計良好的 LDPC code，最大 MI 的量化也使 FER 最小 [S][19]。但同組前作也指出，為 full-precision Gaussian 設計的碼在量化通道可能表現不佳 [S][20]，所以 code 與通道應一起評估。

```
I(X;Y) = 1/2 Σ_x Σ_y P(y|x) log2( P(y|x) / (½P(y|0)+½P(y|1)) )
LLR(y) = ln P(y|0)/P(y|1)
GMI(LLR') = max_s>0 { 1 − ½Σ_x Σ_y P(y|x) log2(1+exp(−s·(1−2x)·LLR'(y))) }
```

GMI 用於 stale LLR；對 s 最佳化可排除純 scaling 的影響（純 min-sum 對整體 scale 不敏感，但 offset min-sum 與有限位元飽和仍敏感）。

### LLR table 產生

1. 理想：由模型/已知資料計算 P(y|0)、P(y|1)，每頁型一張表。
2. 訓練與測試資料、seed 必須分離；零計數採 Laplace smoothing（+0.5）。
3. clip 至 ±L_max，再量化為 decoder 輸入位寬；float、6-bit、5-bit、4-bit 都由同一 float 表產生。
4. **非對稱 table 不可強迫 LLR(strong0)=−LLR(strong1)**；另跑一組對稱化 table 作 mismatch 對照。

文獻也支持兩個風險：讀壓過期會產生錯誤 LLR 而解碼失敗 [S][21]；估計電壓很準的策略仍可能在 LDPC decoding 失敗，因為寬的中央區域 LLR 近 0 [S][22]。錯誤非對稱至少有三類：state 間、左移/右移間、layer 間 [S][23]。

## 6. Soft read 的 latency 成本

| 項目 | 數值 | 來源 |
|---|---|---|
| 第一次 sensing / 每加一 level sensing / 每加一 level transfer / 平均 decode | 50 / 14 / 10 / 15 µs | [S][24] |
| 14 µs 的原始背景 | 25 nm **MLC** 的假設/量測，不是現代 3D TLC/QLC | [S][25] |
| 1→7 sensing levels | 85→229 µs；逐級重試累計 1099 µs | [S][26] |
| level 2 / 3 / 4 / 5 / 6 / 7 | 109 / 133 / 157 / 181 / 205 / 229 µs | [S][24][27] |
| QLC read | 約 120–200 µs | [S][28] |

可見的表符合 `T(L)=85+24(L−1) µs`，且 1~7 累加正好 1099 µs [C]，24=14+10。[24] 與 [26] 很可能沿用同一套舊假設，**不是獨立證據**。[27] 對應的 RBER 分段：<5e-3 為 85 µs（出自 [24]），6–8e-3 為 133，8–9e-3 為 157，9–10e-3 為 181，10–12e-3 為 205，12–13e-3 為 229 µs。

建議模型 [X]：`T = Σ_attempt (t_fixed + N_ref·N_read·t_sense + bits_xfer/BW + T_dec)`；做 latency 結論時至少跑「文獻模型 85+24(L−1)」與「專案 NAND datasheet」兩組。注意 level 是「每邊界」還是「每頁總 reads」，兩者相差 2–4 倍。

## 7. UBER / JEDEC、資料與模擬器

- JESD218：UBER = data errors 數 / bits read [S][29]。目標：client ≤1e-15、enterprise ≤1e-16；retention 為 client 30 °C/1 年、enterprise 40 °C/3 個月 [S][30]（來源引用舊版 JESD218A；現行版數值未核對）。
- 若每個失敗的 4 KiB codeword 計一次 data error：`UBER = FER/32768`，故所需 FER 為 3.3e-11（client）與 3.3e-12（enterprise）[C]。若改以錯誤 bit 數為分子結果不同，報告必須註明定義；也應先納入 retry/soft/RAID 後的**最終**失敗率。
- 純軟體 Monte Carlo 通常到不了 1e-11；軟體到 1e-6~1e-7，FPGA/硬體續跑，**禁止由 waterfall 直接外插**（error floor）。

| 工具/資料 | 狀態 |
|---|---|
| MQSim (https://github.com/CMU-SAFARI/MQSim) | 開源 SSD 模擬器 [S]；read-retry 論文是自行修改其 NAND model [S][13]。適合系統 latency，非 bit-level LDPC 通道 |
| MQSim-Next | 論文描述含可調 BCH+LDPC ECC 模型 [S] https://arxiv.org/pdf/2511.03944；是否釋出程式未確認 |
| 3DSim (https://github.com/zuoerfeng/3Dsim) | 3D NAND SSD simulator [S]，error model 未確認 |
| OpenNANDLab、nandsim | 搜尋可見；分別為 SSD/ECC 平台與機率式 bit-error model [S] https://github.com/topics/nand-flash ，品質與授權未查 |
| Flash-Gen / cVAE-GAN 資料 | 有論文 [S][4]，**未找到公開資料/程式** |

## 8. 建議 benchmark（本節數值皆為 [X] 自訂或 [C] 計算）

### 8.0 共通規則

- 約定：bit 0→+1，LLR>0 表示 0。主要 payload 4 KiB；n、R 由 code 決定。比較不同 code 時報實際 R 與距該通道容量的差距。
- **非對稱、多準位、stuck 測試不可只送 all-zero codeword**。用隨機資料經 encoder；沒有 encoder 時，用隨機 mask r：送出 c⊕r，接收後將 LLR 乘 (1−2r)，c 可為 0。
- 每點至少 100 個 frame errors（快速篩選 50），並設 frame 上限；報 95% CI、BER、FER、undetected error、平均/99% iterations。0 error 時上限為約 3/N。
- 所有 decoder 使用同一組 noise seed（common random numbers）。建議 seed 20260101~20260110；LLR 訓練 seed 另用 19990101。
- TLC/QLC 以頁型分開報告，再報平均與最差頁。

### 8.1 B1 — BSC（hard）

p = {2,3,4,5,6,7,8,9,10,12}×1e-3，另依 waterfall 每 2.5e-4 加密。LLR=±ln((1−p)/p)。另做固定 LLR 設計點 p₀=5e-3。

容量上限 [C]：R=0.80/0.85/0.88/0.90/0.92/0.94 → p*=3.11e-2/2.15e-2/1.63e-2/1.30e-2/9.88e-3/6.98e-3。高於 p* 的點不可能可靠解碼，只供故障行為測試。

### 8.2 B2/B3 — BPSK-AWGN 與 quantised-soft DMC

y=±1+N(0,σ²)，未量化 LLR=2y/σ²。B3 的讀點為 {−d,0,+d}（3 reads）；7 reads 為 {0,±d1,±d2,±d3}。d 由 MMI 搜尋（3 reads 步長 0.01；7 reads 為粗格點，非連續最佳）。

| RBER | σ | Es/N0 dB | d（3 reads） | \|LLR\| 弱/強 | I hard / 3 / 7 / ∞ | 7 reads d1,d2,d3 |
|---:|---:|---:|---:|---:|---|---|
| 2e-3 | .3474 | 6.17 | .23 | 1.84/8.50 | .9792/.9897/.9914/.9918 | .10,.20,.40 |
| 3e-3 | .3639 | 5.77 | .24 | 1.75/8.00 | .9705/.9848/.9872/.9878 | .10,.20,.40 |
| 5e-3 | .3882 | 5.21 | .26 | 1.66/7.41 | .9546/.9754/.9789/.9799 | .10,.25,.50 |
| 7e-3 | .4070 | 4.80 | .28 | 1.63/7.06 | .9398/.9661/.9707/.9721 | .10,.25,.50 |
| 8e-3 | .4151 | 4.63 | .29 | 1.62/6.92 | .9328/.9616/.9667/.9682 | .10,.25,.50 |
| 1e-2 | .4299 | 4.32 | .30 | 1.56/6.63 | .9192/.9527/.9587/.9605 | .15,.30,.50 |
| 1.2e-2 | .4430 | 4.06 | .31 | 1.52/6.41 | .9062/.9439/.9508/.9529 | .15,.30,.60 |
| 1.5e-2 | .4608 | 3.72 | .33 | 1.49/6.16 | .8876/.9310/.9391/.9416 | .15,.35,.60 |
| 2e-2 | .4869 | 3.24 | .35 | 1.42/5.79 | .8586/.9099/.9199/.9229 | .15,.35,.60 |

可直接寫成 unit test 的 DMC（送 0；欄序 strong1, weak1, weak0, strong0；送 1 時反序）：

```
RBER 5e-3 : 5.9e-4, 4.41e-3, 2.332e-2, 9.7168e-1
RBER 1e-2 : 1.25e-3, 8.75e-3, 4.172e-2, 9.4828e-1
```

（數值已四捨五入；程式應由 σ、d 重算並正規化。）3 reads 的 RBER 上限 [C]：R=0.88/0.90/0.92 → 2.74e-2/2.24e-2/1.76e-2。

### 8.3 B4 — TLC Vth model

單位：相鄰 programmed state 間距 = 1。Gray 用 §4 的 2-3-2。

```
μ = [-0.6, 1, 2, 3, 4, 5, 6, 7];  σ_P1..P7 = σp;  σ_ER = 1.6 σp
讀壓：每個邊界取兩側錯誤和最小處（R1≈0.36–0.37，R2..R7=1.5..6.5）
```

| 平均 RBER | σp | MSB / CSB / LSB RBER | 2-bit d | 平均 I hard/3/7 |
|---:|---:|---|---:|---|
| 1e-3 | .1734 | 5.39e-4/1.48e-3/9.84e-4 | — | — |
| 3e-3 | .1983 | 1.69e-3/4.38e-3/2.92e-3 | .14 | .9708/.9850/.9872 |
| 5e-3 | .2138 | 2.90e-3/7.26e-3/4.84e-3 | .16 | .9551/.9757/.9790 |
| 8e-3 | .2314 | 4.79e-3/1.15e-2/7.68e-3 | .18 | .9335/.9622/.9671 |
| 1.2e-2 | .2503 | 7.41e-3/1.72e-2/1.14e-2 | .20 | .9072/.9449/.9515 |

7 reads 採等距 {0,±d,±2d,±3d}，d=.08/.09/.10/.11（對應 3e-3…1.2e-2）。

- **重尾版 B4t**：Student-t，ν=6，變異數正規化為 σ²（t 變量乘 √((ν−2)/ν)）；5e-3 時 σp=.1916，頁 RBER 3.28e-3/7.03e-3/4.68e-3。軟讀沿用 Gaussian table 與重訓 table 各跑一次。
- **QLC 版 B4q**：μ=[-0.6,1..15]、σ_ER=1.6σp、§4 mapping。平均 RBER 3e-3/5e-3/8e-3/1.2e-2 → σp=.2025/.2191/.2383/.2591；ν=6、5e-3 → .1999。
- **Layer 版 B4L**：每 codeword 所屬頁的目標平均 RBER 以相等機率乘 {0.5,1,2}，中心 4e-3，由 σp 反解；LLR 分別用 (a) 中心表 (b) 各層正確表。

### 8.4 B5 — Read-voltage shift / retention / LLR mismatch

**B5a retention**：以 σp=.1983（3e-3）為 fresh。state i 的 `μi ← μi − S·i/7`，`σi ← σi(1+W·i/7)`；固定 fresh 讀壓、d=.08。這個 d 刻意不是 MMI 點，若改 d=.14 須重算下表的 GMI/MI。

| S | W | 固定讀壓 RBER | 最佳讀壓 RBER | GMI stale LLR | MI 正確 LLR、固定讀壓 | MI 重校讀壓+LLR |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 3.00e-3 | 3.00e-3 | .9832 | .9832 | .9832 |
| .10 | 0 | 4.47e-3 | 3.32e-3 | .9752 | .9761 | .9815 |
| .20 | 0 | 9.12e-3 | 3.67e-3 | .9510 | .9551 | .9797 |
| .30 | 0 | 1.87e-2 | 4.05e-3 | .9044 | .9146 | .9777 |
| .10 | .05 | 5.34e-3 | 4.01e-3 | .9704 | .9715 | .9777 |
| .20 | .10 | 1.17e-2 | 5.25e-3 | .9369 | .9418 | .9710 |
| .30 | .15 | 2.35e-2 | 6.73e-3 | .8791 | .8903 | .9630 |

S=.20、W=0 時 LSB 頁 0→1 為 4.7e-3、1→0 為 1.7e-2，可當非對稱案例。Monte Carlo 頁 RBER（MSB/CSB/LSB）4.90e-3/1.17e-2/1.08e-2，與閉式解相符。S=.30 為壓力點，R=0.9 時不應期待固定讀壓可解。

**B5b 均勻 read offset**（所有 R 加 o；基準 5e-3）：o=0/±.05/±.10/±.15 → TLC 約 5.0e-3/5.9e-3/8.6e-3/1.34e-2；QLC 約 5.0e-3/5.8e-3/8.2e-3/1.26e-2。

**B5c 二元非對稱 soft DMC**（σ=.3882、d=.26，三個讀點同加 o；LLR 仍用 o=0 table，或重算 table）：

| o | RBER | 0→1 | 1→0 | MI | GMI stale |
|---:|---:|---:|---:|---:|---:|
| 0 | 5.00e-3 | 5.0e-3 | 5.0e-3 | .9754 | .9754 |
| .10 | 6.26e-3 | 1.02e-2 | 2.30e-3 | .9743 | .9695 |
| .20 | 1.03e-2 | 1.97e-2 | 1.0e-3 | .9704 | .9514 |
| .30 | 1.81e-2 | 3.57e-2 | 4.1e-4 | .9613 | .9185 |

**B5d LLR-only mismatch**（通道固定 B3 5e-3）：strong LLR × {0.5,1,2}、weak LLR × {0.5,1,2} 共 9 組；另加整體 scale {0.5,1,2}，再套用 4/5/6-bit 飽和量化。

**B5e high-confidence error**：B3 5e-3 固定總 RBER，將 P(strong error) 由 5.9e-4 改為 {1.18e-3,1.77e-3}，差額從 weak error 扣除；LLR 先不更新、再更新。

### 8.5 B6 — Stuck/bad column 與 burst

背景通道為 B1/B3 的 RBER {3e-3,5e-3}。

- **B6a stuck column**：每 codeword 隨機選 Nc={0,8,16,32,64,128} bits；讀值固定為 0 或 1（各半），soft 標為 strong。三種處理：(i) 位置未知，照常給 strong LLR；(ii) 位置已知，LLR=0；(iii) 位置已知但漏標 10%。位置分「每 frame 重抽」與「整個 run 固定」，後者檢查與 H 結構/interleaver 的互動。stuck cell 當 erasure、LLR 設 0 有文獻先例 [S][31]；Nc 數量是本文自訂。
- **B6b 連續 burst**：每 codeword 一段，長 B={16,32,64,128,256} bits，起點均勻；段內 bit-flip 機率 0.5。(i) 未知、strong LLR；(ii) 已知、LLR=0。另跑對齊/不對齊 QC-LDPC circulant 邊界，以及有/無 interleaver。
- **B6c Gilbert-Elliott**：p_G=3e-3、p_B=0.10、平均 bad 長度 64：P(B→G)=1/64=0.015625、P(G→B)=3.29e-4，bad 佔比 2.06%，平均 RBER=5.0e-3 [C]。初始 state 由 stationary distribution 抽樣，與 B1 5e-3 直接比較。

### 8.6 執行優先順序與過關檢查

| 級別 | 內容 | 目的 |
|---|---|---|
| T0 | B1 5e-3、B3 5e-3 的轉移機率與 LLR | 模擬器正確性：實測機率落在 99% CI |
| T1（每次演算法修改） | B1、B3 於 waterfall 三點；B5c o=.2；B6a Nc=32 | 快速篩選 |
| T2（正式比較） | B1–B3 全掃；B4 TLC 三頁；B5a；B6 | 排名 |
| T3（候選 2–3 個） | B4t、B4q、B4L、B5d/e，FER≤1e-7 並查 error floor | 硬體定案 |

排名建議看：FER=1e-3 與 1e-6 所需 RBER（或 MI）、最差頁、mismatch 損失、平均及 p99 iterations；不要只看單一 AWGN 曲線。

### 8.7 參考演算法（可直接實作）

```
state = rng.integers(0, L, n);  v = mu[state] + sg[state]*noise(n)
region(v, refs) = searchsorted(refs, v)
HB   = Gray[region(v, R)]            取該頁 bit
SB1  = page(region(v,R-d)) XOR page(region(v,R+d))   # 1 = weak（2-bit soft）
LLR  = table[page][HB][SB1]
```

3-bit soft 對 ±d、±2d、±3d 做同樣動作得到 4 級信心。TLC 5e-3、d=.16 的 LLR（strong0, weak0, weak1, strong1）[C]：MSB `7.86,1.69,−1.67,−8.18`；CSB `7.14,1.67,−1.67,−7.14`；LSB `7.56,1.67,−1.67,−7.56`。

模型限制：各 cell 獨立，未含 ICI、layer 內 wordline 相關性、read noise、program error、read-retry 之間的時間相關性。read disturb 與溫度只以 shift/offset 近似。

## 9. 待查與後續

1. 開通 arxiv.org、dl.acm.org、www.usenix.org、www.mdpi.com 後，優先核對 [1][4][7][12][13][26]，並取得參數表。
2. 取得目標 NAND 的 Vth/FBC sweep、Gray map、tR、soft-read command；用以替換 μ、σ、d、latency。
3. 以真實資料比較 Gaussian/t/normal-Laplace 的**尾部與 strong-error rate**，不要只比整體擬合誤差。
4. 需要 ICI 時加入相鄰 WL/BL 的 data-dependent shift；目前無可核對係數，故不編造。

## 10. 來源（均只見搜尋摘要，除非另註）

1. Luo, JSAC 2016 — https://ghose.cs.illinois.edu/papers/16jsac_mlc.pdf
2. 3D charge-trap characterization — https://dl.acm.org/doi/fullHtml/10.1145/3491230
3. Modeling of Vth in 3D NAND, DATE 2021 — https://past.date-conference.com/proceedings-archive/2021/pdf/1252.pdf （搜尋摘要未逐句標示出處，此歸屬為推定）
4. Zheng, cVAE-GAN — https://arxiv.org/pdf/2111.10039
5. Cai, survey — https://arxiv.org/pdf/1711.11427
6. Luo, dissertation — https://arxiv.org/pdf/1808.04016
7. Luo, SIGMETRICS 2018 — https://arxiv.org/pdf/1807.05140
8. HeatWatch, HPCA 2018 — https://ghose.cs.illinois.edu/papers/18hpca_heatwatch.pdf
9. Cross-temperature write/read — https://www.researchgate.net/publication/347070574
10. Cross-temperature compensation — https://ieeexplore.ieee.org/document/11373618/
11. QLC retention accelerated testing — https://ieeexplore.ieee.org/document/10824831/
12. AERO — https://arxiv.org/pdf/2404.10355
13. Park, read-retry — https://arxiv.org/pdf/2012.12178 、https://arxiv.org/pdf/2104.09611
14. Ye, near-zero retry — https://dl.acm.org/doi/10.1145/3620665.3640372
15. Adaptive read thresholds, MLC — https://www.researchgate.net/publication/266656908
16. Valid Window, DATE 2020 — https://past.date-conference.com/proceedings-archive/2020/pdf/0394.pdf （歸屬為推定）；另見 https://www.mdpi.com/2079-9292/11/10/1585
17. QLC balanced Gray patents（搜尋未逐句標示是哪一件）— https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12469561 、https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12554409
18. TLC 2-3-2 patent（歸屬為推定）— https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11817154
19. Wang, JSAC 2014 — https://arxiv.org/pdf/1309.0566
20. Wang, limited precision — https://arxiv.org/pdf/1210.0149
21. DNN-aided thresholds — https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/cmu2.12311
22. Peleato, adaptive thresholds — https://arxiv.org/pdf/2202.05661
23. Li, asymmetric errors — https://ieeexplore.ieee.org/document/8936476/
24. LaLDPC, MSST 2017 — https://msstconference.org/MSST-history/2017/Papers/LatencyAwareLDPC.pdf
25. Zhao, LDPC-in-SSD, FAST 2013 slides — https://www.usenix.org/sites/default/files/conference/protected-files/zhao_fast13_slides.pdf
26. LDPC on 3D NAND — https://dl.acm.org/doi/10.1145/3663478
27. BitFlip, MSST 2020 — https://msstconference.org/MSST-history/2020/Papers/04.BitFlip.pdf
28. SSD device-level survey — https://arxiv.org/pdf/2507.10573
29. JESD218B — https://www.jedec.org/sites/default/files/docs/JESD218B.pdf
30. Cox, FMS 2011 — https://files.futurememorystorage.com/proceedings/2011/20110810_T1B_Cox.pdf
31. Inferred erasure decoding — https://www.researchgate.net/publication/315987205
