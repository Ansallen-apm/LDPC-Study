# 進度總結（2026-12-27，階段性暫停）

E1–E15 全部完成，沒有實驗在跑，定時工作已停用。剩下的都需要你決定。
細節見 [總覽 §1](00-overview.md)，實驗清單見 [ROADMAP](ROADMAP.md)。

## 1. 目前的答案
**先用省電的 CL2 bit-flipping 解碼，失敗才交給 4-bit min-sum（`u8`），碼用 P20。**

| 項目 | 選擇 | 依據 |
|---|---|---|
| 碼 | P20：4KB、Z=256、dv=4、碼率 0.867 | 比碼率 0.89 的 C4 多 2.7% cells，可容忍 RBER 高約 32%（硬讀取）、27%（3 次讀取）；QLC 相近 |
| 第一級 | CL2（硬體 `bp8d`） | RBER ≤0.6% 時，每 frame 能耗約為單用 min-sum 的 1/10 |
| 第二級 | `u8` layered min-sum（硬體 `p4f4d`） | 原基準的 error floor 約 1e-6，不能用；`u8` 尚未看到 floor |
| 備案 | C4-orth，碼率 0.89 | spare 區放不下 P20 時使用 |

## 2. 硬體現況（E15；ASAP7 7 nm 預測製程、TT 0.7 V，模型值）

| | CL2 `bp8d` | min-sum `p4f4d` |
|---|---|---|
| 時脈（目標 950 MHz） | 937 MHz，差 14 ps | 891 MHz |
| hold | 過 | 過 |
| slew／電容違規 | 0／0 | **92／3** |
| 繞線溢出（≤0.1%） | 過，0.07% | **未過，0.42%** |
| 每次迭代能量 | 1.77 nJ（超標 1%） | 56.8 nJ（過） |
| 面積 | 0.317 mm² | 0.655 mm² |

**兩顆都沒有收斂；min-sum 還不能簽核。**

| 系統設定 | 面積 | RBER 0.2／0.4／0.6% | RBER 0.8%（舊表→新表） |
|---|---|---|---|
| 省電：1 min-sum＋1 CL2 | 0.97 mm² | 50／37／25 GB/s | 11→13 GB/s |
| 吞吐量：1 min-sum＋6 CL2 | 2.56 mm² | 298／224／151 GB/s | 47→80 GB/s |

能耗兩者相同：0.31／0.38／0.56 pJ/bit，含控制電路再加約 5–6%。以上都使用 min-sum 尚未簽核的 891 MHz。

## 3. 還沒證明的事
- **error floor**：目標 FER 約 3.3e-11。P20 只驗證到 1e-7 級；C4 到約 1e-8（2.98e8 frames 零失敗）。要靠 FPGA。
- **真實 NAND**：全部用合成通道，沒有實測資料。
- **簽核**：沒有做頂層詳細繞線、DRC、SI 與其他 corner；製程是學術用的預測模型。
- **能量**：功耗流程自 E6 起都沒有獨立重做。
- **Reset**：已測隨機初值與中途 reset。`bp8d` 的 reset 必須至少 2 週期，1 週期後立刻載入會解錯，RTL 待修（[檢查](results/reset_check/README.md)）。

## 4. 需要你決定
1. **min-sum 怎麼走**：重做 floorplan（建議），或把目標時脈降到約 900 MHz。降時脈消不掉它的違規與溢出。
2. **是否採用 E12 新 CL2 表**（建議採用）：0.8% 時吞吐量 47→80 GB/s，代價是 0.6% 時迭代多約 0.1–0.2%。
3. **省電或吞吐量優先**；目前兩種都保留。
4. **spare 區**能否多放 2.7% cells。
5. **實體 FPGA**（VU9P 級）與 Vivado：主判定點約 22 小時，四點約 2.5 天 [估]。
6. **真實 NAND 資料**。

## 5. 重新開始時
- min-sum floorplan：從 [E15 報告](experiments/e15-route/REPORT.md)開始，最終資料庫在 [`final/`](experiments/e15-route/final/README.md)。單元繞線資料庫、工具與 PDK 不在 repo，容器回收後要重建。
- FPGA：照 [E10 HANDOFF](experiments/e10-fpga-floor/HANDOFF.md)。
- 不可引用的舊數字：E14 的 1013／964 MHz、E13 的 `bp8c` 959／975 MHz，以及標題為 `WIP` 的 commit。
