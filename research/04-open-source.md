# 04 Open-source LDPC 資源盤點與實測

日期：2026-12-24。標記：**[實測]** 本次親自 build/run；**[讀碼]** 讀過 clone 內的檔案；**[未驗證]** 只來自搜尋摘要或作者宣稱。
Commit 日期是 default branch 在 clone 當天的最新 commit。授權說明為工程判讀，不是法律意見。

## 1. 結論

| 用途 | 建議 | 理由 | 主要限制 |
|---|---|---|---|
| 主力 simulator | **AFF3CT** (MIT) | 可直接吃 alist / QC 矩陣，1KB 與 4KB 高碼率碼都跑得動 [實測] | message bit-width 建模不足；預設 build 會少掉一批 SIMD decoder（見 3.1） |
| 交叉驗證與矩陣產生 | **ldpc-toolbox** (MIT/Apache-2.0) | 內建 CCSDS C2、AR4JA、DVB-S2、5G NR 產生器，含 8-bit 與 layered decoder [實測] | BER 模式不接受 rank-deficient H，C2 無法直接跑 |
| RTL baseline | **dshekhalev/FEC** (MIT) 的 `gsfc_ldpc` | CCSDS (8176,7154)、rate 7/8、約 1KB QC-LDPC，Verilator 可跑 [實測] | 作者只公開最低效能版；上游 testbench 在 Verilator 下不能用 |
| Neural decoder | ghy1228/LDPC_Error_Floor（README 稱 MIT） | 針對 error floor 的 boosted neural min-sum | TF 2.4 / Python 3.6 舊環境，附的碼都很短；未執行 |

**缺口**：沒有找到授權寬鬆、4KB 高碼率、layered、且針對 NAND 的開源 RTL，也沒有找到 Chisel LDPC decoder。這是「搜尋未見」，不代表不存在（GitHub search API 在本環境無法使用，只能靠一般網頁搜尋）。NAND 用的 H 矩陣與 layered RTL 應自行開發。

## 2. 盤點

「適用性」指 1KB–4KB、高碼率（約 0.88 以上）QC-LDPC。

### 2.1 Simulator 與 CPU library

