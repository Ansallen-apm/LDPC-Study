# 逐項核對表

日期：2026-12-24。對象是 `research/01–06` 中標 [S]（只看過搜尋摘要）的主張。

**閱讀程度**：全＝全文讀完；節＝取得全文，讀了相關章節、表、圖；摘＝取得全文，但只核對摘要；無＝未取得。
**判定**：✅ 確認；✏️ 需更正或補條件；❌ 原文不支持；⛔ 未取得，仍未驗證。
arXiv 連結格式為 `https://arxiv.org/abs/<編號>`；檔案取自 arXiv 官方公開資料集。

## 1. 需要改的項目（先看這裡）

| # | 報告位置 | 原主張 | 原文實際內容 | 建議改法 |
|---|---|---|---|---|
| 1 | 01 §6、04 | momentum GDBF 只測 rate 1/2 短碼 | 2204.02359 另測 **(6,32)、N=2048、R=0.84**（802.3an），BSC 上無亂數版接近 BP | 改寫；它有高碼率證據，但沒有 R≈0.9、dv=4 的證據 |
| 2 | 01 §6 | NGDBF 與 BP 差 0.5 dB 以內 | 摘要如此寫，但用 **T=300、浮點 channel 值、需 SNR 估計**。讀圖（approx，BER 1e-5）：R=0.9356 約 0.4 dB，兩個 R=1/2 碼約 0.65 與 0.9 dB | 加上條件；0.5 dB 只適合用在高碼率那個碼 |
| 3 | 01 §6 | MIM-QMS rate 0.84 與 4-bit LUT 差 <0.05 dB | 只在 2011.13147 **v1–v4** 出現；**v5（最終版）已刪除**這組結果。v5 改報 4-bit MIM-LQMS 與浮點 layered BP 差 0.3 dB 內 | 引用時註明版本，或改引 v5 |
| 4 | 03 §3 | 「TLC 研究：MSB 的 ER↔P1 約 6K 為交叉點、8K 成為主導」，出處 [5] | 是 **3D MLC**，出處是 1807.05140 p.35–36（[7]）；指 8K P/E 起主導 MSB 錯誤 | 改元件與出處 |
| 5 | 03 §3 | 21 倍 layer 差異列在一般 TLC/QLC 脈絡 | 數字正確，但元件是 **3D MLC**、10K P/E、30–40 層 | 加上 MLC |
| 6 | 05 §5.1 | (4,4) absorbing set 只在 dv=4 且 girth 6 時存在 | 1403.4405 只說在它的 dv=4 transversal-design 碼中 (4,4) 是最小的。推導：dv=4 的 elementary (4,4) 是 K4，必含 6-cycle；但 **dv=3 的 (4,4) 是單一 8-cycle，girth 8 也會有** | 改為「dv=4 時，girth 8 會排除 elementary (4,4)」 |
| 7 | 02 §3 | GA-MS clock、功耗標 [S?]，層級未確認 | 已確認：**post-layout** 28 nm FD-SOI，1.823 mm²，895 MHz，4 次固定迭代，24.42 Gb/s，13.40 Gb/s/mm²，306.8 mW，12.56 pJ/b（1.0 V）；BG1 R=8/9 | 去掉 [S?]；「384 NCU、LUT 4b」本次未逐項核對 |
| 8 | 02 §3 | 13.46 Gb/s 的 5G decoder 標為 Partially parallel | 2102.13228 Table II：**flooding**、offset MS、5 b、10 iterations、526 MHz、229 mW、17.01 pJ/b，**synthesis** | 補欄位 |
| 9 | 02 §3 | Column-layered 只有吞吐 | 1204.2577 Table II：388 MHz、**6.755 mm²**（synthesis，0.13 µm）、4 b、10 iterations；最多省 90% CN 運算 | 補面積；(4,32)、R=0.875 對本案很接近 |
| 10 | 05 §7 | Karimi–Banihashemi 可直接當高碼率 TS 消除法 | 1902.07332 最大只做到 4×16（R=0.75），該例為 **girth 6**；FER 模擬多為短碼 | 註明 R≈0.9 未被證明，需自行擴展 |
| 11 | 06 §polar | 「以自家 NAND 平台資料測得 polar 與 LDPC 相當」 | 1802.04576 使用 **4 個 Gaussian 的 MLC 模型**；相關章節未見實測平台資料 | 刪除或改引其他來源 |
| 12 | 03 §7 | 沒有取得 TLC/QLC × P/E × retention → RBER 表 | 現已有，見 `nand-reference.md`；QLC 仍薄弱 | 更新 |

