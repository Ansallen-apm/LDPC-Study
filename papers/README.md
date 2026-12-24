# 關鍵論文清單

日期：2026-12-24。相關檔案：[逐項核對](verification.md)、[TLC／QLC 參考資料](nand-reference.md)、[數值表](nand-reference.csv)。

PDF 沒有放進專案，因為轉散布權利不明。以下 arXiv 論文可從 `https://arxiv.org/abs/<編號>` 取得。

## 1. 閱讀順序

### 第一批：直接影響目前三個實驗

| 順位 | 論文 | 為什麼讀 |
|---:|---|---|
| 1 | [1711.11427](https://arxiv.org/abs/1711.11427) Cai et al., Errors in Flash-Memory-Based SSDs | 唯一取得的 TLC 逐 state mean／sigma 完整表（附錄 Table 5–7），可直接校準通道；但為 planar |
| 2 | [2204.02359](https://arxiv.org/abs/2204.02359) GDBF with momentum | 有完整規則與參數，含 R=0.84；dv=4 的設定我們還沒試過 |
| 3 | [2208.13022](https://arxiv.org/abs/2208.13022) PCM partitioning for layered decoding | 「layer distance」就是正交分組的正式定義，附構造法 |
| 4 | [2104.06867](https://arxiv.org/abs/2104.06867) Error floor of row-layered decoders | layer 順序會明顯改變 floor；附挑順序的方法 |
| 5 | [2511.00075](https://arxiv.org/abs/2511.00075) PDA-LSTM | 取得的唯一 232 層 QLC 實測 RBER 對 P/E、烘烤時間 |
| 6 | [1212.6465](https://arxiv.org/abs/1212.6465) Quasi-uniform quantisation | 多 1 bit 就能大幅降 floor，硬體代價低 |

### 第二批：決定演算法與量化

| 順位 | 論文 | 為什麼讀 |
|---:|---|---|
| 7 | [2111.08920](https://arxiv.org/abs/2111.08920) Layer-specific RCQ | (9472,8192)、dv=4、layered、10 iterations，與 flash 條件最接近 |
| 8 | [1402.2773](https://arxiv.org/abs/1402.2773) NGDBF | 有 R=0.9356、dv=4 的曲線與參數 |
| 9 | [1204.2577](https://arxiv.org/abs/1204.2577) Column-layered decoder | (4096,3584)、(4,32)，有面積與時脈 |
| 10 | [2310.15801](https://arxiv.org/abs/2310.15801) GA-MS | 28 nm post-layout，含功耗與面積拆解，是最完整的硬體對照點 |
| 11 | [2505.19027](https://arxiv.org/abs/2505.19027) Optimised schedule | 證明只消 stall 會傷 BLER |
| 12 | [2206.11532](https://arxiv.org/abs/2206.11532) Weighted SP-MS | 2–3 bit 訊息的 floor 修補，參數完整 |

### 第三批：背景與系統

| 論文 | 為什麼讀 |
|---|---|
| [2104.09611](https://arxiv.org/abs/2104.09611) Read-retry | 160 顆 3D TLC 的錯誤數、retry steps、sensing timing |
| [2511.06249](https://arxiv.org/abs/2511.06249) STAR | TLC、QLC 每個 boundary 的錯誤分布；品質存疑，只看形狀 |
| [2404.10355](https://arxiv.org/abs/2404.10355) AERO | 3D TLC 到 5K P/E 的最大錯誤數 |
| [2107.11479](https://arxiv.org/abs/2107.11479) Column-layered floor | 選 column-layered 前要看 |
| [1902.07332](https://arxiv.org/abs/1902.07332) TS elimination | 搜尋法可用，但只示範到 R=0.75 |
| [1209.0532](https://arxiv.org/abs/1209.0532)、[1208.1326](https://arxiv.org/abs/1208.1326) | LLR 飽和與 floor 的關係 |
| [2111.10039](https://arxiv.org/abs/2111.10039) cVAE-GAN | TLC 尾部模型比較 |
| [1807.05140](https://arxiv.org/abs/1807.05140)、[1808.04016](https://arxiv.org/abs/1808.04016) Luo et al. | 3D MLC 的 layer、early retention；尾部模型 |
| [1309.0566](https://arxiv.org/abs/1309.0566)、[2202.05661](https://arxiv.org/abs/2202.05661) | soft read 讀壓最佳化 |
| [2609.36727](https://arxiv.org/abs/2609.36727) HARS | 新的 BF 規則，迭代更少，但只測 R=1/2 |
| [2310.07194](https://arxiv.org/abs/2310.07194) Boosted neural MS | 附[程式](https://github.com/ghy1228/LDPC_Error_Floor)，短碼 |

### 開源程式

- [lwalkera/qcldpc](https://github.com/lwalkera/qcldpc)，**GPL-3.0**：16 KiB flash 級 QC-LDPC，含 C++ 模型、RTL、stall-free 排程、trapping-set 搜尋。功能與本案最接近，可作對照；若要併入閉源硬體，授權需先確認。數據為作者自報。
- [CMU-SAFARI/MQSim](https://github.com/CMU-SAFARI/MQSim)：系統延遲模擬；讀取延遲為固定 75 µs，未找到 RBER 模型。
- NPC_Code（Min-error）：重播 3D TLC 讀值的程式，**原始量測資料沒有附上**。

## 2. 沒有取得、請優先提供的資料

以下主機在目前網路設定下拒絕連線，或需要登入／授權，沒有嘗試繞過。

| 優先 | 文件 | URL | 用途 |
|---:|---|---|---|
| 1 | QCFlash 資料集（Micron 96 層 QLC 的 wordline Vth，約 14 MB） | https://zenodo.org/records/21517028 | **最有價值**：可能補上 QLC 逐 state 分布 |
| 2 | UP-GDBF（2022） | https://ieeexplore.ieee.org/document/9902993 | 現行 BF 主線的依據，全部數字未驗證；期刊為 open access |
| 3 | TTGDBF | https://ieeexplore.ieee.org/abstract/document/11644306/ | 同上 |
| 4 | Shaving Retries with Sentinels（MICRO 2020） | https://www.microarch.org/micro53/papers/738300a483.pdf | 3D QLC 特性量測 |
| 5 | CiFKit（MLC／QLC Vth 工作表） | https://github.com/RAM-Research/CiFKit | 需登入或已非公開 |
| 6 | Retention Accelerated Testing for 3-D QLC NAND | https://ieeexplore.ieee.org/document/10824831/ | QLC 溫度換算 |
| 7 | HeatWatch（HPCA 2018） | https://ghose.cs.illinois.edu/papers/18hpca_heatwatch.pdf | 3D 溫度與 Vopt 漂移 |
| 8 | MASS（ASP-DAC 2026） | https://www.cse.cuhk.edu.hk/~pclee/www/pubs/aspdac26.pdf | SSD QC-LDPC masking |
| 9 | LaLDPC（MSST 2017）、BitFlip（MSST 2020） | https://msstconference.org/MSST-history/2017/Papers/LatencyAwareLDPC.pdf 、https://msstconference.org/MSST-history/2020/Papers/04.BitFlip.pdf | soft-read 延遲表的原始出處 |
| 10 | Double update queue layered decoder | https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9099722/ | pipeline conflict 解法；open access |
| 11 | Zhang et al.，802.3an absorbing set 系列 | https://web.eecs.umich.edu/~zhengya/papers/zhang_asilomar09.pdf | 量化 decoder 的主導集合 |
| 12 | TLC／QLC retry（MDPI） | https://www.mdpi.com/2673-4117/7/10/563 | TLC／QLC retry 資料；open access |

第 1、2、10、12 項若開放對應主機即可取得；第 1 項的內容只由頁面描述得知，尚未確認格式與授權。

**自有資料仍最重要**：若能提供任一 TLC 或 QLC 晶片的逐頁 bit-error 圖（含讀壓、P/E、溫度、頁型、layer），價值高於上表全部。

## 3. 涵蓋範圍

共下載約 60 篇 arXiv 論文。讀完全文的只有少數；多數是讀相關章節、表與圖，逐篇程度標在 `verification.md`。搜尋是取樣，不是完整文獻回顧；「沒有找到」不代表不存在。
