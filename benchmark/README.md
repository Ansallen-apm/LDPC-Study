# Benchmark v1

所有候選碼與解碼器都跑同一組測試。**通道是合成模型，不代表任何真實元件。** 參數定義見 [`../dse/README.md`](../dse/README.md)。

## 測試組

| 組別 | 通道 | RBER | 用途 |
|---|---|---|---|
| `low` | BSC | 0.2%、0.4% | 平均與 p99.9 迭代次數（省電、延遲） |
| `hard` | BSC | 0.50–0.85% | 一次硬讀取的 waterfall |
| `soft` | TLC MSB/CSB/LSB、QLC b0/b3，3-read，Student-t ν=10 | 1.1–1.55% | 軟讀取 waterfall；主要指標為 MI |
| `mismatch` | 保存偏移 0.30，3-read | 由偏移決定 | 分開看舊讀壓（`stale`）、只修 LLR（`llrfix`）、重新校正讀壓（`recal`） |
| `floor` | BSC 0.5%，另加 TLC MSB、QLC b0 3-read | – | **必做，但不在 `run.py` 內**，見下方 |

`mismatch` 仍使用高斯電壓分布，只能看同一頁三種策略的相對差異。

## Floor 檢查（每個候選必做）

改變碼、振幅、縮放、位寬或迭代數，都要重做：

1. 用 E3 工具重建 trapping set 清單與權重，跑兩個 seed 的 IS。
2. BSC 0.5% 直接模擬至少 3e7 frames，與 IS 比較。
3. 收集直接模擬的失敗，回報清單漏掉的比例。
4. 最大權重占比 ≤10%，兩個 seed 的 95% CI 重疊。未達成就標為不可用。

**IS 只涵蓋清單內的集合，不能單獨用來宣告達標。** FER 3.3e-11 的驗證需約 9.2e10 frames 零錯誤（95%），要靠 FPGA。

## 過關條件（預設值，可在 DSE 調整）

| 項目 | 條件 |
|---|---|
| Waterfall | FER 1e-2 對應的 RBER，比 C4／振幅 7 最多低 2% |
| Floor | FER 1e-8 以上看不到 floor，並註明直接模擬到達哪裡 |
| 迭代 | RBER 0.4% 的平均與 p99.9 迭代都要報 |
| Undetected error | 任何一次都要單獨回報 |

## 規則

- 使用隨機碼字。調參用 seed 7；報告預設用 seed 1001。
- 每點跑到 100 個錯誤或 frames 上限，附 Clopper-Pearson 95% CI。少於 30 個錯誤標為 `indicative`。
- `rber_at_fer1e-2` 與 `mi_at_fer1e-2` 為對數線性內插，兩側各需至少 10 個錯誤；夾不住時輸出 `not bracketed`，不外插。它們沒有附 CI，差異小於約 1% 時要另做配對比較。
- 碼率不同時不能直接比 RBER，須同時考慮碼率。

## 執行

```bash
python3 ../sim/channels.py && python3 ../sim/channels_measured_tail.py && python3 mkchannels.py   # 產生通道檔
python3 run.py --code ../sim/codes/C4.txt --amp 5 --out amp5.csv
```

`u8` 解碼器（E4 建議）：`--qm 8 --extra="--llrmax 7 --thr 1,3,4,5,6,7,11 --rec 0,1,2,3,3,4,5,8" --id C4-u8`。`--qm 8` 只是讓共用模擬器不要提早截斷，實際 message 仍為 4 bits。

碼、位寬、振幅、縮放、迭代數、讀取頁面與模擬器程式都是選項，輸出為 DSE 格式。`--sim` 可換成介面相容的其他解碼器。

`baseline/` 為 C4 與 C4-orth 在振幅 7 的結果。**這個設定有已知的高 floor，只當比較基準，不是建議設定。**
