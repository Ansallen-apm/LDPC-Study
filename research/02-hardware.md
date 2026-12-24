# 02 — LDPC 解碼器硬體架構現況（NAND/SSD controller 導向）

日期：2026-12-24。目標：high-rate QC-LDPC、1–4 KB codeword、multi-GB/s、低功耗。

## 0. 先讀：證據等級

**本文沒有讀到任何一篇論文全文。** 本次環境的網路政策擋下 arxiv.org、ieeexplore.ieee.org、researchgate.net 等站，只能用 WebSearch。因此所有文獻數字都是搜尋摘要層級，依任務定義**一律視為 unverified**，用於投片或對外引用前須核對原文。

| 標記 | 意義 |
|---|---|
| **[S]** | 來自搜尋摘要（通常轉述 abstract），未讀原文，unverified |
| **[S?]** | 同上，且摘要間有衝突或歸屬不清 |
| **[D]** | 由 [S] 數字相除或換算得出 |
| **[C]** | 本文公式或小型排程模型的計算結果，是設計估算，非文獻、非合成結果 |
| **[M]** | 工程常識或記憶，未查證 |

表中空白代表查不到，不代表零或不重要。

## 1. 結論摘要

1. **建議主線：BF hard tier + row-layered MS soft tier（候選 A）。** 公開的 NAND 解碼器中，GDBF 類的面積效率遠高於 MS 類：同為 65 nm、4KB 級，TTGDBF 為 16.0 Gb/s/mm²，adaptive NMS 為 2.8 Gb/s/mm² [D]。但兩者的糾錯力、碼率與操作 RBER 不同，**這個差距不是同等糾錯能力下的比較**。
2. **High-rate layered 的瓶頸是 pipeline hazard。** 用 4KB 參考碼、每 cycle 一整層、pipeline 間距 D=4 時，未最佳化的隨機 H 每 iteration 約 63 cycles，正交分組的 H 為 28，再加 4-frame interleaving 為 16 [C]。H 矩陣必須與硬體 co-design。
3. **C2V 記憶體的大宗是 sign，不是 magnitude。** 參考碼在 4-bit message 下，min1/min2 壓縮後 196.6 kb，其中 sign 佔 147.5 kb（75%）[C]。Magnitude 由 5b 降到 3b，row-layered 總記憶體只省約 19%；若要大幅縮小，只能走 BF 或降低 column weight。
4. **Fully unrolled 不適合當 SSD 主引擎。** 588 Gb/s 的設計需 16.2 mm²（28 nm）[S]，且固定碼率與碼長。
5. **量產 controller（12/7/5 nm 級）的 LDPC 面積與功耗幾乎沒有公開數據**，因此無法用公開文獻證明某個設計是 best-in-class，只能對學術基準與自建 baseline 比較。

## 2. 比較表

規則：不同 node 的面積、功耗、能量**不可直接比較**。`Gb/s/mm²` 欄為原始值，未做 node normalisation。Throughput 的定義（info bit 或 coded bit、平均或最差 iteration、RBER 點）各篇不同，多數摘要未說明。

### 2.1 NAND 導向

