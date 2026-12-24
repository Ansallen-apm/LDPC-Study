# 05. QC-LDPC 碼建構、error floor 與評估方法

範圍：rate 約 0.88–0.94、碼長 1KB–4KB、目標 UBER ≤ 1e-15 的 NAND 用 QC-LDPC。

## 0. 先讀：證據等級

本次環境的網路政策擋掉所有論文主機（arXiv、大學網站、FMS 等），WebFetch 與 curl 都失敗，**沒有任何一篇論文讀到全文**。因此每個主張都標等級：

| 標記 | 意義 |
|---|---|
| **[S]** | 只在 WebSearch 摘錄看到，附來源 URL。**未核對原文，視為未驗證** |
| **[M]** | 來自既有知識，本次沒找到來源。未驗證 |
| **[C]** | 本次自行計算或模擬，條件寫在旁邊。只算初步結果，需由專案的正式模擬器重現 |

[C] 的程式都是拋棄式腳本，沒有放進專案。引用 [S] 數字到正式文件前，請先開放 `arxiv.org`、`people.eecs.berkeley.edu` 等主機並核對原文。

## 1. 結論

1. **主力碼用 column weight 4、近規則、Z=2^s 的 QC 碼。** hard-decision 門檻在 dv=4 與 5 幾乎相同，dv=3 與 6 較差（§4）。dv=3 在 1KB 短測中於 FER 約 1e-4 到 1e-5 出現小殘留錯誤（§6.3）。
2. **4KB、R=0.8904 可以做到 girth 8。** 找到 Z=256（16×146）與 Z=512（8×73）兩個 dv=4 實例，展開後獨立驗證為 0 個 4-cycle、0 個 6-cycle，H 滿秩（§3.4，附錄 A）[C]。
3. **girth 8 不是萬靈丹。** 在 FER 約 1e-2 的 waterfall 區，girth 8 與只含少量 6-cycle 的版本看不出差別（§6.3）[C]。它對 1e-11 floor 的好處尚未量到。
4. **Z=2^s 有一條好用的 encodability 規則**：parity 子矩陣可逆，若且唯若 base mask 在 GF(2) 可逆，與 shift 無關（§3.3）。代價是所有 column 都是偶數 weight 的碼必定 rank deficient，所以 dv=4 碼需要一個奇數 weight 的 column。
5. **目標 FER 其實是 3.3e-11，不是 1e-15**（4KB、UBER 1e-15）。以 40 Gb/s 做「零錯誤、95% 信心」的驗證約需 1 天；要量到 100 個 frame error 約需 33 天（§7.1）[C]。FPGA 驗證可行，UBER 1e-17 則必須靠 importance sampling（IS）。
6. **floor 是「碼＋decoder＋量化＋排程」的共同性質。** 只比較碼、不固定 decoder，結論無效（§5）。

## 2. 目標換算