## 2. Decoder

| 主張 | 論文 | 讀 | 判定與關鍵數字 |
|---|---|---|---|
| GDBF + momentum 接近 BP、floor 更好 | 2204.02359 | 全 | ✅／✏️ 見 #1。BF 300 iterations，對照 MP 50 flooding；(4,8) 到 WER 1e-7 無 floor。**沒有平均迭代數，也沒有硬體數據** |
| NGDBF | 1402.2773 | 節 | ✏️ 見 #2 |
| GDBF 原始規則 | 0711.0261 | 節 | ✅ 目標函數為 correlation＋syndrome |
| Dynamic weighted BF | 1501.02428 | 摘 | 摘要稱接近 NMS；需動態權重，硬體成本未評估 |
| （新）HARS | 2609.36727 | 節 | R=1/2、N≈1000、T=300；3 dB 時迭代比 SM-NGDBF 少 41%；FPGA 60 MHz，49.7–361.9 Mb/s。高碼率未驗證 |
| 3-bit layered RCQ 省 >10% LUT/繞線、>6% register | 2111.08920 | 節 | ✅ Table I：LUT −15.4%、register −6.7%（對 OMS(5,7)，500 MHz，10 iterations，(9472,8192)、dv=4）。FER 1e-8 時 OMS(5,7) 仍好 0.02 dB。**4-bit 版 register 反增 7.0%** |
| 需要 layer-specific table | 同上 | 節 | ✅ 所有 layer 共用一張表會使 layered FER 與迭代數變差 |
| RCQ FPGA (16384,8192) | 2104.09480 | 節 | ✅ 4-bit +0.03 dB、register −12%；3-bit −0.09 dB、LUT −15%、register −18%。R=1/2 PBRL 碼；LUT 法 BRAM +29% |
| MIM-QMS | 2011.13147 | 節 | ✏️ 見 #3 |
| SCMS 規則 | 0803.1090 | 節 | ✅ 變號即歸零；前一值為 0 時保留新值，與 01 §4 相同 |
| FAID：dv=3 的 3-bit 在 floor 優於 BP | 1207.4800 | 摘 | ✅ 限 BSC、dv=3 |
| FAID diversity | 1207.4807 | 摘 | ✅ 例子是 (155,64) 短碼，dv=3；不能直接外推到 dv=4 長碼 |
| SP-MS 加權降 floor 超過 3 個數量級 | 2206.11532 | 全 | ✅ 是 **BER**；802.3ca N=17664、R=0.826、12 iterations；只對 dv=3 節點（約 72%）加權，前 4 次權重為 1，之後 q=3 為 1.25→1.5、q=2 為 1.5→3.0；降幅來自 2-bit 與 3-bit 訊息，4-bit SP-MS 本來就近 BP |
| Boosted neural MS | 2310.07194 | 節 | ✅ WiMAX (576, R=3/4)、802.11n (648, R=5/6)、5G (552, R=1/2)；floor 起點降低 >2 個數量級；程式公開。全為短碼 |
| UP-GDBF：19.3 Gb/s、0.120 mm²、138 errors、無 floor | IEEE 9902993 | 無 | ⛔ 搜尋摘要再次出現 19.3 Gb/s、16 nm，非獨立證據 |
| TTGDBF：15.87 Gb/s、0.992 mm² | IEEE 11644306 | 無 | ⛔ |

### 確切更新規則（momentum GDBF，2204.02359）

`E_n = α·x_n·y_n + Σ c_m + ρ(l_n)`；`E_th = min E + δ`；若 `E_n ≤ E_th`，以機率 p 翻轉。翻轉時 l_n 歸 0，否則加 1，飽和於 L+1。

| 通道 | 碼 | α | δ | p | ρ |
|---|---|---:|---:|---:|---|
| BSC | (3,6) | .5 | 0 | .9 | 2,2,2,1 |
| BSC | (4,8) | 1 | 0 | .9 | 4,2,1 |
| BSC | (6,32) | 2 | 0 | .8 | 4,3,2,1 |
| AWGN | (4,8) | 1.8 | 1.1 | .9 | 2,2,2,2,2,1,1 |
| AWGN | (6,32) | 4.5 | 1.2 | .8 | 3,3,2,1 |

