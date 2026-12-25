# E10 上板交接

## 1. 需要你決定或提供
1. **板子**：UltraScale+，建議 ≥274k LUT（可用元件見 REPORT §4）。沒有板子時可租雲端 FPGA，但費用與 shell 佔用沒有評估。
2. **一個時脈**：全部邏輯同一個時脈。由板子的 oscillator 經 MMCM 產生，先用 150 MHz，timing 有餘裕再加。需要自己寫 board top（MMCM、同步 reset、腳位）與 XDC；repo 內沒有。
3. **控制介面**：UART（`e10_top_uart`，任何板子）或 AXI4-Lite（`e10_top_axil`，Zynq PS 或 JTAG-to-AXI）。
4. **合成與 P&R 工具**：Vivado 與元件授權。這裡只做過 yosys 合成，**沒有 P&R，沒有任何 timing 證據**。
5. **測試點與預算**：預設 M1、S1、M2、S2（`PREREG.md`）。只能跑一點時選 M1（P20）；若規格維持碼率 0.89，選 M2。
6. **散熱與電源**：大量翻轉的邏輯，功耗沒有估計。先用 1 個 core 看溫度，再加 core 數。

## 2. 產生 bitstream
```
python3 scripts/gen10.py ../e9b-dse-hw/codes/P20.txt tables/P20.banks tables/P20.cw.hex BUILD --FO 4 --CX 4      # e10_tab.svh 與 rom*.hex
```
- 原始檔：`rtl/e9b_common.sv`、`e9b_ms_units.sv`、`e10_gen.sv`、`e10_dec.sv`、`e10_core.sv`、`e10_top.sv`；include 路徑加 `BUILD`，`rom*.hex` 要在工具找得到的目錄。
- C4-orth 用 `../../sim/codes/C4-orth.txt` 與 `tables/C4-orth.*`。換碼要重新產生 bitstream。支援的組合：F=2（CX=8）、F=4（CX=4）、F=8（CX=4）。
- Core 數：`NCORE`（≤64）。Core 編號進入 frame index，因此各 core 的 frames 必然不同。同時用兩塊板子時，用 `C0` 錯開編號，或用不同 key。

## 3. Bring-up 檢查表（前一項沒過不要往下）
1. [ ] P&R 後 setup／hold slack ≥0，沒有 unconstrained path；確認 ROM 有初始化（合成 log 有讀到 `rom*.hex`）。
2. [ ] 讀暫存器 0x10＝`0x45313000`＋core 編號，0x11／0x12 與碼相符。
3. [ ] **Golden**：每個 core 跑 1e6 frames（RBER 1.04%，P20），signature 與 `sw/mc` 相同。這一步同時驗證產生器、解碼器與計數器。
4. [ ] 同一段連跑 100 次（約 3 分鐘），signature 全部相同；升到工作溫度後再做一次。
5. [ ] 注入：暫存器 0x0c＝`0x0301`，跑 2560 frames（低 RBER），undetected 應為 10，殘留皆為 1。再設 `0x0002`，失敗數應大增。**做完寫回 0**。
6. [ ] Waterfall：P20 1.00%、1.04% 各 1e7 frames，FER 與 `results/fer_compare.jsonl` 的「硬體規則」相符；失敗紀錄全部用 `sw/replay` 重現。
7. [ ] S1（1e10 frames）得到約 40 個失敗（預測的 1/5–5 倍內），才開始 M1／M2。
8. [ ] 時脈容許度：以工作時脈 +5–10% 跑第 3 項，確認有餘裕。

## 4. 執行
```
g++ -O3 -march=native -std=c++17 -Isw -Itb -pthread -o mc sw/mc.cpp      # 需 AVX-512 VBMI 的主機；replay、fakecore 同樣編譯
python3 sw/host.py --dev serial:/dev/ttyUSB0:115200 --log m1.jsonl --code P20 --rber 0.0075 --frames 9.2e10 --key-seed 20260001 --mc ./mc
./replay ROOT P20 p=0.0075 seed=20260001 < records.txt                    # 每行：frame ok slots residual weight
```
- 每個測試點用不同的 `--key-seed`；腳本會拒絕同一 key 的重複範圍或不同 RBER。預設每 1e10 frames 一段，前後做 golden 檢查。
- 主機端的 log 含每段計數、直方圖與所有失敗紀錄；紀錄已含 replay 需要的全部欄位。

## 5. 暫存器（word 位址；bus 位址＝{core[5:0], reg[9:0]}；AXI byte 位址＝×4）
| 位址 | 內容 |
|---|---|
| 0x00 W | bit0 開始、bit1 capture 將滿時暫停（建議 1）、bit2 軟重置 |
| 0x00 R | bit0 執行中、bit1 暫停設定、bit3 目前暫停、[31:16] 待讀紀錄數 |
| 0x01–04 | 128-bit key |
| 0x05–06、0x07–08 | 起始 index（41 bits）、frames 數（41 bits） |
| 0x09、0x0a | soft 門檻 TWC、TWE（hard read 填 0） |
| 0x0b | {maxit[23:16], 弱 LLR[12:8], 強 LLR[4:0]}，預設 20、2、7 |
| 0x0c | 注入：[0] 翻參考位元（index[7:0]＝[15:8] 的 frames）、[1] 卡住一個 sign |
| 0x0d | 成功但 layers 數超過此值也記錄（0xffff＝關） |
| 0x0e W、0x0f W | 取出下一筆紀錄、把 64-bit 計數器複製到 shadow |
| 0x10–12 R | ID、{NL,NS,F,CX}、{N,SEG,CAPW} |
| 0x14–17 R | 目前紀錄：index 低 32、index 高 15、{殘留, 通道錯誤數}、{ok, layers} |
| 0x20–31 R | shadow：frames、detected、detected 殘留 0、undetected、Σlayers、Σw、Σw²、signature、lost（各 lo／hi） |
| 0x40–7f R | 迭代直方圖 32 格（lo／hi，48 bits；第 k 格＝ceil(layers/NS)=k） |
| 0x201–300 W | 間距表 Q[1..256]＝round(2^32·(1−p)^k) |

參數在執行中不可改寫；開始（bit0）會清除計數與紀錄。