- JEDEC 的 UBER 要求：client ≤1e-15，enterprise ≤1e-16 [S：[Seagate 白皮書](https://www.seagate.com/files/staticfiles/docs/pdf/whitepaper/tp618-ssd-tech-paper-us.pdf)、[Kingston](https://kingston.com/en/ssd/enterprise-versus-client-ssd)；二手引用，未讀 JESD218 原文]。
- UBER 定義為 data errors / bits read [S，同上搜尋]。本專案採「一個解碼失敗的 codeword 算一次 data error」，故 **UBER = FER / K_user**。若改用 residual bit error 計算，數字會大很多，報告時必須寫明定義。
- FMS 2016 廠商簡報給的要求是 FER ≤1e-11 [S：[FMS 2016](https://old.flashmemorysummit.com/English/Collaterals/Proceedings/2016/20160811_FE31_Planjery.pdf)]，與下表量級一致。

| K_user | UBER 1e-15 的 FER | UBER 1e-16 | UBER 1e-17 |
|---|---|---|---|
| 1KB (8192 b) | 8.2e-12 | 8.2e-13 | 8.2e-14 |
| 2KB (16384 b) | 1.6e-11 | 1.6e-12 | 1.6e-13 |
| 4KB (32768 b) | 3.3e-11 | 3.3e-12 | 3.3e-13 |

## 3. 碼建構

### 3.1 各方法比較

| 方法 | 對高碼率 NAND 的價值 | 風險與限制 | 建議 |
|---|---|---|---|
| **Array code**，shift = i·j mod p | 規則簡單，absorbing set 有解析結果，適合驗證工具 | p 為質數，shifter 不友善；結構性小 absorbing set 多；全連接時 rank deficient | 只當工具校準的 reference |
| **PEG / QC-PEG** | 直接最大化 local girth，任意 mask 都可用 | greedy，後段 column 易卡住 | 當初始解，再做 ruin-and-recreate |
| **ACE / EMD** | 分辨有害與無害 cycle，irregular 碼必備 | 規則碼同長度 cycle 的 ACE 都相同，無鑑別力 | irregular 與 dual-diagonal 對照組使用 |
| **Masking** | 改變 row/column weight、打斷小結構，並支援多碼率 | 會改變 rank 與 threshold，必須重算 | 採用；mask 與 shift 分兩階段設計 |
| **Finite geometry (EG/PG)** | 通常 girth ≥6 且結構良好 [M] | column weight 大或 CPM 大，routing 壅塞 | 當外部 benchmark |
| **Spatially coupled (SC)** | threshold 可接近 MAP [M]，floor 可用 partition 最佳化 | rate loss、window latency、終端處理；單一 4KB random read 不易攤提 | 第二階段研究項目 |

支撐證據：

- **ACE**：以 extrinsic message degree（EMD）衡量 cycle 的連通性，不只看長度 [S：[Tian et al. 2004](https://www.ece.iastate.edu/adityar/files/2017/03/01312521.pdf)]。對長度 2ℓ 的 cycle，ACE = Σ(dv−2)，所以規則碼恆為 ℓ(dv−2) [定義推導]。
- **Masking**：MASS（ASP-DAC 2026）針對 SSD QC-LDPC，用 masking 移除易錯子結構。它把 girth 由 6 提到 8，並以 g-cycle 數與 chord 數為目標，自稱 decoding failure rate 最多降 93% [S：[論文](https://ieeexplore.ieee.org/document/11420819/)、[投影片](https://www.aspdac.com/aspdac2026/archive/pdf/2E-4.pdf)]。93% 約是一個數量級，不是多個數量級。
- **Trapping set（TS）消除**：Karimi–Banihashemi 用分層搜尋找出並消除目標 TS；QC 結構本身就會排除某些 TS 結構 [S：[arXiv 1902.07332](https://arxiv.org/abs/1902.07332)]。
- **Finite geometry 實例**：(18396,16416) QC-EG-LDPC，TSMC 28nm，38.64 Gb/s（RBER 1.456%），2.97 mm²；RBER 1.245% 時 UBER 約 1.178e-10，未見 floor [S：[IEEE 9874844](https://ieeexplore.ieee.org/document/9874844/)]。同一來源群指出 CPM 越大，routing 壅塞越嚴重 [S：[DOAJ](https://doaj.org/article/7e21f5ab3bb444df8c815a22ef5a54a2)]。
- **SC**：某 FPGA 光通訊研究的 SC 碼在 BER 1e-12 比 block 碼好約 0.3 dB，但開始出現 floor，來自 window decoding 後的少數殘留錯誤 [S：[arXiv 1505.05405](https://arxiv.org/html/1505.05405.pdf)]。**沒找到 R≈0.9、同 latency 的 flash 比較**，這是文獻缺口。

### 3.2 Column weight 與規則性

- 隨機建構的高碼率 dv=4 規則 QC 碼，在 FPGA 模擬到 sector error rate 1e-9 未見 floor（磁記錄通道）[S：[Zhong et al. 2006](https://sites.ecse.rpi.edu/~tzhang/pub/LDPCISCAS06.pdf)]。
- SSD 的 LDPC 常用 column weight 4 或 5 [S：[ASP-DAC 2026](https://www.cse.cuhk.edu.hk/~pclee/www/pubs/aspdac26.pdf)]。
- 某業界講義認為 dv=4 在 floor、收斂速度與 gate count 間較平衡，dv=5 比 dv=4 多約 0.1 dB [S：[SSD LDPC Talk](https://www.inc.cuhk.edu.hk/wp-content/uploads/INC/default/files//seminars/slides/SSD_LDPC%20Talk.pdf)]。這與 §4、§6.3 的 4-bit 結果不完全一致，可能是通道、精度或迭代數不同。
- 廠商報告：1KB、R=0.883、dv=4，2-bit soft、RBER 1e-2 時 FER 5e-12，到 FER 1e-11 未見 floor [S：[FMS 2016](https://old.flashmemorysummit.com/English/Collaterals/Proceedings/2016/20160811_FE31_Planjery.pdf)]。屬廠商自報。

| dv | 優點 | 缺點 | 定位 |
|---|---|---|---|
| 3 | 邊數最少，soft 門檻佳 | 小 TS 多，floor 風險最高 | 搭配 FAID/post-processing 的低功耗候選；floor 工具的測試碼 |
| 4 | hard 門檻近最佳，邊數適中 | R≥0.93 時 girth 8 困難 | **主力** |
| 5 | hard 門檻與 dv=4 相當，平均迭代略少（§6.3） | 邊數 +25%，6-cycle 較多，soft 門檻較差 | 極低 floor 的備案 |
| 6 | dmin 與 TS 餘裕大 [M] | 門檻差，row weight 55–93 | 只當 floor 對照 |
| Irregular | soft waterfall 可改善 [M] | 低 weight column 主導 floor；硬體不均勻 | 對照組，weight-2 column 須做 ACE |

### 3.3 Encodability

**選項 A：dual-diagonal（802.11n/5G 風格）。** encoder 最小，但引入約 mb 個 weight-2 block column。weight-2 node 只有 2 個 check 保護，不建議當 1e-15 主力。沒找到「高碼率儲存碼中 dual-diagonal 對 floor 影響」的直接量測，屬文獻缺口。

**選項 B（建議）：一般 H 配 systematic-circulant generator。** 用 shift-register 編碼，serial 複雜度正比於 parity bit 數，高速平行版正比於碼長 [S：[Li et al.](https://ieeexplore.ieee.org/document/1577844/)]。P 是 dense circulant，儲存量約 mb·(nb−mb)·Z bits；C4 為 16×130×256 ≈ 532 kbit，C4b 為 8×65×512 ≈ 266 kbit [C]。也可用 H_p^{-1} 兩段式：先稀疏乘得 s = H_i·u，再乘 dense 的 H_p^{-1}，後者只需 mb²·Z bits，兩個碼都是 65 kbit 或以下 [C]。

**Z=2^s 的可逆性規則（推導＋[C] 驗證）：**

- 在 GF(2) 上 x^(2^s) − 1 = (x+1)^(2^s)，circulant ring 是 local ring。
- 所以 circulant 方陣 H_p 可逆 ⇔ 令 x=1 後的 mb×mb 矩陣在 GF(2) 可逆。單一 circulant 的情況下，這個矩陣就是 mask。
- 推論一：shift 可以自由最佳化，不影響可編碼性。
- 推論二：若每個 column weight 都是偶數，所有 row 相加為 0，H 必定 rank deficient。解法是讓 parity 區一個 block column 用 weight 5。
- 驗證：13 個展開碼中，mask 滿秩的 12 個 rank(H_p)=M；全連接 4×37、Z=1024 的 mask rank 為 1，實測 rank(H)=4093（少 3）、rank(H_p)=4089。

### 3.4 Z 的選擇與 girth

**Cycle 條件**（Fossorier 類條件）：長度 2ℓ 的 block cycle 若交錯 shift 和 ≡ 0 (mod Z)，就會展開成 2ℓ-cycle。

- 4-cycle：row a,b 與 column i≠j 滿足 (s_ai − s_bi) ≡ (s_aj − s_bj)。
- 6-cycle：三個相異 row a,b,c 與三個相異 column i,j,k 滿足 (s_ai − s_bi) + (s_bj − s_cj) + (s_ck − s_ak) ≡ 0。

**下界**：全連接 (J,L) 碼 girth 8 需要 Z ≥ (J−1)(L−1)+1 [S：[arXiv 2412.02526](https://arxiv.org/html/2412.02526v1)]；girth 6 下界為 L [S：[arXiv 1709.00825](https://arxiv.org/pdf/1709.00825)]。例如 (4,37) 的 girth 8 下界是 109，實務所需通常遠大於下界。

**最小距離警告**：0/1 base matrix 的 QC 碼，dmin 有 (J+1)! 形式的上界 [S：[Butler–Siegel](https://cmrr-star.ucsd.edu/static/pubs/bound_dmin_qc_ldpc.pdf)、[Smarandache–Vontobel](https://math.nd.edu/assets/210012/06145509.pdf)；摘錄只看到「(nc+1)!」]。J=4 時上限為 120，**再加大 Z 也沒用**。所以主力碼用 mb ≥8 加 masking，不用 4×L 全連接。

**硬體取捨：**

| Z | 4KB、R=0.89 的 base | 影響 |
|---|---|---|
| 128 | 32×292 | shifter 最小、layer 最多；不分段時迭代延遲最長 |
| 256 | 16×146 | 折衷，建議主力 |
| 512 | 8×73 | 平行度高、layer 少；shifter 與 routing 重 |
| 1024 | 4×37 | dmin 上界低且 rank deficient，不建議 |

Z=2^s 的 barrel shifter 恰好 s 級，沒有非二次方模數修正。若資料路徑寬度 P<Z，可讓 P | Z 並分時處理。

**本次建構結果 [C]**（皆為 0 個 4-cycle；展開後以獨立程式核對，6-cycle 數與建構器完全一致）：

| mb×nb | Z | dv | R | 6-cycles / Z | rank(H) |
|---|---|---|---|---|---|
| 16×146 | 64 | 3 | 0.8904 | 13 | 滿秩 |
| 16×146 | 64 | 4 | 0.8904 | 1602 | 滿秩 |
| 16×146 | 128 | 4 | 0.8904 | 333 | 滿秩 |
| 16×146 | 256 | 3 | 0.8904 | 0 | 滿秩 |
| 16×146 | 256 | 4 | 0.8904 | 12（greedy）；**0**（ruin-and-recreate） | 滿秩 |
| 8×73 | 512 | 4 | 0.8904 | 2（greedy）；**0**（ruin-and-recreate） | 滿秩 |
| 32×292 | 128 | 4 | 0.8904 | 50 | 滿秩 |
| 16×146 | 256 | 5 | 0.8904 | 1174 | 滿秩 |
| 16×146 | 256 | 6 | 0.8904 | 7331 | 滿秩 |
| 12×142 | 256 | 4 | 0.9155 | 351 | 滿秩 |
| 9×139 | 256 | 4 | 0.9353 | 1731 | 滿秩 |
| 18×278 | 128 | 4 | 0.9353 | 3731 | 滿秩 |

- 純 greedy＋random restart（40 個 seed）找不到 4KB dv=4 的 girth 8；ruin-and-recreate 在 200 秒上限內 4 次全成功。
- 除標明者外，表中 6-cycle 數是 greedy 單一 seed，**不是最佳值**。
- R=0.9155 與 0.9353 沒試 ruin-and-recreate，不能說 girth 8 不可能。

## 4. Density evolution（quantised min-sum）

**方法 [C]**：all-zero codeword、flooding、整數訊息、規則 (dv,dc)、check-node 縮放 LUT（offset 0/1/2、×0.75、×0.5）與通道 LLR 幅度都做小格點搜尋，400 次迭代內錯誤率 <1e-9 視為收斂。表中是**兩輪格點中較佳者**，為該 decoder 類別門檻的下估值。soft 欄以 BI-AWGN 的 raw BER 表示，**不是真實 NAND 分布**。

| R（dv,dc） | BSC Shannon p | BSC，4-bit msg | BSC，5-bit msg | 3-read (2b)，4-bit msg | 5-bit channel LLR，4-bit msg |
|---|---|---|---|---|---|
| 0.889 (3,27) | 0.01479 | 0.00808 | 0.00829 | 0.0177 | 0.0204 |
| 0.889 (4,36) | 0.01479 | **0.00919** | 0.00937 | **0.0186** | **0.0213** |
| 0.891 (5,46) | 0.01440 | 0.00888 | 0.00893 | 0.0167 | 0.0195 |
| 0.891 (6,55) | 0.01446 | 0.00848 | 0.00861 | 0.0153 | 0.0178 |
| 0.917 (3,36) | 0.01038 | 0.00531 | 0.00547 | 0.0127 | 0.0146 |
| 0.915 (4,47) | 0.01066 | 0.00646 | **0.00660** | **0.0138** | **0.0159** |
| 0.915 (5,59) | 0.01060 | **0.00649** | 0.00653 | 0.0129 | 0.0151 |
| 0.916 (6,71) | 0.01056 | 0.00620 | 0.00631 | 0.0118 | 0.0136 |
| 0.935 (3,46) | 0.00771 | 0.00365 | 0.00385 | 0.0097 | 0.0119 |
| 0.936 (4,62) | 0.00761 | 0.00449 | 0.00460 | **0.0102** | **0.0122** |
| 0.935 (5,77) | 0.00767 | **0.00465** | **0.00469** | 0.0097 | 0.0115 |
| 0.936 (6,93) | 0.00761 | 0.00446 | 0.00450 | 0.0089 | 0.0104 |

讀法：

- 各 dv 的實際 rate 略有不同，2% 以內的差距不宜解讀。
- BSC 上 dv=4 與 5 相當；碼率越高，dv=5 越有利。soft 上 dv=4 穩定最好。
- 4-bit 到 5-bit 訊息只多約 1–5%。**精度的主要理由是 floor，不是 threshold。**
- 1-bit 到 3-read 的 RBER 容忍度約加倍（dv=4、R=0.889：0.0092 → 0.0186），遠大於任何碼設計差異。
- 最佳通道幅度多次落在格點上緣（4-bit 時 C=7），更細搜尋可能略高。
- DE 假設無 cycle、碼長無限，**不能預測 floor**。它只用來淘汰 dv 與量化組合。
- EXIT 對 min-sum 與粗量化需近似成 Gaussian，已有 discrete DE 時沒有必要；只在 irregular degree 或 SC 搜尋時當快速 surrogate。

## 5. Trapping set 與 absorbing set

### 5.1 定義

- **(a,b) trapping set**：a 個 variable node 的集合，induced subgraph 有 b 個 odd-degree check。
- **absorbing set**：集合內每個 variable node 連到的 even-degree check 嚴格多於 odd-degree check。**fully absorbing** 則要求圖上所有 variable node 都滿足，因此在 bit-flipping 下穩定 [S：[MIT DSpace](https://dspace.mit.edu/entities/publication/b831a19f-f5cb-48b7-837b-93ce053453a5)]。
- Array code 最小結構：γ=3 的 minimal absorbing set 為 (3,3)，minimal fully absorbing 為 (4,2)；γ=4 為 (6,4)，條件 p>19 [S：[Dolecek et al.](https://people.eecs.berkeley.edu/~ananth/2008+/arrayITsub.pdf)、[ICC07](https://people.eecs.berkeley.edu/~bora/publications/ICC07b.pdf)]。
- (4,4) absorbing set 只在 dv=4 且 girth 6 時存在 [S：[arXiv 1403.4405](https://arxiv.org/html/1403.4405.pdf)]。這是 dv=4 追求 girth 8 的具體理由。

### 5.2 與 decoder、量化的關係

| 觀察 | 來源 |
|---|---|
| (2209,1978) array code 用傳統量化時，低 weight 的 weak absorbing set 會抬高 floor；6.0 uniform 比 4.2 好 | [S：[ICC07a](https://people.eecs.berkeley.edu/~bora/publications/ICC07a.pdf)] |
| uniform quantization 本身是 floor 的重要成因；(q+1)-bit quasi-uniform 擴大動態範圍，不改更新規則就明顯降低 floor | [S：[arXiv 1212.6465](https://arxiv.org/abs/1212.6465)] |
| variable-regular 碼（如 Margulis）的 floor 主要來自高信心訊息的數值飽和，修正後降低多個數量級 | [S：[arXiv 1208.1326](https://arxiv.org/pdf/1208.1326)] |
| (2048,1723) RS-LDPC 的 floor 由 (8,8) absorbing set 主導；另一摘錄稱換成 min-sum 類 decoder 後，主導集合變成 (8,6)、(9,5) | [S：[Zhang et al.](https://web.eecs.umich.edu/~zhengya/papers/zhang_asilomar09.pdf)、[TCOM09](https://people.eecs.berkeley.edu/~bora/Journals/2009/TCOM09.pdf)；摘錄間不完全一致] |
| 上述碼的 floor 出現位置，不同摘錄分別寫 1e-10 與「FER 約 1e-8」 | [S：同上與 [arXiv 1209.0532](https://arxiv.org/pdf/1209.0532)]，指標與 decoder 不同，**不可直接引用** |

實務含義：

1. TS 清單必須針對**最終 bit-true decoder** 重新產生，不能沿用 floating-point 的清單。
2. 真正的危險度是 critical number：導致該 TS 失敗的最少初始錯誤數。
3. message、APP、channel 三種位寬要分開掃描。APP 飽和值太低時，外部訊息無法翻轉 TS 內的錯誤。

### 5.3 緩解手段

| 層級 | 手段 | 代價 | 證據 |
|---|---|---|---|
| 碼 | girth 8、減少 6/8-cycle 與 chord | 搜尋時間 | §3.4 |
| 碼 | 枚舉並排除 critical number 最小的 TS | 搜尋時間 | arXiv 1902.07332 [S] |
| 碼 | dv 3→4→5 | 邊數、功耗 | §6.3 [C]、Zhong [S] |
| Decoder | quasi-uniform 或加寬 APP | 數個 bit 記憶體 | arXiv 1212.6465 [S] |
| Decoder | post-processing：對連到 unsatisfied check 的訊息降權後再迭代 | 少量控制邏輯 | emulation 顯示低 BER 改善 >2 個數量級，1e-12 以下無 floor [S：[Globecom08](https://web.eecs.umich.edu/~zhengya/papers/zhang_globecom08.pdf)] |
| Decoder | FAID／decoder diversity：同一碼用多個 decoder 輪流試 | LUT 與重試延遲 | dv=3 的 3-bit FAID 在 floor 區優於 BP [S：[arXiv 1207.4800](https://arxiv.org/pdf/1207.4800)、[1207.4807](https://arxiv.org/pdf/1207.4807)] |
| Decoder | 重試時改變 layer 順序或 scaling | 只增加失敗時延遲 | [M]，建議實測 |
| 系統 | soft re-read、RAID、薄 outer BCH | 延遲或 rate | [M] |

另外必須量測 **undetected error**：syndrome 為 0 但 codeword 錯誤。CRC 要納入 payload，C1 的 128 bits 與 C4 的 512 bits 餘裕即為此保留。

## 6. 有限碼長 benchmark

### 6.1 公式

Normal approximation（NA）：log2 M*(n,ε) ≈ nC − √(nV)·Q⁻¹(ε) + ½·log2 n

- BSC：C = 1 − h(p)，V = p(1−p)·log2²((1−p)/p)。log n 項對 BSC 為 ½ log n + O(1) [S：[Polyanskiy](https://people.lids.mit.edu/yp/homepage/data/gec_isit.pdf)、[PPV 2010](https://www.math.chalmers.se/~hegarty/finite_block.pdf)]。
- BI-AWGN：C 與 V 是 information density 的 mean 與 variance，數值積分即可。
- 反解：FER ≈ Q((nC − k + ½ log2 n)/√(nV))。

### 6.2 各碼的極限 [C]

BSC 另外算 sphere-packing 下界（converse）與 RCU 上界（achievability）。兩者反解的 p* 相差 ≤0.00002，**比 NA 可靠**。

| 碼 | Shannon p | FER 1e-3 | FER 1e-6 | FER 3.3e-12 (SP) | 同 FER 的 NA |
|---|---|---|---|---|---|
| 1KB (9344,8320) | 0.01454 | 0.01113 | 0.00950 | 0.00767 | 0.00789 |
| 2KB (18688,16640) | 0.01454 | 0.01205 | 0.01081 | 0.00937 | 0.00948 |
| 4KB (37376,33280) | 0.01454 | 0.01274 | 0.01182 | 0.01072 | 0.01077 |
| 4KB (36352,33280) | 0.01056 | 0.00902 | 0.00824 | 0.00732 | 0.00739 |
| 4KB (35584,33280) | 0.00765 | 0.00633 | 0.00568 | 0.00492 | 0.00499 |

（各欄為可容忍的最大 BSC p。FER 3.2e-11 時 4KB 三碼的 SP 值為 0.01089、0.00746、0.00503。）

- **NA 在極低 FER 偏樂觀**：1KB 於 FER 3.3e-12 高估約 3%，4KB 約 0.5%。FER <1e-6 時 BSC 一律用 SP/RCU。
- BI-AWGN 的 NA：4KB、R=0.8904、FER 3.2e-11 需 Eb/N0 3.381 dB，Shannon 為 3.055 dB。低 FER 的誤差未另行核對。
- 從 1KB 到 4KB，FER 3.3e-12 的 BSC 極限由 0.00767 升到 0.01072（+40%）。**加長碼的收益大於多數演算法改良**，代價是 buffer 與 random-read 粒度。

### 6.3 初步模擬 [C]

條件：BSC、layered normalized min-sum、4-bit message（±7）、6-bit APP（±31）、最多 20 次迭代、all-zero codeword，tie 取 received bit。dv=3/4 縮放約 0.75，dv=5/6 約 0.5。錯誤數如表，**少於 30 個錯誤的點只供參考**。

4KB、R=0.8904，FER（frame errors / frames）。例外：Z1024 全連接碼為 4×37、n=37888、實際 R≈0.892，比較時略吃虧。失敗以「與傳送 codeword 不同」判定，未分開統計 undetected error。

| 碼 | p=0.0070 | p=0.0075 | p=0.0080 |
|---|---|---|---|
| dv3，Z256 | 1.2e-1 (100/812) | 3.6e-1 (100/278) | 6.1e-1 (100/163) |
| dv4，Z256，girth 8 | 7.8e-4 (3/3833) | 1.1e-2 (28/2613) | 7.9e-2 (100/1264) |
| dv4，Z512，girth 8 | 4.3e-4 (2/4656) | 1.1e-2 (29/2678) | 7.6e-2 (100/1318) |
| dv4，Z256，girth 6 | 6.7e-4 (3/4460) | 8.6e-3 (26/3008) | 7.9e-2 (100/1268) |
| dv4，Z1024 全連接 | 7.9e-4 (3/3821) | 1.7e-2 (64/3707) | 1.2e-1 (100/829) |
| dv5，Z256 | 5.9e-4 (2/3382) | 9.4e-3 (26/2758) | 7.9e-2 (100/1263) |
| dv6，Z256 | 5.2e-3 (21/4065) | 7.1e-2 (100/1401) | 3.1e-1 (100/324) |

1KB、R=0.8904、Z=64：

| 碼 | p=0.003 | p=0.004 | p=0.005 | p=0.006 |
|---|---|---|---|---|
| dv3 | 2.2e-5 (1/44751) | 1.1e-4 (4/37119) | 3.9e-3 (100/25661) | 4.1e-2 (100/2461) |
| dv4 | 0/41010 | 0/44387 | 7.5e-5 (4/53404) | 2.2e-3 (63/28608) |

其他：2KB dv4 p=0.0065 為 5.1e-4 (9/17553)；R=0.9155 p=0.0052 為 1.2e-2 (80/6559)；R=0.9353 p=0.0034 為 4.3e-3 (38/8829)。

解讀：

- dv=4 與 5 的 waterfall 在統計誤差內相同，與 DE 一致；dv=3 與 6 明顯較差。
- girth 6 與 girth 8、Z=256 與 512，在 FER 約 1e-2 沒有可見差別。
- p=0.0075 時 dv=5 平均 6.12 次迭代，dv=4 為 6.78 次；但 dv=5 邊數多 25%，總 edge update 仍較多。
- 1KB dv3 的殘留錯誤只有 5–13 bits，符合 TS 型 floor 的徵兆；**錯誤數只有 1 與 4 個，不能當作定量 floor**。
- 與極限的差距：4KB dv4 於 FER 約 1e-2 的 p≈0.0075，NA 極限為 0.0132，即約達極限的 57%。4-bit hard-decision MS 的主要損失在 decoder 類別（DE 門檻 0.0092 對 Shannon 0.0148），不在碼長。

## 7. 如何評估極低 FER

### 7.1 直接量測的成本 [C]

以 coded throughput 40 Gb/s 估算，三種碼長的時間相同（因為 FER 目標隨 K 成比例）：

| 目標 UBER | 4KB 零錯誤 95% 所需 frames | 零錯誤時間 | 100 個錯誤的時間 |
|---|---|---|---|
| 1e-15 | 9.2e10 | 1.0 天 | 33 天 |
| 1e-16 | 9.2e11 | 9.9 天 | 330 天 |
| 1e-17 | 9.2e12 | 99 天 | 9 年 |

FPGA 先例：47.7 Gb/s decoder 量到 BER 1e-14 無 floor [S：[EECS-2009-99](https://www2.eecs.berkeley.edu/Pubs/TechRpts/2009/EECS-2009-99.pdf)]；3600-bit 原型碼的 FPGA emulator 稱 BER 1e-15 以上無 floor [S：[Chalmers](https://publications.lib.chalmers.se/records/fulltext/241825/local_241825.pdf)]。注意 BER 1e-15 與 FER 1e-15 不同。

### 7.2 方法比較

| 方法 | 可達範圍 | 主要失效模式 |
|---|---|---|
| CPU/GPU Monte Carlo | FER 約 1e-7 至 1e-9 | 成本 |
| FPGA emulation | FER 約 1e-11 至 1e-13 | RNG 週期與尾部品質；RTL 與 model 不一致 |
| **BSC 固定錯誤重量抽樣** | 視 floor 結構 | 低 w 仍是稀有事件，需與 TS-IS 合併 |
| **TS 枚舉＋IS（Cole 類）** | 1e-15 以下 | **漏掉的 TS 使結果偏低** |
| 線性 state-space 模型 | 解析估計 | elementary TS 假設、飽和、layered 排程 |
| 曲線外插 | 不應作為驗收 | 看不到尚未出現的 floor |

**Cole 三步驟**：(1) decoder search 找主導錯誤事件；(2) 對每個 TS 局部搜尋 error boundary；(3) IS 估總錯誤率 [S：[arXiv cs/0605051](https://ar5iv.labs.arxiv.org/html/cs/0605051)]。開源起點：[Lcrypto/trapping-sets-enumeration](https://github.com/Lcrypto/trapping-sets-enumeration)（含 Cole 的 MATLAB 程式）、[EMD-Spectrum-LDPC](https://github.com/Lcrypto/EMD-Spectrum-LDPC)、[Simulated-annealing-lifting](https://github.com/Lcrypto/Simulated-annealing-lifting-QC-LDPC) [S]；授權與正確性未查。

**IS 公式（標準推導）**

- 估計量：P̂ = (1/N) Σ 1{fail(y_i)}·w(y_i)，w = f(y)/f*(y)。
- AWGN 對 TS T 的 mean shift μ：f* 把 T 內 a 個 bit 的 mean 由 1 移到 1−μ。令 T 上雜訊 n_j = y_j − 1，則 w = exp( Σ_{j∈T} (2μ·n_j + μ²) / (2σ²) )。在 f* 下 n_j ~ N(−μ, σ²)，所以 E*[w]=1，可當程式自檢。
- 多個 TS：用 mixture f* = Σ α_t f*_t，權重分母用整個 mixture，避免重疊事件重複計算。QC 對稱性讓每個 TS orbit（≤Z 個）只需模擬一個代表。若 layer 內的處理對 circulant 平移不完全等價，不可直接乘 Z。
- BSC：T 內翻轉機率改為 q，w = Π_{j∈T} (p/q)^{e_j}·((1−p)/(1−q))^{1−e_j}。
- 診斷：報告 effective sample size ESS = (Σw)²/Σw²（只對 failure 樣本）與最大權重占比。最大單一權重 >10% 的估計不採信。

**BSC 固定重量法**

FER(p) = Σ_w C(n,w) p^w (1−p)^(n−w) · F(w)，F(w) 是恰有 w 個錯誤時的 FER。

- F(w) 與 p 無關，一次模擬得到整條曲線，也能組合真實 RBER 分布。
- 若 critical number 為 i 的 TS 主導，p→0 時 FER ∝ p^i。文獻稱 floor 的 slope 由最小 critical number 決定 [S：[arXiv 0810.1105](https://arxiv.org/html/0810.1105v1)]。
- 注意：這是漸近行為。碼長 37376、p=0.005 時平均有 187 個錯誤，TS 外的錯誤也影響收斂，因此仍需模擬背景雜訊。
- 本次 1KB dv3 試跑：w=12/16/20 各約 9–12 萬 frames 皆為 0 錯誤；w=25、30、35 各只有 1 個錯誤（約 6–7 萬 frames，殘留都是 7 bits）；w=40 為 3/60247；w=50 為 34/41915 [C]。均勻抽樣在低 w 效率太低，必須偏向 TS。

### 7.3 外插的陷阱

1. **log-FER 對 p 的線性外插會漏掉 floor。** floor 可能在最後一個量測點下方一個數量級才出現。
2. 停在固定錯誤數會有小幅偏差，錯誤數很少時尤其明顯。
3. 固定 all-zero codeword 時，tie 若一律判為 0 會**系統性低估 FER**。需用 random codeword，或把 tie 定為 received bit。
4. RBER 是平均值。真實 NAND 的 page 間差異會讓 E[FER(p)] 由高 RBER 尾部主導，不等於 FER(E[p])。
5. 選碼時若從很多候選中挑最好者，同一批資料會有 selection bias；最終驗證要換新 seed。

### 7.4 統計規則 [C]

令 E 為 frame error 數，Poisson 精確區間：

| E | 95% 雙邊 CI（相對於估計值） | 用途 |
|---|---|---|
| 0 | 上界 3.00/N（單邊 95%）、4.61/N（99%） | 只能宣稱「低於」 |
| 3 | 0.21–2.92 倍 | 不畫線，只標點 |
| 10 | 0.48–1.84 倍 | 探索 |
| 30 | 0.67–1.43 倍 | 篩碼 |
| 50 | 0.74–1.32 倍 | 最低發表標準 |
| 100 | 0.81–1.22 倍 | 正式曲線 |
| 200 | 0.87–1.15 倍 | 分辨 <20% 差異 |

- Rule of three：0 個事件時，單邊 95% 上界約 3/n [S：[Wikipedia](https://en.wikipedia.org/wiki/Rule_of_three_(statistics))]。
- **獨立單位是 frame，不是 bit。** 同一 frame 的 bit error 高度相關，不可用 bit error 數算 CI。
- 比較兩個碼時用相同 noise seed（common random numbers）配對，再用 McNemar test。

## 8. 評估協定

### 8.1 指標

1. FER 與 UBER=FER/K_user，附 E、N 與 95% CI。
2. **RBER@FER**：FER=1e-3、1e-6、1e-11 的最大 RBER。1e-11 需註明是量測還是 IS。
3. **Gap to bound**：η = p_code(FER)/p_SP(FER)；soft 用 BI-AWGN 的 ΔdB。
4. Floor onset：局部斜率 |d log10 FER / d log10 p| 首次低於 waterfall 最大斜率一半的位置。
5. 平均、p99、p99.99 iteration 數，以及 edge updates per info bit。
6. Undetected FER。
7. 前 20 大 TS：(a,b)、multiplicity、critical number、對 FER 的貢獻。
8. 碼成本：Z、mb、row weight 上限、edge 數、encoder bits。

### 8.2 建議碼集合

共同規則：Z=2^s、每 block 至多一個 circulant、row weight 差 ≤1、dv 為偶數時最後一個 parity block column 用 dv+1、mask 的 parity 區 GF(2) 可逆、無 4-cycle。

| ID | 用途 | mb×nb | Z | dv | row wt | n | k | R | girth 要求 |
|---|---|---|---|---|---|---|---|---|---|
| **C1** | 1KB | 16×146 | 64 | 4 | 36–37 | 9344 | 8320 | 0.8904 | 6，最少 6-cycle |
| **C2** | 2KB | 16×146 | 128 | 4 | 36–37 | 18688 | 16640 | 0.8904 | 6，最少 6-cycle |
| **C4（主力）** | 4KB | 16×146 | 256 | 4 | 36–37 | 37376 | 33280 | 0.8904 | **8（已找到）** |
| C4b | 4KB 高平行 | 8×73 | 512 | 4 | 36–37 | 37376 | 33280 | 0.8904 | **8（已找到）** |
| **C5** | 4KB 中碼率 | 12×142 | 256 | 4 | 47–48 | 36352 | 33280 | 0.9155 | 6 |
| **C6** | 4KB 高碼率 | 9×139 | 256 | 4 | 61–62 | 35584 | 33280 | 0.9353 | 6 |
| A3 | dv 對照 | 16×146 | 256 | 3 | 27–28 | 37376 | 33280 | 0.8904 | 8（已找到） |
| A5 | dv 對照 | 16×146 | 256 | 5 | 45–46 | 37376 | 33280 | 0.8904 | 6 |
| A6 | dv 對照 | 16×146 | 256 | 6 | 54–55 | 37376 | 33280 | 0.8904 | 6 |
| F1 | floor 工具測試碼 | 16×146 | 64 | 3 | 27–28 | 9344 | 8320 | 0.8904 | 6 |
| D1 | dual-diagonal 對照 | 16×146 | 256 | info 4 / parity 2 | 依 mask | 37376 | 33280 | 0.8904 | 6＋ACE |
| R1 | 文獻校準 | (2209,1978) array，γ=5，p=47 | 47 | 5 | 47 | 2209 | 1978 | 0.895 | 6 |
| R2 | 文獻校準 | (2048,1723) RS-LDPC | — | 6 [M] | 32 [M] | 2048 | 1723 | 0.841 | 6 [M] |
| R3 | 2KB 外部比較 | (18396,16416) QC-EG | 待查 | 待查 | 待查 | 18396 | 16416 | 0.892 | 待查 |

C1/C2/C4 的 payload 餘裕分別為 128/256/512 bits，供 CRC 與 metadata 使用。C1–C4 共用 mask，shift 各自最佳化，硬體可共用 layer 排程。

### 8.3 通道與固定 decoder

- 通道：BSC（1 read）、BI-AWGN 3-read（2-bit）、7-read（3-bit）、非對稱 NAND 分布。
- 比碼時固定兩個 decoder：
  - **D-ref**：flooding normalized min-sum，floating-point，飽和值足夠大，100 次迭代。
  - **D-hw**：layered normalized min-sum，4-bit message、6-bit APP，20 次迭代。
- 縮放與通道 LLR 對每個 dv 各自調校後凍結，調校 seed 與驗證 seed 分開。

### 8.4 停止規則

| 階段 | FER 範圍 | 停止條件 |
|---|---|---|
| S0 篩碼 | ≥1e-4 | E≥30 或 N=1e6 |
| S1 waterfall | 1e-2 至 1e-6 | E≥100 |
| S2 低 FER | 1e-6 至 1e-8 | E≥50 或 N=3e9 |
| S3 FPGA | 至 1e-11 | E≥30，或 E=0 且 N≥3/FER_target |
| S4 IS | ≤1e-11 | 相對標準誤 ≤20%，最大權重占比 ≤10%，兩個獨立 seed 的 CI 重疊 |

### 8.5 Pass/fail gates

門檻是本報告的工程建議，不是業界標準。

| Gate | 條件 | 失敗處置 |
|---|---|---|
| G0 結構 | 0 個 4-cycle；rank(H)=mb·Z；H_p 可逆；兩套獨立程式結果一致 | 退回建構 |
| G1 工具校準 | bit-true model 與 reference 逐 bit 一致；F1 上 IS 與 Monte Carlo 在 FER 1e-6 至 1e-7 的 CI 重疊；R1/R2 重現文獻主導 TS | **未過不得引用任何 IS 結果** |
| G2 waterfall | C4、D-hw、BSC：FER 1e-2 的 p ≥0.0074（本次約 0.0075） | 查量化與縮放 |
| G3 無早期 floor | FER 1e-8 以上無 floor onset；殘留 ≤20 bits 的失敗占比 <10% | 枚舉 TS，換 shift |
| G4 TS | IS 估得所有已知 TS 的總 FER ≤ 目標的 1/10 | 移除 TS 或加 post-processing |
| G5 FPGA | 在 G4 相同操作點 N≥9.2e10 且 E=0（4KB、UBER 1e-15），或 E>0 時 95% 上界 ≤3.3e-11 | 收集失敗樣本回到 G4 |
| G6 undetected | 錯誤 codeword 通過 syndrome 後，CRC 全數攔截；CRC 寬度以 2^−r 估算足夠 | 加長 CRC |

**操作點的選法**：G4/G5 在目標 RBER 與更低的 2 個 RBER 點都要跑。floor 問題常在低 RBER 才主導。

**完整性檢查**：FPGA 失敗樣本中出現的 TS，若有任何一個不在 IS 清單內，清單視為不完整，G4 作廢重做。

## 9. 可實作的 QC 建構演算法

```text
輸入: mb, nb, Z=2^s, dv, girth_target ∈ {6,8}, time_limit, seed

# --- 階段 1: mask ---
repeat
  rowwt[0..mb-1] = 0
  for j = nb-1 downto 0:
    w = dv; if dv 為偶數 and j == nb-1: w = dv+1
    rows[j] = 目前 rowwt 最小的 w 個 row（同分隨機）
    更新 rowwt
until GF2_rank(mask 最後 mb 個 column) == mb
# 注意: mb 可被 dv 整除時, 同分集合可能退化成固定分組, 須加入隨機交換

# --- 階段 2: shift ---
# used[a][b][d] : 已有 column 的 s_a - s_b ≡ d 的次數
# path[a][b][d] : 經過兩個相異 column 的 a→c→b 路徑中, 差值為 d 的條數
place(j):
  for t = 1..T:
    s[0] = 0                                  # column 平移等價, 可正規化
    for i = 1..w-1:
      z 由隨機起點掃過 0..Z-1:
        對所有 e < i, d = (s[e]-z) mod Z:
          若 used[rows[e]][rows[i]][d] > 0: 拒絕          # 4-cycle
          c6 += path[rows[e]][rows[i]][d]                  # 新增 6-cycle
        girth 8: 只接受 c6 == 0
        girth 6: 選 c6 最小者（同分比 8-cycle / ACE / TS 分數）
      無合法 z: 重試
    成功則 return s
  return fail

add(j):
  對 column 內每對 (x≠y), a=rows[x], c=rows[y], d=(s[x]-s[y]) mod Z:
    used[a][c][d]++
    # path 更新只和「之前的 column」組合, 避免同 column 重複
    對每個 b∉{a,c}, 每個 p∈pd[c][b]: path[a][b][(d+p) mod Z]++
    對每個 e∉{a,c}, 每個 p∈pd[e][a]: path[e][c][(p+d) mod Z]++
  最後才把本 column 的差值加入 pd

# --- 階段 3: ruin-and-recreate ---
best = {}
while 未超時 and 有 column 未放置:
  未放置的 column 隨機排序, 逐一 place + add
  若已放置數 ≥ |best|: best = 目前解
  否則以 98% 機率回到 best
  隨機移除 1..3 個 column, 重建 used/path/pd

# --- 階段 4: TS 最佳化（尚未實作）---
用 D-hw 在加重雜訊下收集殘留 ≤20 bits 的失敗, 找出 TS
對涉及最多 TS 的 column 重複階段 3, 目標改為 Σ multiplicity × IS 權重

# --- 階段 5: 獨立驗證 ---
展開 H; 檢查 row 兩兩重疊 ≤1（無 4-cycle）
6-cycle 數 = row-overlap graph 的三角形數 − Σ_col C(colwt,3)
GF(2) 消去求 rank(H) 與 rank(H_p)
```

**girth ≥6 測試**：對每對 row (a,b)，所有共同 column 的 (s_a−s_b) mod Z 必須互異。O(nb·dv²)，不需展開。

**girth ≥8 測試**：再加上所有 row triple 的 6-cycle 條件；用 path 表為 O(nb·dv²) 查詢。

**注意**：以上公式假設每個 block 至多一個 circulant。weight-2 circulant 需額外檢查自身 cycle。

## 10. 不確定處與後續工作

1. **所有文獻數字都未核對原文**（§0），優先補讀 arXiv cs/0605051、1212.6465、1902.07332、TCOM09。
2. C4 在 FER 1e-11 的 floor **完全未知**；目前最低只看到約 1e-3。
3. girth 8 對 dv=4 floor 的實際效益、dual-diagonal 對 floor 的影響，都需要本專案自己量。
4. C5/C6 的 shift 還沒用 ruin-and-recreate 最佳化。
5. DE 用 flooding，模擬用 layered；門檻可比，迭代數不可比。
6. soft 結果只有 BI-AWGN 假設，換成真實 NAND 電壓分布後排序可能改變。
7. SC-LDPC 在 R≈0.9 同 latency 的比較沒有找到資料，列為第二階段。

## 附錄 A. 已驗證的 girth 8 實例 [C]

格式：每個 block column 一組，`row:shift`。shift s 表示展開後 block 內第 r 個 row 的 1 在 column (r+s) mod Z。兩者皆 n=37376、k=33280、0 個 4-cycle、0 個 6-cycle、rank(H)=rank(H_p)=4096。尚未做 TS 最佳化。

### A.1 C4：16×146，Z=256

```text
  0| 2:0 8:234 14:27 15:59 | 0:44 5:235 9:165 13:0 | 3:247 4:0 9:124 13:190 | 10:60 11:70 14:0 15:96
  4| 1:0 2:51 3:78 12:195 | 0:0 6:44 7:225 8:224 | 3:209 4:125 5:112 7:0 | 6:0 9:127 10:0 11:185
  8| 0:0 2:109 12:42 14:21 | 5:51 8:0 13:154 15:246 | 1:240 8:140 11:0 14:99 | 4:42 5:10 9:0 12:214
 12| 0:24 3:0 6:90 15:196 | 1:109 7:6 10:0 13:153 | 2:21 7:248 11:0 14:171 | 0:0 4:168 5:4 9:241
 16| 2:166 3:0 6:240 15:149 | 8:0 10:101 12:49 13:27 | 1:219 9:0 11:227 12:154 | 1:228 10:0 14:31 15:191
 20| 0:149 3:0 5:31 6:80 | 4:75 7:0 8:240 13:218 | 0:0 2:153 3:213 11:57 | 1:233 7:219 13:232 14:0
 24| 4:183 5:3 12:0 15:0 | 2:114 8:126 9:0 10:187 | 5:18 6:179 8:0 12:146 | 0:37 1:170 3:0 6:56
 28| 2:86 4:233 7:78 14:0 | 9:113 10:255 13:0 15:134 | 2:8 10:183 11:162 14:0 | 3:0 6:15 9:218 12:241
 32| 0:0 4:226 8:21 13:216 | 1:0 5:119 7:234 11:234 | 5:69 11:0 13:61 15:61 | 3:0 6:196 12:139 14:205
 36| 4:70 7:0 8:43 9:89 | 1:0 2:220 10:57 15:109 | 0:250 1:214 7:133 13:0 | 0:75 4:129 11:0 12:166
 40| 5:183 6:165 10:83 15:0 | 2:146 3:103 9:0 14:123 | 0:178 5:159 8:7 13:0 | 1:131 6:16 8:0 15:56
 44| 2:230 3:42 9:0 11:120 | 7:237 10:223 12:176 14:0 | 4:85 7:213 12:94 13:0 | 2:107 4:48 5:0 11:198
 48| 0:0 8:114 14:120 15:244 | 1:35 3:3 9:0 10:60 | 3:163 6:14 11:0 14:92 | 2:225 7:0 9:36 15:226
 52| 4:26 5:29 12:0 13:138 | 0:82 1:183 8:0 10:48 | 4:13 5:176 6:35 8:0 | 9:0 10:78 11:119 15:163
 56| 6:221 12:0 13:188 14:173 | 1:0 2:169 3:84 7:219 | 0:207 2:43 4:0 7:129 | 6:111 11:238 12:69 13:0
 60| 0:109 1:0 8:113 9:194 | 5:83 10:61 14:0 15:17 | 0:188 3:146 6:0 11:154 | 5:0 7:15 9:88 14:8
 64| 2:0 10:54 13:98 15:213 | 1:191 3:0 8:189 12:141 | 0:21 1:0 2:176 4:179 | 5:0 8:216 10:103 13:165
 68| 3:184 6:166 11:0 12:158 | 7:92 9:161 14:2 15:0 | 4:233 7:242 8:0 10:126 | 0:204 6:126 9:0 11:162
 72| 1:195 2:124 12:0 13:97 | 3:3 5:211 14:172 15:0 | 0:164 4:171 6:139 14:0 | 2:168 4:0 13:181 15:85
 76| 1:0 8:124 10:201 12:2 | 3:188 5:236 7:0 9:0 | 7:30 11:142 13:222 14:0 | 2:125 5:0 6:41 15:173
 80| 1:69 3:224 4:229 9:0 | 0:59 10:115 11:0 12:144 | 5:27 7:236 8:234 11:0 | 9:69 12:0 14:114 15:43
 84| 0:138 8:0 10:226 13:199 | 2:167 3:17 4:0 6:90 | 1:66 2:181 9:232 15:0 | 4:0 10:23 12:234 14:133
 88| 1:49 3:0 6:44 7:36 | 5:164 8:232 11:41 13:0 | 0:3 1:196 3:0 14:14 | 0:133 12:0 13:99 15:85
 92| 4:65 5:200 7:170 10:0 | 2:0 6:241 9:167 11:250 | 7:181 8:38 13:111 14:0 | 5:35 6:214 11:0 15:2
 96| 0:204 1:0 9:65 10:66 | 2:115 3:126 8:0 12:59 | 4:158 7:82 8:64 13:0 | 4:0 6:104 11:48 12:202
100| 3:141 10:191 14:0 15:249 | 0:0 1:65 2:86 9:155 | 0:80 5:171 6:103 10:0 | 1:21 8:138 9:32 13:0
104| 2:212 3:80 12:153 14:0 | 4:0 5:129 7:13 15:178 | 7:29 9:0 11:173 14:251 | 0:32 2:0 4:174 5:111
108| 1:0 6:114 12:98 15:92 | 3:82 8:41 11:250 13:0 | 4:111 5:0 10:189 11:89 | 7:211 8:87 13:0 15:201
112| 0:43 2:0 6:245 9:195 | 1:245 10:234 12:209 14:0 | 3:156 7:145 8:0 9:112 | 0:247 1:223 5:227 10:0
116| 2:21 3:215 14:210 15:0 | 4:101 6:252 12:0 13:84 | 4:0 6:18 7:11 11:20 | 8:138 11:230 12:108 14:0
120| 1:78 3:105 9:0 10:98 | 0:166 5:0 13:134 15:123 | 2:163 5:0 6:248 15:99 | 3:0 7:95 12:124 14:239
124| 0:0 1:94 2:24 4:193 | 8:198 9:10 11:26 13:0 | 0:0 2:195 7:212 10:229 | 1:65 3:186 4:0 6:146
128| 8:165 13:0 14:37 15:210 | 9:26 10:24 11:0 12:145 | 5:0 6:135 7:63 15:0 | 1:203 4:202 5:0 11:194
132| 0:91 8:201 10:9 13:0 | 2:0 9:111 12:181 14:251 | 0:0 2:28 3:140 10:142 | 1:0 7:167 12:37 13:241
136| 3:87 6:235 8:141 9:0 | 4:34 5:0 11:232 15:67 | 8:0 11:237 13:20 14:19 | 2:74 9:53 10:125 14:0
140| 5:44 6:14 12:0 15:33 | 1:45 3:0 4:103 7:34 | 0:72 10:0 12:177 14:106 | 1:0 4:150 5:129 6:180
144| 0:0 3:250 7:47 13:13 | 2:179 8:39 9:183 11:211 15:0
```

### A.2 C4b：8×73，Z=512

```text
  0| 0:0 1:275 3:317 7:328 | 1:0 4:126 5:216 7:424 | 2:179 3:434 4:0 6:462 | 0:156 1:163 5:0 7:465
  4| 2:508 3:72 4:0 6:463 | 0:202 4:416 6:298 7:0 | 1:205 2:14 3:143 5:0 | 0:330 2:0 3:71 7:157
  8| 0:48 1:64 4:0 5:355 | 0:0 1:1 5:80 6:26 | 2:0 3:430 4:208 7:56 | 3:116 4:241 5:0 6:420
 12| 0:206 1:326 2:458 6:0 | 0:211 3:280 4:0 7:229 | 1:256 5:504 6:0 7:342 | 2:459 3:0 4:245 5:325
 16| 0:458 1:417 2:0 6:173 | 0:94 4:0 5:166 7:175 | 2:363 3:402 6:0 7:173 | 0:263 1:230 2:0 4:327
 20| 1:503 5:0 6:105 7:104 | 0:151 1:341 3:496 6:0 | 2:0 3:334 4:476 5:438 | 0:43 4:0 5:463 7:373
 24| 1:275 2:265 6:272 7:0 | 0:105 3:183 5:0 7:300 | 1:261 2:450 3:0 4:167 | 0:188 2:0 5:320 6:500
 28| 1:322 3:176 4:474 6:0 | 0:0 5:477 6:288 7:491 | 1:87 2:63 3:0 7:369 | 0:447 3:0 4:373 7:170
 32| 1:153 2:231 4:240 5:0 | 0:99 2:0 6:167 7:308 | 1:192 3:0 5:175 6:21 | 1:351 3:0 4:220 7:457
 36| 0:271 2:377 5:0 6:166 | 1:331 4:403 5:285 6:0 | 0:169 2:294 4:150 7:0 | 1:145 2:0 3:324 4:158
 40| 0:270 3:324 6:0 7:407 | 1:362 5:151 6:0 7:90 | 0:145 3:167 4:206 5:0 | 0:140 2:216 6:0 7:36
 44| 1:42 2:213 3:311 4:0 | 0:505 1:442 4:0 5:469 | 2:122 5:295 6:109 7:0 | 0:377 2:0 3:154 5:110
 48| 1:17 3:43 4:0 6:344 | 0:454 2:0 4:407 7:163 | 1:215 3:0 5:409 7:309 | 1:0 3:147 5:67 6:84
 52| 2:411 4:464 6:464 7:0 | 0:303 2:86 3:0 7:254 | 0:0 1:150 4:341 5:196 | 0:0 1:415 2:340 6:30
 56| 3:0 4:37 6:45 7:150 | 1:224 5:421 6:0 7:239 | 0:246 2:362 3:0 5:227 | 3:112 4:51 6:0 7:220
 60| 0:0 1:160 4:315 5:116 | 2:317 5:0 6:12 7:376 | 0:44 1:308 2:93 3:0 | 0:0 2:48 4:446 5:179
 64| 3:187 4:511 6:9 7:0 | 1:487 3:131 4:98 7:0 | 1:0 2:422 5:314 6:154 | 0:140 2:0 6:62 7:310
 68| 0:365 1:0 3:257 5:396 | 3:0 4:305 5:95 7:216 | 0:231 1:79 4:0 6:389 | 2:368 3:104 4:0 6:294
 72| 0:380 1:0 2:131 5:443 7:348
```