| 設計 | Node | Code (N,K) / R | 演算法・架構 | Quant. | Iter. | Clock | Throughput | 面積 | Power / Energy | Gb/s/mm² [D] | 成熟度 | 來源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TTGDBF | TSMC 65 nm | 4KB | Turbo two-bit GDBF，每 VN 加 1 strength bit | 2 b/VN | | | 15.87 Gb/s | 0.992 mm² | | 16.0 | 未說明 | [S][1] |
| UP-GDBF（2022） | TSMC 16 nm | 4KB（亦評估 1KB） | Penalty-method GDBF，宣稱 error-floor free | | | | 19.3 Gb/s | 0.120 mm² | | 160.8 | 有 layout 圖；是否 post-layout 未確認 | [S][2] |
| Large-CPM 2KB（2022） | TSMC 28 nm | (18396,16416) / 0.892 | QC-EG-LDPC，大 CPM 高平行 | | | | 38.64 Gb/s @RBER 1.456%；另有 34.5 Gb/s data rate 說法 | 2.97 mm²（core，70% util.） | | 13.0 | 有實體實作；是否量測未確認 | [S][3] |
| Adaptive NMS（SiPS 2015） | TSMC 65 nm | N=36864 / 0.889 | Adaptive normalized MS，多 LUT | | 平均 iteration 減 22.5–30.3% @6.14 dB | | 14.9 Gb/s | 5.365 mm² | | 2.8 | 未說明 | [S][4] |
| GC-LDPC（TCAS-I 2019） | UMC 65 nm | (21150,19050) / 0.901 | Globally-coupled LDPC | | | | 4.32 Gb/s（max） | 3.376 mm² | | 1.3 | Post-layout | [S][5]；另一機構頁寫 432 Gb/s，研判漏小數點 |
| Energy-scalable（2016） | 65 nm | 4KB | BF 類（摘要描述為動態 threshold） | | | | 8.13 Gb/s（平均） | 1.2M eq. gates | 397–563 mW [S?] | | Prototype，形式未說明 | [S][6] |
| AVFS（28 nm） | 28 nm | | 依 FIFO 佔用調整 V/f | | | | 1.59 Gb/s @RBER ≤1e-2 | | 省 25–62% power | | 未說明 | [S][7] |
| Partial decoding（2024） | 65 nm | 4KB | 依通道狀況只用部分 H | | | | | | 最多省 93% energy（對作者選的傳統架構） | | Prototype，形式未說明 | [S][8] |
| Multi-column parallel（2018） | | (18900,17010) / 0.900 | Column-based shuffled；barrel shifter 減 32% | | 6 [S?] | | 3.49 Gb/s | 732k gates [S?] | | | ASIC implementation，層級未說明 | [S][9] |
| Array dispersion（2015/16） | UMC 90 nm | (18900,17010) / 0.900 | MS，array dispersion | | 6 | 166.6 MHz | 1.58 Gb/s | 520k gates | | | Post-layout | [S][10] |
| Byte-reconfigurable（TCAS-I 2015） | TSMC 90 nm | 最長 34560 b | Layered MS codec，sub-iteration ET | | ET 使 iteration 減 29.6% @RBER 3e-3 | 222 MHz | | 6.72 mm²（含 encoder） | | | Post-layout | [S][11] |
| LDPC-BCH 串接（2018） | | (18289,16384) | LDPC 失敗才啟動 BCH (t=14)，floor 由 1e-9 降到 1e-14 | | | | | 比單獨 LDPC 多 7% | | | 未說明 | [S][12] |
| Subcode-based（NVMW 2020，業界作者） | | 例：4×1KB subcode | Multi-gear | | | | | 宣稱省 >4X | 宣稱低於 BCH | | 作者宣稱，無絕對值 | [S][13] |
| FPGA SSD decoder（2017） | Xilinx VC709 | N=35840 / 0.94 | Semi-parallel adaptive NMS | | 平均 throughput +35% @6.08 dB | | 1.97 Gb/s | | | n/a | FPGA | [S][14] |

易混淆：**17.7 Gb/s、2.74 pJ/bit（65 nm）是 concatenated-BCH decoder，不是 LDPC** [S][15]，搜尋結果曾把它誤併到 [6]。可當「LDPC 要多省電才值得」的 BCH 對照。

### 2.2 5G / WiFi / Ethernet / 其他（只看可轉移的架構）

