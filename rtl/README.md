# RTL：解碼子系統、輸出介面與 encoder

以 E15 的兩顆解碼器為核心，補上整合層、硬判決輸出、reset 與 encoder。碼是 P20（38,400 bits，資料 33,280 bits＝4,096 bytes＋64 bytes 給 CRC／metadata）。

**狀態：RTL 模擬通過，沒有做 P&R。** 937／891 MHz 是 E15 舊網表的結果；這裡改了核心（reset、讀出埠），要重跑 P&R 才能引用。

## 模組

| 檔案 | 內容 |
|---|---|
| `src/ldpc_dec.sv` | 解碼子系統頂層：N 顆 CL2＋1 顆共用 min-sum，NC 組輸入／輸出通道，設定暫存器、計數器、abort |
| `src/cl2_eng.sv`、`src/ms_eng.sv` | 各引擎的 frame 控制；CL2 解不出來的 frame 由 min-sum 直接取走，不需額外 frame buffer |
| `src/bf_top.sv`、`src/ms_top.sv`（與 `*_units.sv`） | E15 核心，加上讀出埠；CL2 的 reset 已修正 |
| `src/ldpc_enc.sv` | encoder，256 bits/週期，參數 `R`＝每週期處理的係數數目 |
| `src/rst_sync.sv` | reset 同步器 |
| `tables/` | 碼、查表（由 `scripts/gen_tables.sh` 產生）；`P20z.txt` 是 P20 改 bit 標號，同一個碼，CL2 因此不需輸入旋轉 |

兩種設定：`N=1, NC=1`（省電）與 `N=6, NC=2`（吞吐量，預設）。

## 介面

- **資料**：valid／ready，解碼器每拍 2,048 bits、每 frame 19 拍（最後一拍只用低 1,536 bits）；encoder 每拍 256 bits。
- **順序**：frame 依完成順序輸出，用 8-bit tag 辨識，並從進來的通道出去。
- **狀態**：`m_ok` 是否解成功、`m_src` 由哪顆解出、`m_info` 迭代數（CL2）或 layer 數（min-sum）。解失敗的 frame 仍會輸出，`m_ok=0`。
- **`s_dir`**：已知很差的 page 可跳過 CL2。
- **`ab_v`／`ab_tag`**：取消單一 frame，不影響其他引擎；兩週期後由 `ab_hit` 回報是否成功。frame 正搬往 min-sum 或已開始輸出時不能取消，會照常輸出。
- **設定暫存器**：CL2 表、門檻、kick、最大迭代、min-sum 上限。reset 後是 E12 新表。只能在 `idle=1` 時改。

`m_ok=1` 只代表 parity check 全部成立，**不能取代 CRC**；CRC 要放在 64 bytes 裡，由外部電路做。

## Reset

`rst_n` 非同步拉低、同步釋放；核心用同步 reset。

- 再短的 `rst_n` 脈衝也會讓內部 reset 至少兩週期；`rst_n` 一拉低，valid／ready 立刻變 0（時脈停止時也是）。內部狀態要有時脈才會清除。
- CL2 原本需要兩週期 reset，現在一週期即可；abort 就是靠這點，一週期後下一個 frame 馬上能載入。
- 資料暫存器不 reset，只 reset 控制與 valid。測試都從隨機初值開始。

## 驗證

`scripts/regress.sh BUILD` 重跑全部（Verilator 5）；清單在 `tb/regress.txt`，結果在 `results/regression.txt`。每個輸出 frame 都和參考模型逐 bit 比對，包含狀態與來源。

| 項目 | 結果 |
|---|---|
| 解碼器（1+1、1+6） | 2,464 frames，0 不符；其中 97 個由 min-sum 處理，含 10 個解失敗 |
| 途中 reset／abort | 33 次 reset、108 次成功 abort，之後的 frame 全部正確 |
| encoder | 900 frames、99 次 reset，全部滿足 H，資料不變 |

負向對照都有抓到：拿掉 CL2 的 reset 修正、固定 min-sum 的讀出旋轉。

沒有測：閘級網表、多時脈、同一 tag 同時有兩個 frame。

## 吞吐量

滿載，單位為每 frame 週期數。「系統模型」由先前的 GB/s 以 937 MHz 換算；GB/s 欄以單一時脈 891 MHz 計算，**該時脈在新 RTL 上未驗證**。

| RBER | 1+1 實測 | 系統模型 | GB/s | 1+6 實測 | 系統模型 | GB/s |
|---|---|---|---|---|---|---|
| 0.2% | 79.9 | 76.8 | 46 | 13.8 | 12.9 | 265 |
| 0.4% | 104.4 | 103.7 | 35 | 17.9 | 17.1 | 203 |
| 0.6% | 150.8 | 153.6 | 24 | 26.1 | 25.4 | 140 |
| 0.8% | 281 | — | 13 | 47 | — | 78 |

0.8% 只有 120–150 frames，其中各 2 個進 min-sum，僅供參考。

**一條 2,048-bit 匯流排每 frame 要 19 週期，937 MHz 時上限約 202 GB/s。** 系統模型沒有算進這個限制，所以 1+6 必須用兩條，這裡就是 `NC=2`。

**Encoder**：每 frame 150＋256/R＋2 週期。`R=1` 是 408 週期，900 MHz 時約 9 GB/s；預設 `R=2` 是 280 週期，若能到 900 MHz 約 13 GB/s，但時序較緊（見下）。寫入頻寬不夠時要放多顆。

## 面積（只有綜合的 cell 面積，ASAP7，沒有 P&R 與時脈樹）

| 項目 | mm² |
|---|---|
| encoder R=1／R=2 | 0.021／0.031 |
| 整合層 1+1／1+6（不含核心） | 0.008／0.017 |
| CL2 讀出，每顆 | 0.013（64 個 slice 的差額） |
| min-sum 讀出 | 0.004，另有 4 個 256-bit 旋轉器未計 |

不含連線的邏輯延遲：encoder R=1 748 ps、R=2 949 ps、整合層 1+1 864 ps、1+6 977 ps。**1+6 的整合層幾乎用完 891 MHz 的週期（1,122 ps），加上連線後很可能要再切一級 pipeline。**

原始數字在 `results/synth_area.txt`；3 個非同步 reset flop 以一般 flop 估計。

## 還沒做

CRC、匯流排轉接（AXI 等）、DFT、低功耗控制、新 RTL 的 P&R 與能耗。
