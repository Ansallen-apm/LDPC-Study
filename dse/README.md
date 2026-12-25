# DSE 參數空間與資料格式

規格尚未定案，因此所有參數都只有**預設值**，之後再做 design space exploration。程式不得把下列參數寫死。

| 參數 | 欄位 | 預設 | 預計探索範圍 |
|---|---|---|---|
| Payload | `payload_bytes` | 4096 | 2048、4096、8192、16384 |
| 碼率 | `rate` | 0.89 | 0.85–0.93 |
| Column weight | `dv` | 4 | 3–5 |
| Lifting size | `Z` | 256 | 64–512 |
| 碼 | `code` | C4、C4-orth | 新碼 |
| 解碼器 | `dec` | nms | nms、cl2、cl2+nms |
| Message／posterior 位寬 | `qm`、`qp` | 4、6 | 3–5、5–8 |
| LLR 振幅 | `amp` | 7 | 3–7 |
| Check node 輸出表 | `lut`（目前寫在 `config_id`／`note`） | `u8`（見 E4） | 均勻縮放、非均勻表 |
| 縮放（分子／16） | `num` | 不適用於 `u8`；舊基準為 12 | 10–15 |
| 最大迭代 | `iters` | 20 | 8–40 |
| 平行度（每 cycle 的 layer 或 column 數） | `par` | 1 layer／4 columns | 依架構 |
| Pipeline 更新延遲（cycles） | `D` | 4 | 1–8 |
| 時脈 | `fclk_mhz` | 1000 | 依合成結果 |
| 製程庫 | `lib` | asap7 | asap7、nangate45 |
| 目標 UBER | `uber` | 1e-15 | 1e-15–1e-17 |

## 結果格式

每個實驗輸出 `dse_rows.csv`，long format，一列一個指標：

`exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note`

- 不適用的欄位留空。`n`＝frames 或樣本數，`errors`＝frame errors。
- `metric`：`fer_mc`、`fer_is`、`rber_at_fer1e-2`、`avg_iters`、`area_um2`、`energy_pj_per_iter`、`cycles_per_iter`、`fmax_mhz`、`ts58_orbits` 等。新名稱要寫在該實驗的 REPORT。
- `evidence`：`measured`（模擬量測）、`is`（importance sampling）、`synth`（合成後）、`modelled`、`assumed`。