| 設計 | Node | Code | 演算法・架構 | Quant. | Iter. | Clock | Throughput | 面積 | Energy | Gb/s/mm² [D] | 成熟度 | 來源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Dual-mode 5G/6G（VLSI 2026） | 16 nm FinFET | 5G LDPC + SC-LDPC | 最多 10-core 平行 | | | | 118.3 Gb/s（peak） | 2.35 mm² | 5.14 pJ/b | 50.3 | 摘要未明說；VLSI Symposium 論文 | [S][16] |
| GA-MS（TCAS-I 2024） | 28 nm FD-SOI | 5G, Z≤384 | Layered GA-MS，384 NCU | (7,5,1)，LUT 4b | 4 | 895 MHz [S?] | 24.42 Gb/s（peak） | 1.823 mm² | 12.56 pJ/b [S?] | 13.4 | 未確認 | [S][17] |
| Multi-mode（2022） | | 5G，51 種 Z | Memory access scheduling，SIMD VN/CN | | | | 57.6 Gb/s | | 4.86 pJ/b | 33.68（摘要值） | 未確認 | [S][18] |
| Multi-block parallel | TSMC 28 nm | 5G | Partially parallel | | | | 13.46 Gb/s | 1.03 mm² | | 13.1 | Synthesis | [S][19] |
| Reconfigurable layered | TSMC 28 nm | 5G | 指令級重排 + 資料級重排消 stall | | **每 iteration** | | 33.2 Gb/s**/iter** | 1.97 mm² | | 不可比 | 未確認 | [S][20] |
| Finite-alphabet unrolled | 28 nm FD-SOI | 10GBASE-T 類 (2048,1723) [M] | Unrolled fully parallel，serial message transfer | Finite alphabet | | | 588 Gb/s | 16.2 mm² | 22.7 pJ/b | 36.3 | Post-layout | [S][21] |
| Soft BF（ESSCIRC 2018） | 28 nm FD-SOI | (3600,3000) / 0.833 | Adaptive degeneration soft BF | | Variable latency + ET | | 181 Gb/s @1.0 V；13.6 Gb/s @0.4 V；固定延遲 24 Gb/s @1.0 V | 1.85 mm² | 0.58；**0.16 @0.4 V**；1.9 pJ/b | 97.8 @1.0 V | **Silicon 量測** | [S][22] |
| 10GBASE-T（JSSC 2010） | 65 nm | 10GBASE-T | 兩段式解碼，floor <1e-14 | 4 b | | 700 MHz | 47.7 Gb/s（max）；6.67 Gb/s @144 mW | 5.35 mm² | 21.6 pJ/b @6.67 Gb/s [D] | 8.9 | **Silicon** | [S][23] |
| Bit-serial（CICC 2007/JSSC 2008） | 0.13 µm | (660,480) / 0.727 | Block-interlaced bit-serial MS | 4 b LLR | | | 3.3 Gb/s | 7.3 mm² | 10.4 pJ/b/iter；0.6 V 為 2.7 pJ/b/iter @648 Mb/s | 0.45 | **Silicon** | [S][24] |
| Column-layered（2010） | 0.13 µm | (4096,3584) / 0.875，(4,32)-regular | Pipelined column-layered MS | | ≤10 | | 約 4 Gb/s（info 3.928） | | | | Synthesis | [S][25] |
| Path-unrolled 802.11ad（2018） | 28 nm | 802.11ad | Frame-interleaved MS | | | 202 MHz @0.9 V | | | 1.53–4.12 pJ/b**/iter** | | 量測 | [S][26] |
| FPGA QC-LDPC | VCU118 | R=7/8 | Overlap 控制 | | | | 7.76 Gb/s（無控制 4.08） | 約 10% 資源 | | n/a | FPGA | [S][27] |
| FPGA hybrid schedule（2020） | Zynq US+ | 5G | Layered/flooding 切換，無 stall | | 10 | | 4.92 Gb/s [S?]（另有 6 Gb/s 說法） | | | n/a | FPGA | [S][28] |

`pJ/b` 與 `pJ/b/iter` 不可混比。[27] 是 overlap 處理影響接近 2 倍（7.76/4.08）的實例。

### 2.3 Normalisation（只供數量級參考）

```
A_28 = A × (28/node)²            ← 理想面積縮放
AE_28 = Throughput / A_28        ← 不縮放 clock
```