報告 01 試過 (2,1)、(2,2,1,1)、(4,3,2,1)，**沒有試 dv=4 的原文設定 (4,2,1)**，也沒有用 `min E + δ` 門檻時的配對參數。「momentum 無增益」應視為未定論。原文指出 L 取平均 GDBF 迴圈長度附近最佳。

SM-NGDBF 在 R=0.9356、(4,62) 碼的設定：θ=−0.7、η=0.65、λ=0.993、w=0.1875、Y_max=2.0、T=300（Fig 5）。該圖中它約等於 MS 5–10 次迭代。

## 3. 硬體

| 主張 | 論文 | 讀 | 判定 |
|---|---|---|---|
| GA-MS | 2310.15801 | 節 | ✅ 見 #7。R=8/9、最多 15 次加提早終止：平均 4.40 次時 22.20 Gb/s（Table V） |
| 5G multi-block | 2102.13228 | 節 | ✅ 見 #8 |
| 588 Gb/s、16.2 mm²、22.7 pJ/b | 1703.05769 | 節 | ✅ post-layout；(2048,1723) 確認，**5 iterations flooding**；對 min-sum 面積小 3.1 倍、能效好 2 倍。(2048,1723) 的 [M] 可移除 |
| Column-layered 約 4 Gb/s、−90% | 1204.2577 | 節 | ✅ 見 #9 |
| 為消 stall 重排 layer 會傷效能 | 2505.19027 | 節 | ✅ 直接支持：5G BG1 上只最小化 idle 的順序 **BLER 明顯變差**；兼顧效能後 idle 只略增（Table I：2/2/158/66 → 6/4/176/79） |

## 4. Error floor 與碼構造

| 主張 | 論文 | 讀 | 判定 |
|---|---|---|---|
| quasi-uniform (3+1)-bit floor 低於 8-bit uniform | 1212.6465 | 節 | ✅ 還低於浮點 MS（AWGN，Fig 4）。碼為 **(640,192)、R=0.3、dv=5**，高碼率需重驗；BSC 上 step 0.5 的版本也優於浮點 |
| Margulis floor 來自數值飽和 | 1208.1326 | 節 | ✅ 非飽和 SPA 200 iterations 到 FER 1e-8 無 floor；1e-6 的 floor 是引用他人結果 |
| (2048,1723) 由 (8,8) 主導，floor <1e-10 | 1209.0532 | 節 | ✅ 指標是 **BER**。改變 LLR clipping 可把 floor 移動多個數量級；SPA，10 iterations，importance sampling |
| Row-layered 的 floor 隨 layer 順序改變 | 2104.06867 | 節 | ✅ 最好與最壞順序之間差距顯著，flooding 居中；同順序在 min-sum 也有效。碼為 (640,192) 與 (576,432)，saturating SPA |
| Column-layered 的 floor 可能較好或較差 | 2107.11479 | 節 | ✅ 補充：C1 上 column 順序的影響 **小於一個數量級**，且主特徵值 16.95 高於所有 row 順序（≤16.125），作者預期**平均比 row-layered 差** |
| TS 消除 | 1902.07332 | 節 | ✏️ 見 #10。dv=4、4×16、girth 6：範圍 a≤8, b≤5 需 N≤60 |
| floor slope 由最小 critical number 決定 | 0810.1105 | 節 | ✅ 限 BSC、hard-decision message passing、p→0 |
| girth 8 需 Z ≥ (J−1)(L−1)+1 | 2412.02526、1709.00825 | 節 | ✅ 全連接碼。J=3 有更緊的界，約 √5·L，因此 J=4 的實際需求也會高於此式 |
| girth 6 下界為 L | 1709.00825 | 節 | ✅ |
| （新）dv=7、8 的 girth 8 代數構造 | 2601.10170 | 摘 | 任意 row weight；dv=4 不適用 |
| SC 碼好 0.3 dB 但有 floor | 1505.05405 | 節 | ✅ 為 SC code A；殘餘錯誤可由少量糾錯的外碼清除 |
| SC 的 sub-block threshold 為零 | 1910.12217 | 摘 | ✅ BEC 分析 |
| WBF window decoding 有 floor | 1805.02902 | 摘 | ✅ 該文的 reliability-based 方法可明顯改善，06 應補上 |
| SOGRAND check update | 2607.04045 | 節 | ✅ 只測 (256,128) 與 (1024,676) |

