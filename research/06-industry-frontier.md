# 06 產業現況與前沿方向：下一代 NAND-flash LDPC ECC 硬體

> 日期：2026-12-24。範圍：只做探索,不含實作。

## 0. 證據等級(請先讀)

**本次環境的網路政策擋下所有直接抓取**(arXiv、IEEE、Google Patents、FMS、vendor 官網、DOAJ 等),只有 web search 可用。因此:

- **本文沒有任何外部來源讀過全文。** 所有外部數字都來自搜尋結果的摘要或節錄,一律屬於「未驗證原文」。URL 指向應該回查的來源。
- **[C]** = 本文自己算的理論值,方法見 §1.2。
- **[M]** = 憑記憶或工程推論,沒有來源。
- **claim** = vendor 或專利自述;**sim** = 論文模擬;**impl** = 論文自述的 ASIC/FPGA 結果(可能是 synthesis 或 post-layout,未查證);**chip** = 真實 NAND 量測。
- 引用任何數字到設計文件前,應先讀原文。需要開放的主要 host:`files.futurememorystorage.com`、`old.flashmemorysummit.com`、`arxiv.org`、`patents.google.com`、`image-ppubs.uspto.gov`、`ieeexplore.ieee.org`、`dl.acm.org`。

## 1. 重點結論

1. **各方向的可得增益差一個數量級。** 以 rate 0.889 計,hard → 3-read soft 的理論極限 RBER 是 ×1.70;4KB → 16KB codeword 在 FER 1e-11 只有約 +16% [C]。所以「更便宜地拿到 soft information」比「更長的 codeword」值錢,但 soft read 要付 sensing 與 bus 時間。
2. **找不到可公平比較的 vendor RBER 數字。** Vendor 通常不同時公布 codeword、rate、read 次數、FER 目標與 channel。Vendor claim 不能當 benchmark,只能當 sanity check。
3. **業界正往 4KB 基底加 16KB 協作的架構走。** Silicon Motion 的 CoCo 是最明確的公開例子,但找不到量化 RBER 增益。
4. **PCIe Gen6 的瓶頸是第一級(hard)decoder 的 pJ/bit 與面積,不是最強 tier 的糾錯力。** 28 GB/s = 224 Gb/s,每 1 pJ/bit 就是 0.224 W [C],而整顆 controller 的公開宣稱只有約 6–9 W。
5. **512B 高 IOPS 與長 codeword 直接衝突。** 100M IOPS × 512B 若每次都解 4KB codeword,需要 410 GB/s 的解碼量 [C]。這讓 local/global 可分層解碼的碼(GC-LDPC、SC-LDPCL、CoCo 類)比單純的 16KB block code 更值得研究。
6. **公開資料中最大的空白**是在 rate 約 0.9、4–16KB、FER 1e-11 以下的公平比較。非主流碼(GLDPC、NB、SC、polar)都缺這一點。

### 1.1 Finite-length 增益上限 [C]

BSC(hard decision)normal approximation 可支援的最大 RBER:

| User data | R=0.889, FER 1e-6 | R=0.889, FER 1e-11 | 相對 4KB (1e-11) | R=0.92, FER 1e-11 | 相對 4KB |
|---|---|---|---|---|---|
| 512B | 0.82% | 0.63% | −43% | 0.35% | −50% |
| 1KB | 0.98% | 0.81% | −26% | 0.47% | −31% |
| 2KB | 1.11% | 0.97% | −12% | 0.59% | −14% |
| **4KB** | **1.20%** | **1.10%** | 0 | **0.69%** | 0 |
| 8KB | 1.28% | 1.20% | +9% | 0.77% | +12% |
| 16KB | 1.34% | 1.28% | +16% | 0.83% | +20% |
| 32KB | 1.38% | 1.34% | +21% | 0.87% | +27% |
| Shannon | 1.48% | 1.48% | – | 0.99% | – |

Soft information 的漸近極限(BI-AWGN 等效 raw BER,等距門檻最佳化):

| Reads | R=0.889 | 倍數 | R=0.92 | 倍數 |
|---|---|---|---|---|
| 1 (hard) | 1.48% | 1.00 | 0.99% | 1.00 |
| 3 | 2.51% | 1.70 | 1.76% | 1.78 |
| 5 | 2.73% | 1.85 | 1.93% | 1.95 |
| 7 | 2.81% | 1.90 | 1.99% | 2.01 |
| 無限精度 | 2.93% | 1.98 | 2.08% | 2.10 |

**推論**:3 reads 已拿到大部分 soft 增益,5–7 reads 的額外極限增益只有約 9–13%。Soft tier 的價值應以「每次額外 sensing 換到多少 RBER」評估。

交叉參考:Intel 專利(US11159175)稱同一 degree distribution 下 16KB → 32KB 在 UBER 1e-11 可能只有約 5% RBER 改善 ([source](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11159175))。與上表的 +5%(1.28→1.34)一致,但 UBER 與 FER 的定義不同。