| 設計 | 原始 Gb/s/mm² | AE_28 [C] |
|---|---|---|
| TTGDBF 65 nm | 16.0 | 86 |
| UP-GDBF 16 nm | 160.8 | 53 |
| Adaptive NMS 65 nm | 2.8 | 15 |
| Large-CPM 28 nm | 13.0 | 13 |
| GC-LDPC 65 nm | 1.3 | 6.9 |

此式**不準**：SRAM 縮放比 logic 慢，「16 nm」不是實際尺寸，也忽略 clock 差異。正式比較應採 Stillmaker & Baas 的 180→7 nm 擬合式 [S][29]（有 2019 corrigendum；係數本次未取得，故未套用）。能說的只有：GDBF 類的面積效率比 MS 類高數倍，65 nm 同節點比較（16.0 對 2.8）方向相同。

## 3. 架構分類與取捨

| 架構 | 優點 | 缺點 | SSD 適用性 |
|---|---|---|---|
| Row-layered | 收斂約為 flooding 兩倍快 [M]；APP + 壓縮 C2V，結構簡單 | Hazard；high rate 的 dc 大，min-finder 與 shifter 寬 | **Soft tier 首選** |
| Column-layered / shuffled | 不需 dc 輸入的 min-finder；輸入可隨 NAND 串流到達就開始；CN 運算量宣稱最多減 90% [S][25] | Min 狀態須增量維護（sorted list 或近似），read-modify-write 也有 hazard | 有潛力，NAND 有先例 [9] |
| Fully parallel / unrolled | Throughput 極高，無 message SRAM | 面積、繞線、固定碼 | 不建議當主引擎 |
| Bit-serial | 減少繞線 | 每 iteration cycle 數乘上位元數 | 只適合局部採用（serial shifter、min 比較） |
| GDBF / soft BF | 記憶體極小，無 magnitude 訊息 | 高 RBER 糾錯力弱；iteration 變異大；error floor 需對策 | **Hard tier 首選** |

- **Error floor 與排程有關**：column-layered 的 floor 可能優於或劣於 row-layered，取決於排程；row-layered 改變層順序也會顯著改變 floor [S][30][31]。該分析針對 saturating SPA，搬到 quantized MS 前要重驗。因此**任何為了消 stall 做的層重排，都要重跑 error floor**。

## 4. 關鍵模組

**記憶體。** APP/hard-bit 以 block column 分 bank，每 bank 寬 Z×b。平行度 P（block/cycle）高時 bank 又寬又淺，SRAM 週邊面積佔比上升，此時 register file 或 latch array 可能更划算 [M]，須以目標製程 memory compiler 驗證。C2V 存 {min1, min2, idx1, signs}，為業界與論文常見格式 [S][32]。

**Shifter。** 每條 lane 需要 Z×Z cyclic shifter，約 `Z·log2(Z)·b` 個 MUX2 [M]。SSD 用固定 Z，不需 5G 的 51 種 Z，這是可省的面積。使用相對 shift（只轉前後層 shift 差）可省去反向 shifter。Z=256、b=6 時每 lane 約 12.3k MUX2，P=9 約 111k [C]。大 CPM 有嚴重繞線壅塞，[3] 靠 congestion-aware 實作達 70% utilization。

**Check-node min-finder。** dc=36 的 min1/min2/idx tree 深約 ceil(log2 36)=6 級，通常切 2–3 級 pipeline，直接計入 D。替代方案：(a) 分數層 P<dc，用累積式 min；(b) 近似 min2，須驗證 floor。

**Hazard 處理**，建議順序：
1. H 設計成正交層分組（零硬體成本，第 5.2 節）。
2. Frame interleaving（APP/C2V 乘 F，但 throughput 同步提升，latency 變長）。
3. 層／submatrix 重排，常用 GA 等離線搜尋 [S][28]。
4. Patched/delayed APP update [S][33]，會改變收斂，須重驗 floor。
5. Stall，作為最後手段。