### Orthogonal／hazard-free layer 設計

- **2208.13022（節，新增，最相關）**：定義 *layer distance*：任意連續 k 個 layer 的合併 column weight ≤1，即 k 層內沒有資料相依。以改良 QC-PEG 直接構造，作者認為**距離 2 通常足夠**。目標是 5G，高碼率 dv=4 沒有示範。可直接當正交分組實驗的定義與檢查條件。
- **2505.19027**：把排程寫成 TSP；見 §3。
- **開源 [lwalkera/qcldpc](https://github.com/lwalkera/qcldpc)（GPL-3.0，已讀 README）**：16 KiB 級碼，57 layers、girth 8；用 layer 內 edge 重排把 stall 從每次迭代 15 降到 0（Nh=64），**不改 layer 順序，bit-exact 結果不變**。這避開了「重排影響 floor」的問題。作者自報：5/9/7 bits 在 RBER 0.60% 與 0.65% 各 1e6 frames 為 0 失敗、0.70% 為 1/1e6、0.75% FER 1.2e-3。未由本研究重跑。

## 5. NAND 通道

| 主張 | 論文 | 讀 | 判定 |
|---|---|---|---|
| Student-t 誤差 0.68%、快 4.41 倍；預測誤差 2.72%；NL 為 Gaussian 的 10.7 倍時間 | 1808.04016 Ch.5 | 節 | ✅ 元件為 1X-nm planar **MLC** |
| normal-Laplace 最佳、Student-t 高估 | 2111.10039 | 節 | ✅ 1X-nm planar **TLC**，4K／7K／10K P/E；Gaussian 低估尾部。Level 0 不列入 |
| P2／P3 位移：3D 往低、planar 往高 | 1807.05140 p.35–37 | 節 | ✅ 出處應為 [7]；MLC |
| 寫入後約 3 小時 retention 錯誤增一個數量級 | 1807.05140 | 節 | ✅ 3D MLC、10K P/E、室溫；約 11 天再增一個數量級 |
| Read disturb：RBER 線性上升 | 1711.11427 | 節 | ⛔ 本次在該文未找到「線性」；Vth 位移以 ER、P1 最大則確認（Table 7） |
| TLC 1-2-4 reads | 1711.11427 | 節 | ✅ LSB 為一個 ref |
| TLC 2-3-2 reads | 2104.09611 | 節 | ✅ LSB／CSB／MSB = 2／3／2 |
| 0 P/E、3 個月平均 4.5 retry steps | 2012.12178 | 摘 | ✅ |
| 72 bits/1 KiB、需求 63 bits/1 KiB | 2404.10355 | 節 | ✅ 為 ECC **假設**；160 顆 48 層 3D TLC |
| 少量額外 reads 取得大部分增益；MMI 使 FER 最小 | 1309.0566 | 摘 | ✅ 例外也確認：floor 高的碼，MMI 不是最佳 |
| 為 full-precision 設計的碼在量化通道可能較差 | 1210.0149 | 摘 | ✅ |
| 以少量 re-read 估讀壓；min BER 與 min CER 目標衝突 | 2202.05661 | 摘 | ✅ 模型是 SLC、Gaussian |
| QLC read 120–200 µs | 2507.10573 | 節 | ✅ survey，未附量測 |
| MQSim-Next 有可調 BCH+LDPC 模型 | 2511.03944 | 節 | ✅ 只以可調 BCH 失敗率與 LDPC 延遲表示，不做 bit-level |
| HeatWatch 8／11 voltage steps、溫度、QLC Ea、JEDEC、85+24(L−1) µs | [8][9][10][11][24]–[27][29][30] | 無 | ⛔ |

## 6. 仍未驗證

`02-hardware.md` 的 IEEE／ISSCC／VLSI 列（除上表外）、`05` 引用的 Berkeley／Michigan 系列、`06` 的專利與 FMS 投影片都沒有取得原文，維持 [S]。清單見 `README.md`。