### 1.2 方法與限制

- 最大 RBER 解自 `R = C − sqrt(V/n)·Q⁻¹(ε) + log2(n)/(2n)`,n 為總 bit 數;不扣 CRC。
- 在 ε=1e-11 時 normal approximation 不夠嚴謹,絕對值只供參考,**相對趨勢較可信**。正式採用前應以 RCU/meta-converse bound 複核。
- 實際 LDPC 離極限還有差距,且 error floor 可能吃掉長碼增益。
- 真實 NAND 是非對稱、非高斯 channel,soft 倍數會變。

## 2. 公開的 controller / NAND / IP ECC 方案

### 2.1 Vendor claims(不可當作量測)

| 廠商 / 產品 | 公開內容 | 性質 |
|---|---|---|
| Silicon Motion SM8466 (Gen6) | 4KiB LDPC + 16KiB Collaborative Codeword (CoCo):16KiB page 切成四個可獨立解的 4KiB codeword;宣稱取得 native 16K 的大部分好處,複雜度與功耗接近 4K ([Tom's Hardware](https://www.tomshardware.com/pc-components/ssds/silicon-motion-announces-new-devices-at-future-of-memory-and-storage-summit-2025-pcie-6-0-ssds-256-512-tb-drives-and-next-gen-16k-ldpc);[FMS 2024 簡報](https://files.futurememorystorage.com/proceedings/2024/20240806_SSDT-103-1_Li.pdf)) | claim;**查無增益數字** |
| Silicon Motion FMS 2017 (4K for QLC) | BCH 等效 t:hard 2K=151、4K=332;soft 2K=336、4K=730 ([slides](https://files.futurememorystorage.com/proceedings/2017/20170809_FE22_Kuo.pdf)) | claim;節錄表格錯亂,**配對未確認** |
| Phison | E26 用第 5 代 LDPC、4KB frame ([brochure](https://www.phison.com/phocadownload/Brochure/ProductBrochure_Consumer_PS5026-E26_12192022.pdf));E28 用第 8 代、4K frame ([brochure](https://www.phison.com/images/products_datasheet/ProductBrochure_Consumer_PS5028-E28.pdf));FPGA 上「no error floor to UBER 1e-17」([technology page](https://www.phison.com/en/technology)) | claim;未附 RBER、rate、錯誤事件數 |
| Marvell Bravera SC5 (Gen5) | 第 5 代 NANDEdge LDPC,支援 SLC–QLC ([press release](https://investor.marvell.com/news-events/press-releases/detail/277/marvell-introduces-bravera-ssd-controllers-to-enable-the-highest-performing-data-center-flash-storage-solutions)) | claim;無 codeword/RBER |
| Microchip Flashtec 4016/5016 | LDPC hard+soft decode,內建可程式 ML engine ([5016 sell sheet](https://ww1.microchip.com/downloads/aemDocuments/documents/DCS/ProductDocuments/Brochures/Flashtec-NVMe-5016-Sell-Sheet-00005529.pdf)) | claim;無 codeword/RBER |
| Novachips | 4KB LDPC (hard/soft),支援 1e-2 RBER ([product page](https://www.novachips.com/products/flashStorageProcessor.asp)) | claim;未說明 hard 或 soft、FER |
| Western Digital Sentinel ECC&DSP | Multi-gear LDPC decoder、ECC-driven read threshold calibration、XOR recovery、joint LDPC-XOR(stripe 32,約 3% 額外 OP)([white paper](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/collateral/white-paper/white-paper-the-application-of-ecc-dsp-to-flash-memory.pdf)) | claim;架構描述是公開資料中較完整的 |
| Mobiveil IP | 500B 到 8KB 以上 codeword、parity 至 30%、單 instance 50 MB/s–4.0 GB/s ([2015 新聞](https://design-reuse.com/news/36964/mobiveil-ldpc-flash-reliability-ip-nvm-express.html)) | claim |
| Global IP Core | 16K codeword(單位未確認)、rate 0.953 ([新聞](https://design-reuse.com/news/57233/flash-memory-ldpc-decoder-ip-core-global-ip-core.html)) | claim |
| Codelucida FAID | 2KB、rate 0.883、2-bit soft(3 reads):FER 1e-11 @ RBER 1.26e-2,未見 error floor ([FMS 2016](https://old.flashmemorysummit.com/English/Collaterals/Proceedings/2016/20160811_FE31_Planjery.pdf));4KB、rate 0.89 FPGA:350 MHz、1.23 GB/s、<7% LUT ([FMS 2018](https://files.futurememorystorage.com/proceedings/2018/20180808_CTRL-202-1_Declercq.pdf)) | vendor 自測,條件相對完整 |
| NAND 端需求 | 一份 4Tb NAND app note 要求 TLC mode 使用可修正 1e-2 RBER 或更好的 LDPC ([Frontgrade](https://www.frontgrade.com/sites/default/files/documents/app-note-nand_basics.pdf)) | 規格要求。NAND 原廠 datasheet 多不公開 [M] |

查無 codeword 或 RBER 公開資料:Marvell、Microchip、FADU、ScaleFlux、Samsung in-house、Kioxia、Micron、SK hynix 產品。**沒查到不代表沒有。**

### 2.2 對 claim 的合理性檢查 [C]

- 「4KB、1e-2 RBER」:rate 0.889、FER 1e-11 的 hard 極限約 1.10e-2。若是 hard,離極限僅約 10%,很難;若含 soft 就很普通。**沒註明 read 次數的 1e-2 沒有資訊量。**
- Silicon Motion t 值除以約 36.8k bits(假設 rate 0.89):4K hard 約 0.90%、soft 約 1.98%。4K 對 2×2K 的 hard 增益約 10%,與 §1.1 的約 13% 上限同量級。配對未確認前只能當旁證。
- Phison UBER 1e-17:若 UBER = FER / user bits,4KB 對應 FER 約 3e-13。收集 10 個錯誤事件需約 3e13 frames、1e18 bits,在 100 Gb/s 要約 4 個月。應追問觀察到幾個錯誤、測哪個 RBER 點。

### 2.3 公開的硬體實作(論文自述)

| 設計 | 數字 | 註 |
|---|---|---|
| UP-GDBF, 4KB | 19.3 Gb/s、0.120 mm²、TSMC 16nm,稱 error-floor-free ([IEEE 9902993](https://ieeexplore.ieee.org/document/9902993)) | impl;需查 rate、RBER、floor 驗到哪個 FER |
| Large-CPM (18396,16416) QC-EG-LDPC, 2KB | 38.64 Gb/s @ RBER 1.456% Bi-AWGN、2.97 mm²、28nm ([IEEE 9874844](https://ieeexplore.ieee.org/document/9874844/)) | impl;此 RBER 高於 2KB hard 極限 [C],**應是 soft input,不可與 hard 結果並列** |
| GC-like (9126,8197),NN-aided variable-weight MS | 6.56 Gb/s ([DOAJ](https://doaj.org/article/a98f71dc5c244f1b8e06b29ad6194ee7)) | impl;約 1KB |
| CC-QC-LDPC, 4KB | FPGA 1.47 Gb/s、約 1M gates ([PolyU](https://ira.lib.polyu.edu.hk/bitstream/10397/66265/1/a0721-n20_2016APCCS.pdf)) | impl |
| NB-LDPC, column-layered trellis min-max | 3.3 Gb/s/mm² ([IEEE 11251477](https://ieeexplore.ieee.org/document/11251477/)) | impl;GF 階數與碼長未確認 |
| Soft bit-flipping, 28nm FD-SOI | 0.16 pJ/info bit(最佳點)、最高 181 Gb/s;無 early termination 約 0.52 pJ/bit ([Chalmers](https://research.chalmers.se/publication/507153/file/507153_Fulltext.pdf)) | impl;**通訊用途,不是 4KB flash 碼** |
| Partial LDPC, 4KB, 65nm | 9.43–94.26 pJ/bit ([MDPI](https://www.mdpi.com/2079-9292/13/7/1392)) | impl;搜尋摘要,需查條件 |

面積效率粗比:UP-GDBF 約 161 Gb/s/mm²(16nm),large-CPM soft 約 13(28nm),NB 約 3.3 [C]。製程、碼長、RBER 都不同,**只能說明 BF 與 soft/NB 之間有數量級差距**。

### 2.4 真實 NAND 的量測證據

- 「Achieving Near-Zero Read Retry」(ASPLOS 2024)在多種真實 chip 上建模最佳 read offset 相關性,稱可達 near-zero retry ([ACM](https://dl.acm.org/doi/10.1145/3620665.3640372))。
- 「Characterizing and Optimizing LDPC Performance on 3D NAND」用多顆真實 chip 量 LDPC 解碼表現 ([ACM](https://dl.acm.org/doi/10.1145/3663478))。
- Microchip FMS 2019 稱在真實 NAND 與真實 LDPC 上量測 hard/soft 表現;soft 的 read oversampling 會傷 QoS ([slides](https://files.futurememorystorage.com/proceedings/2019/08-07-Wednesday/20190807_CTRL-202-1_Micheloni.pdf))。
- Google field study:RBER 不能預測 uncorrectable errors;20–63% 的 drive 在前四年至少遇到一次 UE ([ACM 頁](https://dl.acm.org/doi/10.5555/2930583.2930589))。**含意:平均 RBER 不是好 benchmark,要看分布尾端。** 該研究的 drive 較舊,未涵蓋今日 QLC。

## 3. 專利主題(僅供資訊;不含任何法律判斷)

以下只依搜尋節錄歸類,**沒有讀 claims,也沒查 legal status**。不能用於 freedom-to-operate。

| 主題 | 專利 | Assignee(搜尋所見) | 節錄重點 |
|---|---|---|---|
| 解碼方式選擇 | [US10409672](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10409672) / [US11256564](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11256564) | 未確認 | 預測 media quality,選 hard / retry / 2-bit / soft |
| 多層 decoder | [US12537542](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12537542) | 未確認 | Error-handling with multiple levels of decoders |
| 跨 page soft info | [US9898361](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9898361) | 未確認 | 用同 wordline 其他 page 的 hard output 算 LLR,可 global iteration |
| BF 門檻 / 能量函數 | [US10148287](https://patents.google.com/patent/US10148287)、[US10135464](https://patents.google.com/patent/US10135464) | SK hynix 系 | hard channel info、reliability-assisted BF |
| BF 門檻 | [US11387845](https://patents.google.com/patent/US11387845B2/en) | KAIST、SK hynix | flipping function 與 threshold |
| 不規則碼 BF | [US11967970](https://patents.google.com/patent/US11967970) | SK hynix 系 | BF for irregular codes |
| BF 停滯偵測 | [US12348244](https://patents.google.com/patent/US12348244) | Micron | syndrome weight 上升次數達門檻就換第二組 BF 規則 |
| BF early stop | [US12301254](https://patents.google.com/patent/US12301254) | 未確認 | 依 syndrome weight 提早停止 |
| Column-layered / VSS | [US10110249](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10110249) | SanDisk | column-layered message passing |
| VSS hard decoding | [US10122382](https://patents.google.com/patent/US10122382)、[US11206043](https://patents.google.com/patent/US11206043B2/en) | 未確認 | VSS 高吞吐 hard decoder、不規則 QC BF 架構 |
| 選擇性排程 | [US8650453](https://patents.google.com/patent/US8650453B2/en) | Link_A_Media → SK hynix | cost function 決定更新順序 |
| Layer-specific attenuation | [US8990661](https://patents.google.com/patent/US8990661) | Microsemi(原 PMC-Sierra/IDT) | layered min-sum 各層不同係數 |
| Error floor | [US9793923](https://patents.google.com/patent/US9793923B2/en) | Texas Instruments | 偵測 trapping set 後擾動或 message biasing |
| Error floor | [US9564922](https://patents.justia.com/patent/9564922) | 未確認 | 解碼中注入 noise |
| Hard decoder floor | [US10404279](https://patents.google.com/patent/US10404279B2/en) | 未確認 | Low-BER hard-decision LDPC |
| SC-LDPC | [US11159175](https://patents.google.com/patent/US11159175B2/en) | Intel | SC-LDPC 的非均勻 min-sum scaling |
| GLDPC | [US11711099](https://patents.google.com/patent/US11711099)、[US11750221](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11750221)、[US12143123](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12143123) | Samsung | 低 gate-count 編碼;Hamming-based GLDPC 的 floor 問題 |
| Joint LDPC+RAID | [US12724671](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12724671) | SanDisk | RAID parity 產生 soft bit 回饋給 LDPC |
| LDPC + XOR | [US12451904](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12451904)、[US8549382](https://patents.google.com/patent/US8549382) | 未確認 | 多 codeword 失敗時的聯合復原 |
| In-NAND LLR | [US12711059](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12711059) | 未確認 | NAND 內產生 LLR |
| DNN 讀電壓 | [US10861562](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10861562)、[US11960989](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11960989)、[US12499348](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12499348) | 未確認 | regression / DNN 預測 read threshold |
| NN 輔助 LLR | [US12184305](https://patents.google.com/patent/US12184305) | 未確認 | 由 MS hard decoder 觀測量估非對稱比例 |

**觀察**:BF 動態門檻、syndrome-based 切換與停滯處理、RAID-LDPC 聯合解碼都有近年專利。若之後走向產品,應在架構凍結前交專業人員檢索。

## 4. 各方向評分

成熟度:5=量產公開可見,3=有 ASIC/FPGA 或 chip 證據,1=概念。增益與風險為本文判斷 [M],標 [C] 者有計算支持。

| # | 方向 | 成熟度 | 潛在增益 | 硬體風險 | 便宜的確認 / 淘汰實驗 |
|---|---|---|---|---|---|
| A | 4KB BF/GDBF 第一級 decoder | 4–5 | 高(pJ/bit、mm²) | 低–中:floor、門檻調校 | 同一 4KB 碼跑 GDBF 變體對 layered MS;以 RBER@FER 1e-6 及平均 iteration 比較 |
| B | 2–3 bit soft MS / FAID | 4 | 高:3 reads 極限 ×1.7 [C] | 中:sensing 延遲 | 1/3/5/7-read 量化模擬加讀取時間模型,畫「成功時間」曲線 |
| C | 16KB 協作碼(CoCo / GC-LDPC) | 3–4 | 中:相對 4KB 上限約 +16% [C] | 中:4K 隨機讀放大、buffer | 4×4KB + global parity,**總 rate 固定**;global 後 RBER 增益 <5% 就淘汰 |
| D | Native 8–16KB block LDPC | 3 | 中:+9% / +16% 上限 [C] | 高:memory、routing、延遲 | 相同 degree distribution lift 到 4/8/16KB;看實得增益是否 >上限的一半 |
| E | SC-LDPC / SC-LDPCL | 2 | 中 | 高:window memory、termination rate loss | 16–32KB terminated,rate loss 計入後對 D;local 與 semi-global 分開報 |
| F | GLDPC | 2–3 | 中:降 floor 或加速 | 中–高:component SISO、rate | R≈0.89 找可行 base graph;無法在 0.89 贏 4KB QC-LDPC 就淘汰 |
| G | NB-LDPC | 2–3 | 低–中 | 很高:面積、GF routing | 只在 correlated MLC/QLC channel 比;增益不足 10% 就淘汰 |
| H | Joint LDPC+XOR | 3–4 | 高,但只在 failure path | 中:DRAM、讀整個 stripe | Stripe 32、多失敗情境,注入 soft XOR;看 UBER 與復原時間 |
| I | Polar | 2 | 低 | 高:長碼 latency、rate 彈性 | 4KB polar SCL-CRC 的理論與模擬各一點;預設不投入 |
| J | Staircase / GPC / half-product | 3(光通訊成熟) | 低–中:hard-only 省電 | 中:短碼 floor、rate | R=0.89 的 GPC 對 BF-LDPC 同 pJ/bit 比;輸 BF >10% 就淘汰 |
| K | OSD / GRAND 後處理 | 1–2 | 低–中:只用於 floor | 高:GE、guess 數 | 收集 floor 失敗 pattern;若殘餘 error 多為小 trapping set,只試局部小矩陣解 |
| L | Coded modulation / 跨 page joint decoding | 2–3 | 中 | 中:要讀多個 page | QLC 16-level channel 算 GMI:page-wise 對 joint |
| M | Probabilistic / endurance shaping | 2–3 | 中–高(endurance) | 中–高:DM 吞吐、rate loss | 含 rate loss 的淨 GMI;淨值 ≤0 就淘汰 |
| N | Read-voltage prediction | 4 | 高(避免 retry) | 低–中:資料與泛化 | 同模型比 table / history / 小 MLP,報 first-read success 與 P99.9 |
| O | Neural MS 權重 | 3 | 中(floor) | 低:只改權重表 | 用學到的靜態權重跑 4KB 碼;不增 RBER 或不降 floor 就淘汰 |
| P | Decoder-tier prediction | 3 | 中(latency、energy) | 低 | 用 syndrome weight 單一門檻當 baseline;ML 未贏則不採用 |
| Q | On-die retry predictor | 2–3 | 高(bus bandwidth) | 高:要 NAND 廠配合 | 用部分 syndrome 模擬預測精度與省下的傳輸 |
| R | Full on-die LDPC | 1–2 | 中 | 很高:die 面積、熱、碼鎖定 | 紙上 PPA:每 plane 頻寬 × pJ/bit 對 die 功耗 |

## 5. 替代碼與延伸:證據細節

**更長 codeword / GC-LDPC**
- (21150,19050) GC-LDPC decoder 已有 NAND 用的 IEEE 論文:三個獨立 subcode,local 先解,失敗再 global ([IEEE 8528505](https://ieeexplore.ieee.org/document/8528505/))。總長只有約 2.6 KB。
- IEICE letter 主張 2KB 碼不適合高 RBER 的未來 channel,提出 4KB GC-LDPC ([J-STAGE](https://www.jstage.jst.go.jp/article/elex/advpub/0/advpub_20.20230477/_pdf))。
- Silicon Motion 自己指出 4K host I/O 在 16K page 上會限制 16K LDPC 的效益 ([FMS 2024](https://files.futurememorystorage.com/proceedings/2024/20240806_SSDT-103-1_Li.pdf))。
- 公平比較重點:global parity 必須從同一 spare 預算扣。Local 碼 rate 變高會讓第一級變弱,直接影響平均延遲。

**SC-LDPC**
- Ram & Cassuto 的 SC-LDPCL 支援 sub-block local 解碼與 semi-global 解碼;並指出既有 protograph SC-LDPC 的 sub-block threshold 為零 ([arXiv 1910.12217](https://arxiv.org/pdf/1910.12217))。也就是一般 SC 碼不能直接拿來做隨機讀取。
- Conventional weighted BF 用在 window decoding 有明顯 error floor ([arXiv 1805.02902](https://arxiv.org/pdf/1805.02902))。這削弱「SC + 便宜 BF」組合。
- 查無公開的 flash 用 SC-LDPC ASIC。Intel 專利顯示產業曾評估。

**GLDPC**
- Samsung 專利背景:Hamming-based GLDPC 有高 rBER coverage,但受 floor 限制,只在 FER 約 1e-8 有效;NAND 通常需要約 1e-11 ([US12143123](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12143123))。這是最具體的公開警訊。
- 2026 年 SOGRAND 可作 LDPC check-node update,5G NR 模擬稱與 SPA/NMS 相當或更好 ([arXiv 2607.04045](https://arxiv.org/abs/2607.04045))。未見 flash 高 rate 長碼結果。

**NB-LDPC**
- 有「NB spatially-coupled for flash」研究,稱優於既有 NB-SC ([arXiv 1706.07531](https://arxiv.org/pdf/1706.07531)),但不是對 binary 4KB LDPC 比。
- 查無同長度、同 rate、同製程的 NB 對 binary flash 比較。面積風險見 §2.3。

**Joint LDPC + RAID**
- IEEE 論文:在 QoS 限制下,可實現的 RBER gain 為 1.3–2 倍,理論值為 3 倍;不取 RBER 好處時可換 UBER 三個數量級 ([IEEE 7069413](http://ieeexplore.ieee.org/document/7069413/))。這是所有方向中最大的可靠度槓桿之一,因為用的是**既有** parity。
- 限制:要讀完整 stripe、佔 DRAM 與 channel;不改善一般讀取;stripe 內有 die 失效時保護力下降。

**Polar / product codes**
- (8192,7168) polar 模擬贏 hard BF LDPC,用的是 MLC Gaussian 模型;另稱以自家 NAND 平台資料測得 polar 與 LDPC 相當 ([arXiv 1802.04576](https://arxiv.org/abs/1802.04576))。沒有明顯優勢,且只有 1KB。
- 專利稱 GPC 在單次 NAND read 下優於 BCH 與 LDPC,且面積功耗較低 ([US10498366](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10498366)、[US10205469](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10205469))。未獨立驗證,但值得一次紙上比較。

**OSD / GRAND**
- 查無「長、高 rate storage LDPC + OSD/GRAND 後處理」的研究。已見的 OSD 工作是短碼,例如 (128,64) ([arXiv 2404.14165](https://arxiv.org/pdf/2404.14165))。
- 對 4KB 碼做全域 Gaussian elimination 不切實際(parity 約 4k 列)[M]。唯一合理的切入點是 trapping set 周邊的**局部**小系統。

**Shaping / coded modulation**
- TLC 1x-nm 的 shaping code 稱 10 倍 endurance ([UCSD NVMW](https://cmrr-star.ucsd.edu/static/pubs/nvmw2024-paper79-final_version_your_extended_abstract.pdf));這類數字通常伴隨可觀 rate 代價或可壓縮資料假設,**必須看淨容量** [M]。
- 較保守的 endurance modulation 在 (17920,16384) LDPC 下增益僅約 1.033 倍 ([US11263079](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11263079))。兩者差距正說明條件不同就不能比。
- 加密或已壓縮資料沒有 entropy 餘裕,shaping 必須花真實 redundancy [M]。
- TLC/QLC cell-wise encoding:hard-input joint 解碼的 capacity 接近 page-wise soft-input ([MDPI](https://www.mdpi.com/2079-9292/11/10/1585))。若成立,可延後 soft read;代價是要讀完同 wordline 各 page。
- PLC:一份專利估任兩 level crossing 的 RBER 約 2e-2 ([US12106815](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12106815))。這已高於 rate 0.889 的 hard 極限 1.48e-2 [C],PLC 必須靠降 rate、soft 或 coded modulation。

**碼構造**
- MASS(ASP-DAC 2026)用 masking-aware search 建 4KiB/512B(rate 0.89)QC-LDPC,MQSim 模擬稱 decoding failure 最多降 93%,read latency 最多降 47.5% ([slides](https://www.aspdac.com/aspdac2026/archive/pdf/2E-4.pdf));議程摘要則寫 average response time 最多降 72.6% ([program](https://www.aspdac.com/aspdac2026/archive/program/program-abstract.html))。**兩處數字指標不同,需查原文。**

## 6. ML-assisted 方向

**Neural decoder**
- Boosted neural MS:把 decoder 分兩段,第二段只訓練第一段解不了的 word;稱 error-floor 起始點 FER 比 weighted MS 低兩個數量級以上,且不增硬體成本。測試碼是 WiMAX / 802.11n / 5G,最長約 1248 bits ([arXiv 2310.07194](https://arxiv.org/abs/2310.07194);[code](https://github.com/ghy1228/LDPC_Error_Floor))。
- 風險:4KB 碼的 floor 樣本極難收集;learned 權重可能過擬合特定 trapping set。**有開源碼,是低成本實驗。**

**讀電壓預測**
- 多數神經網路結果基於模擬 channel;真實 chip 證據多為非 neural 方法(見 §2.4)。
- CT-QLC(MSST 2026)是 production-ready 的 firmware table 方法,稱讀延遲最多降 65%,比 FG-QLC 最多降 49% ([paper](https://msstconference.org/2026/papers/MSST26_paper_9.pdf))。**含意:baseline 必須是好的 table 法,不是出廠 retry table。**

**Tier prediction**
- 查無以 ML 用 syndrome weight 選 decoder tier 的直接論文;最近的是 §3 的 media-quality 專利家族。
- Syndrome weight 已是強特徵,而且硬體幾乎免費。ML 要證明增量價值。另有論文用每次失敗的 LDPC syndrome 引導下一次 read voltage ([ACM 3760259](https://dl.acm.org/doi/10.1145/3760259))。
- DyLDPC 依預測 RBER 調整碼的糾錯力,稱平均 latency 降約 74%,iteration 只降約 8.1% ([ACM 3796534](https://dl.acm.org/doi/10.1145/3796534))。兩數字落差大,延遲好處可能來自少做 retry,需查。

## 7. On-die / near-memory 與系統趨勢

**On-die**
- RiF(HPCA 2024):NAND die 內用 syndrome weight 預測 page 是否不可解,預測為不可解就在 die 內換電壓重讀,避免無用傳輸 ([ResearchGate](https://www.researchgate.net/publication/379525467_RiF_Improving_Read_Performance_of_Modern_SSDs_Using_an_On-Die_Early-Retry_Engine))。Poster 圖示近似版預測精度 98.7% ([NVMW 2025](https://nvmw.ucsd.edu/nvmw2025-program/nvmw2025-final97.pdf))。頻寬增益、面積、功耗沒查到。
- 專利描述在 CbA/CMOS 控制 die 上放 LDPC decoder 或 ECC engine ([US11823766](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11823766)、[US11301321](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11301321))。查無量產 full on-die LDPC 證據。
- 判斷:**on-die predictor 比 full on-die decoder 合理**,但沒有 NAND 夥伴就只能停在模擬。Controller 端可先做同樣的 partial-syndrome 早停。

**頻寬與功耗**

| 項目 | 數字 | 來源 |
|---|---|---|
| Micron 9650 (Gen6) | 28 GB/s read、14 GB/s write ([StorageReview](https://www.storagereview.com/news/micron-9650-nvme-ssd-enters-mass-production-as-first-pcie-gen6-enterprise-ssd)) | 規格;另有單一報導稱最高 25 W |
| FADU FC6161 | controller 讀 <6 W、寫約 7 W;整碟 <28 W ([Technetbooks](https://www.technetbooks.com/2026/10/fadu-unveils-world-first-fs-ssd-and.html)) | claim |
| Phison X3 | 28 GB/s、6.8M IOPS ([Tom's Hardware](https://www.tomshardware.com/pc-components/ssds/phison-shows-pcie-6-0-x3-ssd-controller-with-28-gb-s-of-bandwidth-and-6-8-million-iops-supports-2-petabytes-per-drive-also-new-power-sipping-e37t-ssds-for-pcie-5-0-systems-consume-a-mere-4-5w)) | claim;約 7 W 由 4 GB/s/W 推得 |
| SM8466 | TSMC 4nm、16 ch、約 7M IOPS ([wccftech](https://wccftech.com/silicon-motion-first-pcie-gen6-ssd-controller-enterprise-sm8466-up-to-28-gbps-speeds-512-tb-capacities/));4800 MT/s | claim;4800 MT/s 僅見於單一搜尋摘要 |
| NAND interface | JESD230G:4.8 GT/s + SCA ([JEDEC](https://www.businesswire.com/news/home/20241118637716/en/JEDEC-Announces-Enhanced-NAND-Flash-Interface-Standard-With-Increased-Speeds-and-Efficiency)) | 標準 |
| Kioxia GP2 | >18M IOPS @512B,後續目標 100M ([Kioxia](https://americas.kioxia.com/en-us/business/news/2026/ssd-20261125-2.html)) | claim / roadmap |

**由此推得的 decoder 需求 [C]**
- Host 滿速 28 GB/s = 224 Gb/s = 每秒 6.8M 個 4KiB codeword。16 ch × 4.8 GT/s × 8 bit 的 raw 峰值 = 614 Gb/s;decoder 不必吃滿,但 GC 與 retry 會吃掉餘裕。
- 功耗:1 / 5 / 10 pJ/bit 對應 0.22 / 1.1 / 2.2 W。以約 6 W controller、decoder 佔 ≤10% 為假設 [M],**第一級目標約 ≤2.5 pJ/bit(含 memory)**。
- 以 UP-GDBF 的 19.3 Gb/s 計,約 12 個 instance、1.4 mm²(16nm)。前提是該吞吐在目標 RBER 成立,且未計 buffer 與 interconnect。
- 若 1% codeword 進 soft tier 且每次耗 20 倍能量,平均能耗增加 20%。Tier 切換機率與 tier 能耗同樣重要。
- 100M IOPS × 512B:淨資料 51 GB/s;每次解 4KiB 則為 410 GB/s(3.3 Tb/s)。改用 512B codeword 會損失約 43% 可容忍 RBER(FER 1e-11,R=0.889)。XL-FLASH 類低 RBER 媒體可能可接受,QLC 不行。

## 8. 排名後的研究問題

排序依「決策影響 × 不確定性 ÷ 實驗成本」[M]。共同指標:相同 user payload 與 parity bytes、RBER@FER 1e-6(CPU/GPU)再外推或 FPGA 驗證、平均與 P99.9 解碼時間、pJ/bit 代理值。

| 排名 | 問題 | 成功 / 淘汰條件 | Work stream |
|---|---|---|---|
| 1 | 什麼 channel、FER、讀次數定義能讓所有方案公平比較?真實 3D TLC/QLC 的 RBER 分布尾端是什麼? | 產出凍結的 benchmark v1;非此格式的數字一律不收 | WS0 |
| 2 | 4KB、R≈0.89 下,最佳 BF/GDBF 第一級距 layered MS 還差多少 RBER,可省多少能量? | 差距 ≤10–15% 且運算量省 ≥5× 則採用 | WS1 |
| 3 | 每多一次 sensing 換多少 RBER 與時間?hard retry、3-read、5-read 的最佳順序? | 產出 tier policy;3-read 若無法達到理論增益的一半則檢討 LLR | WS2 |
| 4 | 4KB local + 16KB global(含 parity 代價)實得多少?第一級是否變弱? | 淨增益 ≥8% 且 local 損失 ≤3% 則繼續;<5% 淘汰 | WS3 |
| 5 | Error floor 能否在 FER 1e-11 以下被**預測並驗證**? | Trapping-set 分析與 FPGA 結果相差 ≤1 個數量級 | WS4 |
| 6 | Syndrome weight 門檻夠不夠做 tier/retry 預測,ML 是否有增量? | ML 在 P99.9 或能量上贏 ≥10% 才保留 | WS2 |
| 7 | Joint LDPC+XOR 在 stripe 32 實際可換多少 UBER 或 parity? | 多失敗復原率明顯提升,且復原時間可接受 | WS5 |
| 8 | Learned / layer-specific 靜態權重能否降低 4KB 碼的 floor? | FER 1e-8 附近改善 ≥1 個數量級且 waterfall 不退步 | WS4 |
| 9 | QLC joint-page / shaping 的**淨** GMI 是否為正? | 扣除 rate loss 仍 ≥5% 才進模擬 | WS5 |
| 10 | GLDPC 與 SC-LDPCL 在 R≈0.89 是否真的贏同長度 QC-LDPC? | 同長同 rate 贏 ≥5% 且無 floor,否則封存 | WS3 |

**暫不投入**:full on-die LDPC、polar、NB-LDPC、全域 OSD/GRAND。各留一次紙上或單點檢查,出現反證再開。

### Work streams 與相依

| WS | 內容 | 可立即開始 | 需等待 |
|---|---|---|---|
| WS0 Benchmark & channel | BSC、BI-AWGN、非對稱 QLC channel;凍結碼與 FER 規則;補讀原文 | 全部 | – |
| WS1 第一級 decoder | BF/GDBF/FAID 對 layered MS;pJ/bit 代理 | BSC + 固定 4KB 碼 | 最終比較需 WS0 v1 |
| WS2 Soft & tier policy | 量化、LLR、讀取順序、predictor | 理論 MI、門檻法 | QLC channel (WS0);tier 失敗率 (WS1) |
| WS3 長碼與替代碼 | GC/CoCo 類、native 8–16KB、SC-LDPCL、GLDPC | 碼構造與 threshold 分析 | 比較規則 (WS0);decoder 核心 (WS1) |
| WS4 Error floor | Trapping set、importance sampling、FPGA、learned 權重 | 用現有 4KB 碼開發工具 | 候選碼 (WS1/WS3) |
| WS5 系統級 | Joint XOR、joint-page、shaping、Gen6 功耗模型 | GMI、RAID 解析模型 | Codeword failure 統計 (WS1/WS2) |

- **關鍵路徑**:WS0 → WS1 → WS4。沒有 floor 驗證,就不能宣告任何碼「最好」。
- **最早的淘汰點**:WS5 的 GMI 計算與 WS3 的 rate-loss 計算都不需要 decoder,可先砍方向。
- **FPGA 估算 [C]**:FER 1e-11 要約 10 個錯誤,需 1e12 frames;4KB、R=0.889 在 100 Gb/s 約 4.3 天。CPU 模擬達不到,需及早規劃。

## 9. 主要不確定性

1. 沒讀到任何原文(§0),表中條件可能遺漏或被摘要誤植。優先回查:UP-GDBF、FMS 2024 CoCo、WD white paper、RiF、MASS、US12143123。
2. 查無任何公開來源提供 16K 對 4K 的量化 vendor 結果。
3. 查無公開 QLC RBER 尾端分布資料集;多數 benchmark 只能先用模型。
4. 功耗預算中 decoder 的占比是假設,公開資料沒有拆分。
5. §1.1 是理論上限,不是可實現值。