**Early termination。** 逐層累計 syndrome，並以 CRC 確認防止 miscorrection。Sub-iteration ET 曾減 29.6% iterations [S][11]。另需**早期放棄**：依初始 syndrome weight 或 BF 進展判斷必敗並直接升級，已有專利以 syndrome weight 門檻提前結束 BF [S][34]。

**量化。** 搜尋摘要顯示的範圍：10GBASE-T 4b [23]；5G (7,5,1) [17]；3-bit FAID 對 (7807,7177) 碼，相同 throughput 只需某高效 MS decoder 52% 面積 [S][35]。建議掃描 (C2V, APP) = (3,5)、(4,6)、(5,7)。壓低 saturation level 會抬高 floor [S][31]，不能只看 waterfall。

**Multi-tier。** 典型流程為 hard read + hard decode，失敗才 soft sensing + soft decode [S][36]。BF 先行、MS 後援，以及高 throughput BF 搭配低 throughput MS 加選擇邏輯，**都有既存專利** [S][34][37]，須做 FTO。Soft 路徑的延遲常由 sensing 主導：25 nm MLC 七階 soft sensing 約 125 µs [S?][38]，而 4KB 在 4 Gb/s 解碼器約 8 µs [S][36]，所以 soft tier 可以小而慢。

## 5. 一階公式

符號：N、K、M；nb=N/Z、mb=M/Z；dv、dc；E_b=nb·dv（nonzero blocks）；P=每 cycle 處理的 block 數；f；I=平均 iterations；D=同一 column 兩次更新的最小 cycle 間距；F=interleaved frames；C_ov=load/unload/ET overhead；b_c、b_a、b_ch=C2V（含 sign）、APP、channel 位元數。

### 5.1 Throughput

```
Row-layered：   C_iter = E_b/P + S            （S = stall cycles/iter）
Row-layered，每 cycle L 層：C_iter = mb/L + S
Column-layered / GDBF，每 cycle Pc 個 block column：C_iter = nb/Pc + S
T_info  = K·f / (I·C_iter + C_ov)
T_coded = T_info·N/K                          （務必註明用哪一種）
Bit-serial：    C_iter ≈ b_c × (bit-parallel 的 C_iter)
Unrolled：      T_info = K·f / II             （II = initiation interval；iterations 換成面積）
```

忽略 S、C_ov 時的選型捷徑：

```
每 cycle 需要的 edge 數  P·Z = T_info·I·dv / (R·f)
```

R=8/9、dv=4、f=1 GHz [C]：

| T_info | I=2 | I=4 | I=8 |
|---|---|---|---|
| 128 Gb/s（16 GB/s） | 1152 | 2304 | 4608 |
| 224 Gb/s（28 GB/s） | 2016 | 4032 | 8064 |

28 GB/s 對應已公布的 PCIe 6 x4 controller 循序速度宣稱 [S][39]。

### 5.2 Hazard 模型（每 cycle 一整層）

正交分組：每 g=mb/dv 層恰好覆蓋所有 block columns 一次，組內無共用 column。

```
C_iter（每 frame）= dv · [ g + max(0, D − F)/F ] = mb + dv·max(0, D − F)/F
未最佳化且相鄰層幾乎都重疊：C_iter ≈ mb·D
```

以 cycle 級小模型驗證（N=36864，dv=4，30 iterations，隨機欄為 200 個 H 平均）[C]：

| mb / Z | D | 理想 | 正交 F=1 | 正交 F=2 | 正交 F=4 | 隨機 H F=1 |
|---|---|---|---|---|---|---|
| 16 / 256 | 4 | 16 | 28 | 20 | 16 | 63 |
| 16 / 256 | 6 | 16 | 36 | 24 | 18 | 95 |
| 8 / 512 | 4 | 8 | 20 | 12 | 8 | 31 |
| 4 / 1024 | 4 | 4 | 16 | 8 | 4 | 15 |

mb=dv=4（大 CPM）時每層覆蓋所有 column，**重排完全無法避開 hazard**，只能靠 interleaving 或 column-layered。此模型不含 bank conflict，且正交限制對最小距離與 trapping set 的影響未評估。