| 專案 | 授權（讀 LICENSE） | 最後 commit | 語言 | Decoder / quantisation | 適用性 |
|---|---|---|---|---|---|
| [aff3ct/aff3ct](https://github.com/aff3ct/aff3ct) | MIT | 2026-12-13 | C++ | flooding、horizontal/vertical layered；SPA、LSPA、MS、OMS、NMS、AMS；bit-flipping (WBF、MWBF、PPBF)、Gallager A/B/E、peeling；8/16/32/64-bit | **適合** [實測] |
| [daniestevez/ldpc-toolbox](https://github.com/daniestevez/ldpc-toolbox) | MIT OR Apache-2.0 | 2025-11-26 | Rust | flooding、horizontal layered；Phi、Tanh、Min\*approx、A-Min\*；f64/f32/i8 | 適合產生矩陣；BER 要求 parity 部分可逆 [實測] |
| [radfordneal/LDPC-codes](https://github.com/radfordneal/LDPC-codes) | 自訂寬鬆條款：保留著作權聲明並註明修改；但 `rand.c` 部分取自 GNU C Library，屬 LGPL | 2020-09-08 | C | SPA (probability propagation)、浮點 | 任意 H 可用；無 QC、無定點 |
| [xdsopl/LDPC](https://github.com/xdsopl/LDPC) | 0BSD 型 | 2023-05-05 | C++ | MS、OMS、MS-C、SPA、lambda-min、self-corrected；flooding/layered；浮點與 saturating fixed-point | 可當演算法參考；code table 以 DVB 為主 |
| [aicodix/code](https://github.com/aicodix/code) | 0BSD 型 | 2026-12-24 | C++ | layered SISO LDPC（header-only） | 可參考；未細讀 |
| [quantumgizmos/ldpc](https://github.com/quantumgizmos/ldpc) | MIT | 2025-12-08 | C++/Python | SPA、min-sum；serial/parallel；以量子碼為主，另有 OSD 類後處理 [OSD 未驗證] | 適合研究後處理，不適合高速 FER |
| [tavildar/LDPC](https://github.com/tavildar/LDPC) | MIT | 2026-01-18 | C/MATLAB | BP、min-sum；802.11n | 碼太短 |
| [talenik/YALDPC](https://github.com/talenik/YALDPC) | BSD-3 | 2023-12-06 | C99/MATLAB | single-scan layered min-sum；浮點/定點（無 saturation） | WiFi 6/WiMAX，碼太短 |
| [adamgreig/labrador-ldpc](https://github.com/adamgreig/labrador-ldpc) | MIT | 2024-02-22 | Rust | CCSDS TC/TM 碼 | 最高 rate 4/5 |
| [hichamjanati/pyldpc](https://github.com/hichamjanati/pyldpc) | BSD-3 | 2020-06-18 | Python | BP | 教學用 |
| [supermihi/lpdec](https://github.com/supermihi/lpdec) | **GPL-3.0** | 2020-02-26 | Python/Cython | LP / ML decoding | 只適合短碼 |
| [blegal/Fast_LDPC_decoder_for_x86](https://github.com/blegal/Fast_LDPC_decoder_for_x86) | **無 LICENSE** | 2020-10-01 | C++ SIMD | OMS、NMS layered 定點 | README 稱需要 ICC + MKL；無授權即不可商用 |
| [ocudu/ocudu](https://gitlab.com/ocudu/ocudu)（srsRAN Project 後繼） | BSD-3-Clause-Open-MPI | 2026-12-24 | C++/CUDA | 5G layered min-sum，預設 scaling 0.8；AVX2/AVX512/NEON；另有 CUDA decoder | 綁 5G base graph；檔頭提醒 3GPP 規格可能另需授權 |
| [OpenAirInterface](https://github.com/openairinterface/openairinterface5g) | **CSSL v1.0**：研究用途免專利費，其他用途須另談 FRAND 專利授權 | 2026-12-19 | C/CUDA | 5G min-sum SIMD | 不建議放進產品 |

### 2.2 GPU

| 專案 | 授權 | 最後 commit | 說明 |
|---|---|---|---|
| [NVlabs/sionna](https://github.com/NVlabs/sionna) | Apache-2.0 | 2026-12-08 | PyTorch；`LDPCBPDecoder` 接受任意 H，可選 boxplus、minsum、offset-minsum 或自訂 CN update 與 schedule。最適合做可微分與 neural 研究 [讀碼，未執行] |
| [robertwgh/cuLDPC](https://github.com/robertwgh/cuLDPC) | Apache-2.0 | 2020-12-16 | CUDA 4/5 時代；WiMAX/802.11n；min-sum、SPA |
| [Omer-Sella/cudaLDPC](https://github.com/Omer-Sella/cudaLDPC) | MIT | 2024-11-07 | 小型 CUDA min-sum |
| [NVIDIA/cudaqx](https://github.com/NVIDIA/cudaqx) | Apache-2.0，**但 `libcudaq-qec-nv-qldpc-decoder.so` 閉源**，受 NVIDIA 授權約束 | 2026-12-18 | 量子碼 decoder |

本機沒有 GPU，本節均未執行。

### 2.3 RTL / HLS

| 專案 | 授權 | 最後 commit | 語言 | 內容 | 適用性 |
|---|---|---|---|---|---|
| [dshekhalev/FEC](https://github.com/dshekhalev/FEC) | MIT | 2026-10-19 | SystemVerilog | GSFC/CCSDS (8176,7154)、5G NR、WiMAX、DVB-S2/S2X；2D normalized min-sum，可選 self-corrected。BeiDou NB-LDPC 等高效能版僅附 netlist | **最接近**：GSFC 約 1KB、7/8 [實測]。DVB-S2 為 64800-bit |
| [imlibra/FEC](https://github.com/imlibra/FEC) | MIT | 2023-06-26 | SystemVerilog | 內容與上者重疊的舊版 | 用上游即可 |
| [biren15/…LDPC-Decoder](https://github.com/biren15/Design-and-Verification-of-LDPC-Decoder) | **無** | 2017-09-17 | Verilog | 802.16e fully parallel min-sum | 短碼、無授權 |
| [crboth/LDPC_Decoder](https://github.com/crboth/LDPC_Decoder) | **無** | 2016-09-11 | Verilog/MATLAB | rate 1/2，由 MATLAB 產生 Verilog | 同上 |
| [adimitris/verilog-LDPC-decoder](https://github.com/adimitris/verilog-LDPC-decoder) | **GPL-3.0** | 2021-01-08 | SystemVerilog | min-sum | 小型；copyleft |
| [vaithak/ldpc-code-decoder](https://github.com/vaithak/ldpc-code-decoder) | **GPL-3.0** | 2020-07-16 | Verilog | partly parallel | 小型；copyleft |
| [OpenResearchInstitute/dvb_fpga](https://github.com/OpenResearchInstitute/dvb_fpga) | CERN-OHL-W-2.0 | 2026-05-16 | VHDL | DVB-S2 **發射端**，只有 encoder | 無 decoder |
| [Cosmos+ OpenSSD](https://github.com/Cosmos-OpenSSD/Cosmos-plus-OpenSSD) | GPL-3.0 | 2022-07-29 | Verilog | NAND controller；ECC 為 **BCH**，repo 內未見 LDPC | 可當系統平台參考 |
| [Xilinx/Vitis_Libraries](https://github.com/Xilinx/Vitis_Libraries) | Apache-2.0 | 2026-11-13 | HLS C++ | 檔名搜尋**沒有 LDPC** | 不適用 |

HLS：只找到論文（HF-LDPC、Politecnico di Torino 的 OAI→Vitis HLS 論文等），未找到可直接使用的 binary QC-LDPC HLS repo [未驗證]。

### 2.4 矩陣與碼建構

| 來源 | 授權 | 內容 | 適用性 |
|---|---|---|---|
| [aff3ct/configuration_files](https://github.com/aff3ct/configuration_files) (2026-08-10) | **repo 內無 LICENSE** | 5G NR BG1/BG2 全部 Z、DVB-S2 64800（含 rate 9/10）、CCSDS、10GBASE-T (2048,1723)、WiFi、WiMAX、MacKay | 10GBASE-T 適合做 error floor 基準；研究可用，散布前需確認授權 |
| ldpc-toolbox | MIT/Apache-2.0 | CCSDS C2 與 AR4JA、DVB-S2、5G NR 產生器；PEG、MacKay-Neal | **C2 為首選公開 1KB 基準** [實測] |
| [Lcrypto/classic-PEG-](https://github.com/Lcrypto/classic-PEG-) (2025-06-23) | Apache-2.0；部分源自 Hu/MacKay 的原始碼 | PEG、QC-PEG + ACE | 本次高碼率測試未能在時限內完成 [實測] |
| [simgunz/802.11n-ldpc](https://github.com/simgunz/802.11n-ldpc) (2021-09-22) | MIT | 802.11n prototype matrix | 短碼 |
| [MacKay database](https://www.inference.org.uk/mackay/codes/data.html) | 未找到授權條款 [未驗證] | alist 集合 | 未下載 |
| [RPTU Channel Codes DB](https://rptu.de/en/channel-codes/channel-codes-database) | 搜尋摘要：可免費下載、要求引用；無正式授權 [未驗證] | alist 與 ML FER 曲線 | 適合短碼對照 |
| MASS (ASP-DAC 2026) | [未驗證] | 論文稱開源其 SSD 用 QC-LDPC masking 建構，並整合進 MQSim | **最相關但 repo URL 未能取得**，論文所在網域被本環境阻擋，建議人工追 |
| [CMU-SAFARI/MQSim](https://github.com/CMU-SAFARI/MQSim) (2025-10-09) | MIT 型 | SSD 系統模擬 | 可評估 decode latency 對系統的影響；無 LDPC 檔案 |

### 2.5 Neural decoder

| 專案 | 授權 | 最後 commit | 說明 |
|---|---|---|---|
| [ghy1228/LDPC_Error_Floor](https://github.com/ghy1228/LDPC_Error_Floor) | README 稱 MIT，**但沒有 LICENSE 檔**；部分程式改自無授權的 KyrieTan repo | 2026-04-29 | TF 2.4；boosted NMS；附 WiMAX、802.11n、5G 短碼 |
| [ghy1228/Neural_BP_MS_Decoder](https://github.com/ghy1228/Neural_BP_MS_Decoder) | **無** | 2026-03-23 | 上者作者的 PyTorch 版 |
| [ShapeLayer/neural-ldpc-decoder-torch](https://github.com/ShapeLayer/neural-ldpc-decoder-torch) | MIT 僅涵蓋修改部分；LICENSE 自述上游 KyrieTan 未授權 | 2025-11-15 | PyTorch port |
| [KyrieTan/Neural-Protograph-LDPC-Decoding](https://github.com/KyrieTan/Neural-Protograph-LDPC-Decoding) | **無** | 2021-02-03 | 上述專案的源頭 |

授權鏈不乾淨：商用時應依論文重寫，不要沿用程式碼。均未執行。

## 3. 實測

環境：4 vCPU Xeon 2.30GHz（AVX-512）、g++ 13.3。長時間工作綁在 CPU 0–1；開頭約 10 分鐘 AFF3CT build (-j2) 與單執行緒 RTL 編譯/模擬同時進行，短暫超過 2 核。所有檔案在 `/tmp/claude-0/s/274633766428/scratchpad/`（`oss/`、`build/`、`harness/`、`codes/`），屬暫存區，要保留請另外複製。

### 3.1 AFF3CT：成功，但有三個坑

```
git submodule update --init --recursive --depth 1
cmake -S <src> -B <build> -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CXX_FLAGS="-march=native -funroll-loops -faligned-new" \
  -DAFF3CT_OVERRIDE_VERSION=v4.0.0-0-g8980061
make -j2        # 本次 28 分鐘
```

1. **shallow clone 無 tag，cmake 失敗**。需用 `AFF3CT_OVERRIDE_VERSION` 或 full clone。上面的 v4.0.0 是我填的 placeholder，**實際版本是 commit 8980061**，上游已有 v4.8.0 tag。
2. **預設 C++11 會靜默少掉 decoder**。`Decoder_LDPC.cpp` 用 `#ifdef __cpp_aligned_new` 包住新版 INTER SIMD decoder，預設 build 下 flooding INTER 與 SPA layered INTER 都回報 `Cannot allocate the object`。實際做法是先用預設旗標 build，再以 `-faligned-new` 只重編該檔並 relink，之後可用。上面把旗標放進整體 build 的寫法是等價的建議，**本身未重跑**。
3. **定點限制**：NMS layered INTER 在 8-bit 會丟 `does not work in 8-bit fixed-point`，16-bit 可用；OMS 可用 8-bit。POW2 quantizer 要求小數位大於 0。`--qnt-bits` 只限制 channel LLR，未見可獨立設定 C2V/V2C 為 3–5 bit 的選項 [讀碼，未窮盡]，硬體 bit-true 研究仍需自己的模型。

共用參數：`-C LDPC --enc-type AZCW --src-type AZCW --mdm-type BPSK -i 20 --dec-simd INTER -t 2 --mnt-max-fe 50`，BI-AWGN、all-zero codeword。

**CCSDS C2 (8176,7154)，20 iterations，FER（括號為 frame error 數）**

| Decoder | 3.6 dB | 3.8 dB | 4.0 dB |
|---|---|---|---|
| Layered SPA float | 4.5e-2 (50) | 7.9e-4 (50) | 0 / 86,976 |
| Layered NMS 0.75 float | 8.2e-2 (54) | 1.46e-3 (50) | 0 / 170,576 |
| Layered OMS 0.5 float | 1.3e-1 (51) | 2.4e-3 (50) | 1.6e-5 (**2**) |
| Flooding SPA float | 8.2e-2 (55) | 2.8e-3 (50) | 6e-5 (**2**) |
| Flooding NMS 0.75 float | 2.0e-1 (53) | 5.2e-3 (50) | 3e-5 (**2**) |
| Layered NMS，6-bit LLR（1 小數位），16-bit 運算 | 2.1e-1 (59) | 3.8e-3 (51) | 7e-6 (**1**) |
| Layered OMS offset 1 LSB，6-bit LLR，8-bit 運算 | 1.6e-1 (62) | 1.6e-2 (53) | 8.9e-3 (50) |

- 粗體（1–2 個 FE）只能看數量級。0 FE 時 AFF3CT 表格印的是 1/frames，**不是量測值**，95% 上界約為 3/frames。
- 8-bit OMS 在 4.0 dB 幾乎不再下降，推測是 posterior saturation 或 offset 過大，未查證，不可視為碼本身的 floor。
- 另跑過 4b/2、5b/3、6b/3 小數位的設定，LLR 範圍不足而嚴重飽和（4.0 dB LLR 均值約 8.8），屬設定不當，不採用。4–5 bit LLR 因此**沒有有效的 AFF3CT 結果**。

**自製 4KB QC 碼**：`codes/qc4k.qc`，N=36864、K=32768、rate 0.889、Z=256、mb×nb=16×144、column weight 4、row weight 36，greedy 避開 4-cycle。只用來證明工具可行，未做 trapping set 最佳化。

| Decoder | 3.4 dB | 3.6 dB | 3.8 dB |
|---|---|---|---|
| Layered NMS float | 1.0 | 4.3e-1 (62) | 2.0e-4 (**9**) |
| Layered NMS，6-bit LLR | 1.0 | 8.2e-1 (79) | 2.2e-3 (51) |

速度：float 在 3.8 dB 約 37 Mb/s（AFF3CT 顯示的 SIM_THR，2 threads）。據此估算，每個 SNR 點在 FER 1e-6 附近收 50 個 FE 約需 5e7 frames × 32768 bit，約半天；1e-8 以下不可能靠純 Monte Carlo CPU 完成，error floor 需要 importance sampling、GPU 或 FPGA。

### 3.2 ldpc-toolbox：成功

`cargo build --release --locked -j1`，1 分 34 秒。

- `ldpc-toolbox ccsds-c2 > c2.alist`：得到 8176×1022，column weight 4、row weight 32。
- 對 C2 跑 `ber`：**失敗**，`the square matrix formed by the last columns of the parity check is not invertible`。
- AR4JA k=4096 rate 4/5（`--puncturing 1,1,1,1,1,1,1,1,1,1,0`，20 iterations，Eb/N0 2.8 dB，各 50 FE）：HLAminstari8 FER 3.14e-2；HLPhif64 FER 2.77e-2，在統計誤差內接近。

### 3.3 RTL：dshekhalev/FEC GSFC decoder，成功（用自製 harness）

- Verilator 5.054 由 PyPI wheel `verilator` 5.54.0 取得。wheel 內的 coroutine 旗標是空的，`--timing` 需手動加 `-CFLAGS "-std=c++20 -fcoroutines"`。
- **上游 `bertest.sv` 編得過但結果無效**：60,000 cycle 內 encoder 只收到 8 個 valid，decoder 收到 0 個，因此沒有任何 decode 輸出。判斷是 testbench 與 Verilator 的相容問題，根因未追到底；上游流程是 ModelSim/Questa。
- 改用 `harness/gsfc_top.sv` + `harness/tb.cpp`：隨機資料 → RTL encoder → BPSK/AWGN → 截斷量化（與上游 testbench 相同）→ RTL decoder。每個設定點前 20 個 codeword 都以獨立實作的 H 檢查，**全部 syndrome = 0**。

`iNiter=20`、`ifmode=1`（early stop）、V/C normalization 皆 0.75：

| LLR/node 寬度 | Eb/N0 | Frames | FE | FER | 平均 cycle/frame |
|---|---|---|---|---|---|
| 5-bit | 3.6 | 65 | 50 | 7.7e-1 | 48,548 |
| 5-bit | 3.8 | 322 | 50 | 1.6e-1 | 40,716 |
| 5-bit | 4.0 | 1,500 | 15 | 1.0e-2 | 30,135 |
| 5-bit | 4.2 | 1,500 | 0 | 95% 上界約 2e-3 | 24,228 |
| 4-bit | 3.8 | 55 | 50 | 9.1e-1 | 49,329 |
| 4-bit | 4.0 | 100 | 50 | 5.0e-1 | 45,916 |
| 4-bit | 4.2 | 1,023 | 50 | 4.9e-2 | 33,616 |

- 沒有出現「資料錯但 decoder 未回報 decfail」的 frame（樣本小，不足以估 undetected error rate）。
- 固定 10 iterations 為 25,958 cycle/frame。若採作者宣稱的 250MHz [未驗證，未合成]，約 79 Mb/s（coded），與 README 的 70–80 Mb/s 相符。**離 SSD 需要的 Gb/s 級差約兩個數量級**，只能當功能 baseline。
- 粗估比 float flooding NMS 差約 0.2–0.3 dB。這混合了 bit-width、截斷量化、LLR scaling 與雙重 normalization 的影響，未拆解；兩邊也分別用隨機與 all-zero codeword。
- 未做 synthesis，沒有 PPA 數據。5G NR 核心試跑 lint 時我指定的 top 檔在新版 repo 不存在，沒有繼續。

### 3.4 QC-PEG + ACE（Lcrypto）：編譯成功，執行逾時

用 `g++ -O2` 直接編譯（沒用上游腳本，`example.sh` 內含 `sudo`）。目標 4×36 protomatrix、兩段 lifting 4×256，單執行緒 250 秒內未完成，停在第 18 個 column 反覆尋找 full-rank，無輸出。

## 4. 授權重點

- **可商用、低風險**：MIT / BSD / Apache-2.0 / 0BSD（AFF3CT、ldpc-toolbox、dshekhalev/FEC、Sionna、xdsopl）。需保留聲明；MIT/BSD 沒有明文專利授權。
- **避免進入產品**：GPL-3.0（lpdec、兩個小型 Verilog decoder、Cosmos+）；OAI CSSL 的非研究用途需另談專利授權。
- **無授權即保留所有權利**：biren15、crboth、blegal、KyrieTan、ghy1228 的 PyTorch 版、aff3ct/configuration_files。只宜閱讀，不宜複製。
- 軟體授權不涵蓋演算法、NAND ECC 或 3GPP 標準必要專利，產品化前需另做 FTO。

## 5. 建議下一步

1. 以 AFF3CT（加 `-faligned-new`）當外部 golden reference，校驗自建的 bit-true simulator；第一個對照點用 C2、20 iterations、3.6/3.8 dB。
2. 公開 benchmark：C2 (8176,7154) 為 1KB；10GBASE-T (2048,1723) 看 error floor；DVB-S2 9/10 看長碼。NAND 類 4KB 碼需自行設計並公開 seed 與 H。
3. RTL 從零設計 layered 架構，沿用本次 C++/Verilator harness 做法，以 dshekhalev/FEC 當功能與面積對照。
4. 人工追 MASS 的 repo，確認授權後評估其矩陣。
5. Neural 方向以 Sionna 自訂 CN update 重寫，避開授權不明的程式碼。

## Sources

各表連結之外：[MASS 論文 PDF（未能開啟）](https://www.cse.cuhk.edu.hk/~pclee/www/pubs/aspdac26.pdf)、[HF-LDPC](https://par.nsf.gov/servlets/purl/10567295)、[OAI LDPC 移植 HLS 論文](https://webthesis.biblio.polito.it/19273/1/tesi.pdf)、[Boosted neural decoder](https://arxiv.org/abs/2310.07194)、[YALDPC 論文](https://arxiv.org/pdf/2306.12063)。以上只讀搜尋摘要。