### 5.3 記憶體（bits/frame）

```
C2V 壓縮     = M·[2(b_c−1) + ceil(log2 dc)] + N·dv
C2V 未壓縮   = N·dv·b_c
Row-layered  = N·b_a + C2V 壓縮
Column-layered（簡化）≈ N·b_ch + N + C2V 壓縮     （若存第 3 個 min 要再加）
GDBF         = 3N + M      （channel hard bit、current bit、1b strength、syndrome）
全部 × F；ping-pong I/O buffer 另計
```

參考碼 K=32768、N=36864、M=4096、dv=4、dc=36 [C]（b_ch = b_c）：

| (b_c, b_a) | C2V 壓縮 | 未壓縮 | Row-layered 合計 | Column-layered 合計 |
|---|---|---|---|---|
| (3,5) | 188.4 kb | 442.4 kb | 372.7 kb | 335.9 kb |
| (4,6) | 196.6 kb | 589.8 kb | 417.8 kb | 380.9 kb |
| (5,7) | 204.8 kb | 737.3 kb | 462.8 kb | 426.0 kb |
| GDBF | | | **114.7 kb** | |

（1 kb = 1000 bits）4-bit 時壓縮省 67% C2V；GDBF 約為 row-layered 的 27%。

### 5.4 Multi-tier 系統

```
T_sys ≤ min( T_BF , T_MS / p )          p = 升級到 MS 的比例
E_avg = E_BF + p·E_MS                    功耗 = E_avg × T_sys
```

例：T_sys=128 Gb/s、p=5% 時 MS 只需 6.4 Gb/s 平均，但要留 burst 與 retry 餘裕。128 Gb/s 下，5 pJ/b 約 0.64 W，0.5 pJ/b 約 64 mW [C]。**p 對 RBER 極敏感，是全案最需要由模擬器給出的數字。**

## 6. 候選架構

共同基準：4KB info、R≈0.889、dv=4、Z=256、mb=16（正交 4 層一組）。Clock 1 GHz 為假設，未合成。throughput 為 T_info，overhead 取 BF 8、MS 12 cycles [C]。

### 候選 A（建議主線）：GDBF + 小型 row-layered MS

- **Hard tier**：two-bit GDBF，Pc=2–4 block columns/cycle（512–1024 VN/cycle）。平均 4 iterations：Pc=2 約 111 Gb/s，Pc=4 約 216 Gb/s。
- **Soft tier**：row-layered normalized/offset MS，P=4–9 blocks/cycle，(4,6)-bit。P=4：8 iterations 約 28 Gb/s，20 iterations 約 11 Gb/s（P=4 與 P=9 的數字未計 stall）。
- **優點**：power 最低；BF 與 MS 可共用 I/O buffer 與 syndrome logic；有 [1][2] 可對標。
- **風險**：壽命末期 p 上升使 MS 成瓶頸，throughput 斷崖；GDBF floor；專利。
- **變體**：BF 引擎複製 k 份（每 channel group 一份），對延遲與良率較友善。

### 候選 B：單一 row-layered MS，multi-gear 量化

- P=36（每 cycle 一整層），F=1、D=4、S=12：4 iterations 約 264 Gb/s，8 iterations 約 139 Gb/s，20 iterations 約 57 Gb/s。
- 低 RBER 時以 1–2 bit message 並 gate 掉其餘 bitplane，接近 hard decode 的功耗。
- **優點**：高 RBER 下 throughput 平滑下降，無 tier 切換；行為容易驗證。
- **缺點**：9216 edges/cycle 的 shifter 與 routing 面積大，利用率低時漏電；energy 下限高於 BF。
- **定位**：高 RBER（QLC 末期）最佳，也應當作必做的 baseline。

### 候選 C：Column-layered MS/FAID，輸入串流式

- 每 cycle 處理 Pc 個 block columns，資料邊到邊解，適合大 Z、小 mb、row-layered hazard 無解的碼。
- **優點**：無 dc=36 的 min tree；記憶體約少 9%（380.9 對 417.8 kb）；VN 更新路徑可與 GDBF 共用，或可與候選 A 合成統一引擎。
- **缺點**：增量 min 維護有近似誤差；公開 NAND 實作少，node 舊；floor 不確定。
- **定位**：研究線，潛在差異化來源，不宜當第一版。

| | A：BF+MS | B：單一 MS | C：Column-layered |
|---|---|---|---|
| 低 RBER 功耗 | 最佳 | 中 | 中 |
| 高 RBER throughput | 受 MS tier 限制 | 最佳 | 佳 |
| 記憶體 | MS 418 kb + BF 115 kb（可部分共用） | 418 kb×F | 381 kb×F |
| Hazard 敏感度 | 低（MS 的 P 小） | 高 | 中 |
| 公開佐證 | 強 | 強 | 弱 |
| 風險 | p 與專利 | 面積與功耗 | 演算法與 floor |

（評等為工程判斷，非量測。）

**決策規則**：先用模擬器求 p(RBER)。若目標壽命末期 `T_MS/p` 仍高於目標 throughput，選 A；否則加大 A 的 MS tier，直到其面積接近 B 時改選 B。

## 7. 給模擬器與 benchmark 的需求

1. 輸出每 codeword 的 iteration **分布**（非只平均），以及 BF 失敗率 p(RBER)。
2. Bit-accurate 支援 (3,5)、(4,6)、(5,7)，並可設 saturation、min2 近似、APP update 延遲 D。
3. 對 mb=16、8、4 的 H，分別比較正交分組與隨機分組的 waterfall 與 floor。
4. Architecture model 直接用第 5 節公式，輸出 T_info、T_coded、記憶體 bits。
5. RTL 報告統一欄位：node、synthesis/post-layout/silicon、電壓、activity 來源、RBER 點、info 或 coded throughput。

## 8. 未解與限制

- 全部文獻數字未核對原文。優先取得全文：[1][2][3][4][16][17][18][22]，重點補 clock、量化、iteration、power、throughput 定義。
- NAND 組表格中幾乎沒有可用的 pJ/bit，且沒有一筆能確認是 silicon 量測；**功耗結論最弱**。
- [1] 宣稱比 UP-GDBF 高 75.6% throughput、少 55.5% logic area，應是同製程重做的比較；與兩篇 headline 數字（15.87 對 19.3 Gb/s）的製程不同，不能直接對照。
- 平均 iteration（BF 4、MS 8）與 1 GHz 是假設。
- FPGA 開源 SSD controller 內含 LDPC 的實作，本次未找到。
- 專利只看搜尋摘要，不構成 FTO 意見。

## 9. 來源（均經搜尋摘要取得，未開啟全文）

1. TTGDBF — https://ieeexplore.ieee.org/abstract/document/11644306/
2. UP-GDBF — https://ieeexplore.ieee.org/document/9902993
3. 38.64-Gb/s Large-CPM — https://ieeexplore.ieee.org/document/9874844/ ；https://scholar.nycu.edu.tw/en/publications/a-3864-gbs-large-cpm-2-kb-ldpc-decoder-implementation-for-nand-fl/
4. SiPS 2015 multi-rate — https://ieeexplore.ieee.org/document/7345006/
5. GC-LDPC — https://ieeexplore.ieee.org/document/8528505/
6. Energy-scalable 4KB — https://globals.ieice.org/en_transactions/electronics/10.1587/transele.E99.C.293/_p ；功耗範圍出自 https://www.researchgate.net/publication/292590495_Energy-scalable_4KB_LDPC_decoding_architecture_for_NAND-flash-based_storage_systems 一帶摘要，歸屬未確認
7. AVFS — https://ieeexplore.ieee.org/document/9401163/
8. Partial decoding — https://www.mdpi.com/2079-9292/13/7/1392
9. Multi-column parallel — https://www.jstage.jst.go.jp/article/elex/15/10/15_15.20180397/_article
10. 520k array dispersion — https://ieeexplore.ieee.org/document/7208881/
11. Byte-reconfigurable codec — https://access.ee.ntu.edu.tw/files/journals/J66_2015.pdf
12. LDPC-BCH — https://www.jstage.jst.go.jp/article/elex/15/11/15_15.20180103/_article
13. Subcode-based LDPC — https://nvmw.ucsd.edu/nvmw2020-program/unzip/current3/nvmw2020-final29.pdf
14. FPGA SSD decoder — https://ieeexplore.ieee.org/document/8053152
15. Concatenated-BCH（非 LDPC）— https://www.researchgate.net/publication/260578379_A_274-pJbit_177-Gbs_Iterative_Concatenated-BCH_Decoder_in_65-nm_CMOS_for_NAND_Flash_Memory
16. 118.3 Gb/s dual-mode — https://infoscience.epfl.ch/entities/publication/a5d4085b-43b6-4935-9cf6-3ff7f7bdc734
17. GA-MS — https://arxiv.org/pdf/2310.15801
18. Multi-mode 5G — https://ieeexplore.ieee.org/abstract/document/9714891 ；數字見 https://www.researchgate.net/publication/358651590_Multi-Mode_QC-LDPC_Decoding_Architecture_With_Novel_Memory_Access_Scheduling_for_5G_New-Radio_Standard
19. Multi-block parallel 5G — https://arxiv.org/abs/2102.13228
20. 33.2 Gb/s/iter — https://ieeexplore.ieee.org/document/9401329/
21. 588 Gb/s finite-alphabet — https://arxiv.org/pdf/1703.05769
22. Soft BF 28 nm — https://research.chalmers.se/publication/507153/file/507153_Fulltext.pdf
23. 10GBASE-T — https://people.eecs.berkeley.edu/~ananth/2008+/jssc_apr10.pdf
24. Bit-serial — https://www.eecg.utoronto.ca/~tcc/cicc_darabiha07.pdf ；https://www.eecg.utoronto.ca/~tcc/darabiha_jssc08.pdf ；面積見 https://www.researchgate.net/publication/350079054_High-Speed_LDPC_Decoders_Towards_1_Tbs
25. Column-layered — https://arxiv.org/abs/1204.2577
26. Path-unrolled 28 nm — https://ieeexplore.ieee.org/document/8385174/
27. Overlapping decoder, VCU118 — https://www.mdpi.com/1424-8220/23/18/7828
28. Hybrid schedule — https://ieeexplore.ieee.org/abstract/document/9179021/ ；throughput 見 https://www.academia.edu/123251421/Flexible_High_Throughput_QC_LDPC_Decoder_With_Perfect_Pipeline_Conflicts_Resolution_and_Efficient_Hardware_Utilization
29. Stillmaker & Baas — https://vcl.ece.ucdavis.edu/pubs/2017.02.VLSIintegration.TechScale/
30. Column-layered error floor — https://arxiv.org/abs/2107.11479
31. Row-layered error floor — https://arxiv.org/pdf/2104.06867
32. 壓縮 C2V 格式（patent）— https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8291283
33. Patched message 解 conflict — https://doi.org/10.3390/photonics11050429
34. Syndrome-weight 提前結束 BF（patent）— https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12301254
35. FAID — https://ieeexplore.ieee.org/document/6572100/
36. LDPC-in-SSD（FAST'13）— https://www.usenix.org/system/files/conference/fast13/fast13-final125.pdf
37. Multi-decoder（patent）— https://patents.google.com/patent/US20120185744A1/en
38. Soft sensing latency（摘要未指明是哪一篇；可能為 [36] 或此篇）— https://asp-eurasipjournals.springeropen.com/articles/10.1186/1687-6180-2012-203
39. PCIe 6 controller 28 GB/s — https://www.tomshardware.com/pc-components/ssds/silicon-motion-demos-sm8466-pcie-6-0-ssd-controller-expected-to-ship-by-2028-controller-boasts-improved-quality-of-service-samples-imminent
