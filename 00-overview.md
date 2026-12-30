# LDPC 解碼硬體研究：總覽

日期：2026-12-30｜[進度總結](STATUS.md)｜狀態：E1–E15 完成；整合層與 encoder 的 [RTL](rtl/README.md) 模擬通過、未做 P&R；FPGA 測試系統等實體板子；`u8` 的 floor 驗證到約 1e-8；單元已繞線，頂層只有 global routing｜細節見 `experiments/`、`papers/`、`research/`

## 1. 目前的答案

**第二輪找到明確的領先方案：CL2 bit-flipping 第一級，加上改良的 4-bit min-sum（`u8`）。最大的未知數仍是 error floor 能否到 3.3e-11。**

1. **解碼器改用 `u8`，取代原基準。** 位寬不變，只把 check node 輸出改成非均勻表。可容忍 RBER 高約 2%，且直接模擬沒有再看到 floor。
2. **原基準（振幅 7、×12/16）不能用，換碼也救不了。** 硬讀取 RBER 0.5% 的 FER 約 1e-6；同規格下重新搜尋碼只改善約三分之一。
3. **`u8` 尚未證明達標。** BSC 0.55% 直接模擬零失敗：C4 0/2.98e8（FER 95% 上限 1.005e-8），C4-orth 0/1.53e8（1.96e-8），見 `results/u8_floor_recheck.csv`。1e-8 判準嚴格說仍未通過（C4 差約 0.5% frames）；3.3e-11 要靠 FPGA；測試系統已備妥（[E10](experiments/e10-fpga-floor/REPORT.md)），VU9P 級的板子跑 P20 主判定點估計約 22 小時（150 MHz 為假設，未做 P&R）。
4. **能耗上 CL2 第一級值得採用。** E9b 把同樣的省電做法也用在 min-sum 後，對最省電的 min-sum（C4-orth、每層 4 cycles）每 frame 估計省 85–89%（A/B 0.135／0.110／0.147，RBER 0.2／0.4／0.6%）；不利假設全部疊加仍省 66–73%。先前的 91–94% 偏向 CL2，已被取代。
5. **正交分層的 C4-orth 沒有可測的 waterfall 損失**，但吞吐量優勢比預期小，舊解碼器的 floor 也較高。
6. **選型：省電與吞吐量都用 P20（碼率 0.867）**，見 [E9c](experiments/e9c-selection/REPORT.md)。比 C4 多 2.7% cells，可容忍 RBER 高約 32%（硬讀取）與 27%（3 次讀取）。省電：1 顆 min-sum＋1 顆 CL2，0.46 mm²、0.4% 時 40 GB/s、0.37 pJ/bit [模型]。吞吐量：1＋6 顆，1.34 mm²、241 GB/s [模型]。spare 放不下就用 C4-orth。**面積、時脈與吞吐量設定已被第 11 點取代。**
7. **軟讀取規格應以可用資訊量（MI）為主。** 各頁的 RBER 門檻為 1.45–1.51%，MI 門檻都在 0.927–0.928。
8. **P20 在 QLC 的好處與 TLC 相同**：可容忍 RBER 比 C4-orth 高 32%（硬讀取）與 26–28%（3 次讀取），見 [E12](experiments/e12-p20-cl2-qlc/REPORT.md)。
   QLC 的主要問題是讀壓沒有跟上保存偏移，只修 LLR 幾乎沒有幫助，要重新校正讀壓。
   硬讀取可用到約 0.95%，3 次讀取到約 1.8–2.0%；文獻中 232 層 QLC 的原始資料在 200 P/E 以上為 0.9–5%，有一部分會解不開（同一來源換 data pattern 後多半低得多，讀壓策略未載）。
9. **P20 專用的 CL2 查表只改善高 RBER。** 0.8% 的 CL2 失敗率 15.5%→2.3%，省電設定由 12.0→14.4 GB/s、2.52→1.23 pJ/bit [模型]；0.6% 以下沒有好處（0.6% 迭代多約 0.1–0.2%）。
   迭代次數的判準未過，所以不算全部通過；整合者仍建議採用，因為只換表的內容、代價很小。
10. **佈局繞線後（[E11](experiments/e11-pnr/REPORT.md)）：省電架構成立，吞吐量設定要換，1 GHz 還沒達成。**
    - 每層 1 cycle 的 `p4` 繞不下：1.19 mm² 至少 43% 溢出，與 router 無關。吞吐量改用修正後的 `p4f4`＋6×`bp8`。
    - CL2 約 845 MHz；min-sum 648 MHz（含提早停止），只看資料路徑 982 MHz。皆為頂層 global routing 的估計。
    - 省電（1＋1 顆）：0.94–0.98 mm²，0.2／0.4／0.6% 為 45／34／23 GB/s、0.28／0.34／0.49 pJ/bit。吞吐量（1＋6 顆）：2.3–2.5 mm²、272／204／137 GB/s [模型]。
    - 0.8% 時，吞吐量設定用舊 CL2 表只有 36–50 GB/s，換 E12 新表為 72 GB/s、1.15 pJ/bit [模型]，所以新表對這個設定很重要。
    - 能耗比仍成立：A/B 為 0.11／0.09／0.09。
    - 前提：min-sum 載入匯流排每個變數只繞 1 bit（限硬讀取，RTL 未改）；macro 上方的 M4／M5 可用。`bp8` 的 0.272 mm² 很勉強，建議以 0.313 mm² 計。
11. **實體設計的定案數字（[E15](experiments/e15-route/REPORT.md)，每一段線都實際繞過）：CL2 用 `bp8d`，min-sum 用 `p4f4d`。兩顆都沒有通過 950 MHz 的收斂標準；取代第 10 點的時脈、面積與能耗，也取代 E14 的時脈。**
    - `bp8d`：**937 MHz**（差 14 ps），hold、slew、可繞性都過；導線 RC 加 10% 為 886 MHz；每次迭代 1.77 nJ（上限 1.749，未過），含控制邏輯 1.91；0.317 mm²。
    - `p4f4d`：**891 MHz，但還不能簽核**：剩 92 個 slew、3 個電容違規，較嚴條件下繞線溢出 0.42%。違規路徑的時序是外插值。56.8 nJ，含控制 57.8；0.655 mm²。中央控制區太擠，要改 floorplan。
    - 省電（1＋1 顆）：0.97 mm²，0.2／0.4／0.6% 為 50／37／25 GB/s、0.31／0.38／0.56 pJ/bit。吞吐量（1＋6 顆）：2.56 mm²、298／224／151 GB/s；0.8% 為 47（舊表）／80（新表）GB/s，新表 1.24 pJ/bit [模型，使用尚未簽核的 891 MHz，不含控制能量；含控制再加約 5–6%]。
    - **E14 的 1013／964 MHz 作廢**：repeater 不在繞線路徑上，成品逐段重繞後溢出 4–10%，`bp8d` 約 710–730 MHz，`p4f4d` 更低（載入資料線嚴重違規）。
    - E13 的 `bp8c` 不要用：漏看一條路徑，實際只有 710 MHz。
    - 1 bit 載入已在 RTL 完成；3 次讀取的軟載入也有（載入 76 cycles），只驗過功能。

**前提假設（未經你確認）**：4KB、碼率約 0.89、dv=4、TLC/QLC、ASIC。通道皆為合成；只有尾端形狀參考一顆低磨耗 QLC 的實測資料。

### 實驗

| 實驗 | 結論 | 整合者的獨立核對 |
|---|---|---|
| [E1 快速 bit-flipping](experiments/e1-fast-bf/REPORT.md) | 用 CL2 取代 PGDBF | 新 seed 重跑三點，相符 |
| [E2 正交分層碼](experiments/e2-orthogonal-code/REPORT.md) | C4-orth 可用；不應以「64 對 20 cycles」宣稱 3 倍速 | 重算 cycle、rank、分層與 FER，相符 |
| [E3 error floor](experiments/e3-error-floor/REPORT.md) | 工具在短碼上誤差約 ±20%；測到基準解碼器的高 floor | 新 seed 確認高 floor（`results/e3_recheck.csv`） |
| [E4 壓低 floor](experiments/e4-floor-decoder/REPORT.md) | `u8` 有條件通過；備選為振幅 7 失敗後以 `u8` 重試 | 凍結模擬器、新 seed，RBER 0.78%：C4 失敗 187→81，C4-orth 198→87（各 1 萬 frames） |
| [E6 RTL 能耗](experiments/e6-rtl-energy/REPORT.md) | ρ≈0.036，單因子範圍 0.027–0.068，過門檻 | 新 seed 重跑 RTL 對參考模型：CL2 150、min-sum 80 frames，零不一致。**功耗流程未獨立重做** |
| [E7 `u8` 合成](experiments/e7-u8-synth/REPORT.md) | `u8` 每次迭代貴約 5–9%；建議 RTL 為 `ms_u8h`，單元級達 1 GHz（餘裕 210 ps，不含單元間導線） | 新 seed 三點 70 frames（含 8 個失敗）對參考模型零不一致，與凍結模擬器同失敗數（`results/e7_e8_recheck.csv`）。**合成與功耗未獨立重做** |
| [E8 CL2 初始 syndrome](experiments/e8-cl2-init/REPORT.md) | `bf_d`：初始 pass 12.75→5.92 nJ，解碼能耗也約減半，面積 −2.5%。導線減半或設為 0 時不到減半 | 新 seed 三點 180 frames（含 33 個失敗）零不一致；`C4z` 確為 C4 逐 column 旋轉；能耗分項加總相符；確認能耗用的是修正錯誤後的 RTL。**合成與功耗未獨立重做** |
| [E9a 碼率 DSE](experiments/e9a-dse-code/REPORT.md) | P20 是最好的折衷；0.90 以上沒有合格的碼。舊解碼器的 floor 與 (5,8) 數成正比。`u8` 各碼率沒看到 floor，但上限只有 1e-7 級，**不能說低碼率的 floor 較低** | 凍結模擬器、新 seed：P20 1.036% FER 0.0088、C4 0.783% FER 0.0098（各 6 千 frames）；重算 P20／P22 的 (5,8) 為 483／124、無 6-cycle；外插另寫程式重算相符。floor 長跑未重做 |
| [E9b 硬體 DSE](experiments/e9b-dse-hw/REPORT.md) | min-sum 每次迭代 95→76→54 nJ；每層 4 cycles 省面積 40–44%。D=3 未達 1 GHz；8-column CL2 未通過「效能不變」（損失 1.2% RBER）。建議設定用 P20 碼 | 重新編譯 `p4`、`p4f4`、`o4f4`、`bp8`，新 seed 共 420 frames（36 個失敗）零不一致，min-sum 失敗數與凍結模擬器相同（`results/e9_recheck.csv`）；抽核系統表算式。**合成與功耗未獨立重做** |
| [E10 FPGA floor 量測](experiments/e10-fpga-floor/REPORT.md) | 測試系統 RTL 與軟體模型 0 mismatch；每個 F=4 core 約 247k LUT（不合併時 293k）。VU9P 放 3 個 core，四個測試點約 2.5 天 [估]。**沒有上板，沒有新的 floor 數據** | 另寫 Python 產生器與解碼器，新 seed 比對 RTL 800 frames（177 個失敗）零不一致；FER 與凍結模擬器合併 50 萬 frames 相符；487 個失敗全部重播成功；時間與判定門檻重算相符。亂數統計曾有兩項異常，追查後新 seed 通過（`results/e10_recheck.csv`）。**合成未獨立重做** |
| [E11 佈局繞線](experiments/e11-pnr/REPORT.md) | 1 GHz 未過；`p4` 與原切法 `p4f4` 不可繞；修正後 `p4f4q` 0.663 mm²、58.1 nJ/次；`bp8` 0.272 mm²、1.59 nJ/次 | 另寫 router 與切線下界：負面結論成立，`p4f4q` 達 0 溢出；`bp8` 0.272 mm² 在較嚴條件下不可繞，0.313 mm² 可以。RTL 新 seed 42 frames 零不一致，gate-level 與負控制各一（`results/e11_recheck.csv`）。**時序、功耗、floorplan 未重做** |
| [E15 依繞線結果收斂](experiments/e15-route/REPORT.md) | 兩顆 4 次內都未收斂：`bp8d` 937 MHz（只差時脈，另能耗超標 1%）；`p4f4d` 891 MHz（另有 slew／電容違規與溢出） | 自寫 STA 腳本在宣稱週期下重現；成品逐段用自寫 router 重繞；新 seed 1,460 frames（含 100 個失敗）零不一致；系統表重跑相同（`results/e15_recheck.csv`）。**能耗未重做；寄生參數沿用實驗自己的繞線結果** |
| [E14 時序餘裕](experiments/e14-margin/REPORT.md) | 4 次內兩顆都未收斂；加跑後 `bp8d` 在擺放估計下收斂、`p4f4d` 的 hold 未過。**E15 發現成品其實繞不下，時脈作廢** | 自寫腳本重讀時序與 slew，相符；`bp8d` 新 seed 1,350 frames 零不一致（`results/e14_recheck.csv`）。**能耗與繞線長度計時未重做** |
| [E13 RTL 補完與時序](experiments/e13-close/REPORT.md) | `bp8c` 0.317 mm²、2.00 nJ/次（能量未過）；`p4f4c` 0.655 mm²、51.8 nJ/次。兩者 overflow 皆 ≤0.1% | 擺放後頂層 netlist 以新 seed 跑 1,405 frames 零不一致；自寫 router 相符；系統表重跑相同。**時脈由 975／970 下修為 710／944 MHz**（710 由 E14 找出，複核當時漏掉）（`results/e13_recheck.csv`）。**能耗與單元繞線未重做** |
| [E12 P20 的 CL2 表與 QLC](experiments/e12-p20-cl2-qlc/REPORT.md) | 新表 0.7% 以上全面較好，0.2–0.6% 沒有改善（判準 A1 未過）。QLC 增益與 TLC 一致。另發現 E1 調參程式的亂數種法有錯：影響以前怎麼挑表，不影響評估數字 | 另寫 CL2、`u8` 與 QLC 通道程式，新 seed：CL2 六點、`u8` 七點都相符，負控制有效（`results/e12_recheck.csv`）。**系統模型與 1e-4 的點未重做** |
| [E5 碼搜尋](experiments/e5-code-search/REPORT.md) | **10 倍目標未達成**：最好的同規格碼只把舊解碼器的 floor 降到約 0.66 倍 [IS]；改用 `u8` 後新碼沒有已證明的價值。維持 C4／C4-orth | 另寫程式重算五個碼的 (5,8) 總數，完全相同（`results/count58.py`）；floor 與 waterfall 未重跑 |

**IS 的限制**
- E3 校準未完全符合事前判準：8 個點有 1 個（BSC 0.30%）信賴區間未重疊。
- E4 發現 C4-orth 在 0.55% 的 IS 比直接模擬低約 1.8 倍，原因未明。
- `u8` 的失敗大多不在清單內，**它的 IS 值（約 4e-13）不是 floor 估計**。
- 因此 IS 可用來排序與找原因，不可單獨用來宣告達標。

### 架構怎麼選

| 目標 | 選擇 | 依據與條件 |
|---|---|---|
| 省電，RBER ≤0.6% | A：CL2＋`u8` min-sum | A/B 每 frame 能耗 0.110–0.147；不利假設全疊加 0.27–0.34（E9b）；繞線後對同一 min-sum 為 0.09–0.11（E11） |
| 吞吐量 | A：1 顆 min-sum 供多顆 CL2 共用（E15：P20、`p4f4d`＋6×`bp8d`，0.4% 模型值 224 GB/s、2.56 mm²） | 同面積下約為單用 min-sum 的 4–6 倍（E11 數字：89 對 14–21 GB/s/mm²）[模型]；未計緩衝與 I/O 頻寬。0.8% 時須用 E12 新表 |
| RBER ≥0.7% 的頁 | 碼率 0.89 直接進 min-sum；P20 仍先走 CL2 | P20 在 0.8% 的 CL2 失敗率為 15.5%（舊表）、2.3%（E12 新表）[測]；約 0.95% 以上略過 CL2 |

參考 RTL：min-sum 用 E7 `ms_u8h`，CL2 用 E8 `bf_d`（encoder 與 min-sum 要用重新標號的 `experiments/e8-cl2-init/codes/C4z.txt`，碼本身相同）。

E11 的單元已做 detailed routing，頂層只做 global routing；上表 E9b 的數字仍以導線模型計算。

### 已被推翻或修正的說法

| 原說法 | 現在 |
|---|---|
| 振幅 7、×12/16 可凍結為基準 | 不行，floor 約 1e-6；改用 `u8` |
| 振幅降為 5 可解決 floor | 不可用於 3 次讀取，RBER 損失超過 4% |
| CL2 能耗約為 min-sum 的 0.18–0.21 | 只數位元數；計入實際切換率後約 0.036 |
| ρ≈0.036、A/B 0.13–0.17、min-sum 約 860 MHz（E6） | 換成 `u8h`＋`bf_d` 後 ρ≈0.019–0.021、A/B 0.062–0.090；公平比較後（E9b）A/B 0.110–0.147；860 MHz 是 parity 寫法造成 |
| CL2 不讀 channel bit、每 bit 只存 2 bits（E1） | 需要第三個 bit（是否與 channel 相同）；總儲存量不變 |
| 3-bit min-sum 是候選預設 | E4 重新調參後仍損失約 6%，降為省面積選項 |
| 3 次讀取可容忍 RBER 約 1.63% | 只適用於高斯通道；接近實測的尾端（t，ν=10）約 1.45–1.5% |
| BF 收斂太慢，A 優勢大減（§3） | 只適用於 PGDBF；CL2 在 0.4% 平均 4.6 次 |
| 有害的 (5,8) 為 1,830（C4）與 2,154（C4-orth）個 orbit（E3） | 那只是無雜訊時會卡住的子集；全部 4,727 與 6,063 個都有害，總數決定舊解碼器的 floor |
| 吞吐量設定用 `p4`＋6×`bp8`、1.34 mm²；單元達 1 GHz（E9b、E9c） | `p4` 繞不下；floorplan 面積約為標準元件的 2 倍；長導線使時脈降到 648–856 MHz（E11） |
| C4-orth 尚不存在 | 已完成，見 `sim/codes/C4-orth.txt` |
| Momentum 無增益 | 未定論；文獻的 dv=4 設定我們沒測過 |

**碼率是下一個值得探索的方向（舊解碼器）**：碼率 0.890→0.867 時 (5,8) 由 3,169 降到 444，推算 floor 約降為 C4 的 1/11。這只由結構推算，沒有模擬；`u8` 下是否成立未知。

### 下一步

1. **用 FPGA 延長 `u8` 的 floor 驗證**：CPU 已跑到 C4 2.98e8、C4-orth 1.53e8 frames，零失敗；證明 3.3e-11 約需 9.2e10 frames。收集失敗樣本後重建 trapping set 清單。
2. **找出 `u8` 的主導失敗結構**，之後才值得再搜尋碼；(5,8) 數量可能不再是正確的目標。
3. **DSE（E9，完成）**：選型見 [E9c](experiments/e9c-selection/REPORT.md)；參數空間與格式見 [`dse/`](dse/README.md)，評分用 [benchmark v1](benchmark/README.md)。
4. **FPGA 驗證**：3.3e-11 需約 9.2e10 frames 零錯誤。RTL、主機程式與步驟已備妥，等板子與 Vivado，見 [HANDOFF](experiments/e10-fpga-floor/HANDOFF.md)。

> §2 之後保留探索階段的內容，供追溯。與本節衝突時，以本節為準。

## 2. 證據強度

| 等級 | 內容 | 可以拿來做什麼 |
|---|---|---|
| 較強 | 理論極限計算；三套獨立模擬器相符的關鍵點；實際跑過的開源專案 | 決定研究方向 |
| 中等 | 單一模擬器的結果、硬體週期模型 | 排實驗優先順序 |
| 弱 | `research/` 中的論文、廠商與專利數據多來自搜尋摘要；已取得全文並核對的項目見 `papers/verification.md` | 未核對者只當線索，不可寫進規格 |

### 交叉驗證

用整合者另外寫的模擬器（隨機碼字、另一組碼）重測演算法報告的 4KB 數值。預期 FER 約 1e-2：

| 解碼器 | 讀取 | RBER | 實測 FER | 錯誤 frame 數 |
|---|---|---|---|---|
| NMS 4-bit | 1 次 | 0.763% | 0.79e-2 | 192 |
| NMS 4-bit | 3 次 | 1.63% | 1.18e-2 | 143 |
| PGDBF | 1 次 | 0.562% | 0.90e-2 | 109 |
| SPA 浮點 | 1 次 | 0.83% | 0.88e-2 | 53 |

- 前三項與報告相符。SPA 硬讀取是新增的點，沒有報告值可比。
- 碼設計報告的第三套模擬器在 RBER 0.75% 也得到約 1.1e-2。C4 改用較大的 LLR 振幅（7）重測為 3.6e-3，可見**振幅設定會明顯影響結果，比較前必須凍結**。
- 硬讀取只達到有限碼長極限的約 57%，先前懷疑是參數沒調好。浮點 SPA 也只到約 0.83%，因此**差距主要來自這類碼搭配迭代解碼，不是 4-bit 量化**。

資料：`results/crosscheck.csv`。

## 3. 修正硬體報告的架構結論

迭代次數為實測，吞吐量套用硬體報告的公式，假設 1 GHz、未合成。BF 每週期處理 4 個 block column；MS 每週期一層，H 為正交分層。

| RBER | PGDBF 平均迭代 | MS 平均迭代 | BF 吞吐量 | MS 吞吐量 | PGDBF 失敗率（上限 100 次） |
|---|---|---|---|---|---|
| 0.2% | 5.8 | 2.0 | 152 Gb/s | 481 Gb/s | 0/20000 |
| 0.4% | 13.4 | 2.9 | 67 Gb/s | 354 Gb/s | 0/20000 |
| 0.5% | 21.6 | 未測 | 42 Gb/s | – | 1e-4 |
| 0.55% | 30.3 | 未測 | 30 Gb/s | – | 4e-3 |
| 0.6% | 46.2 | 4.1 | 20 Gb/s | 260 Gb/s | 5e-2 |

- 兩者平行度不同，**不是同面積比較**，不能直接說 MS 較快。
- 能確定的是：RBER 0.4% 時 PGDBF 的迭代次數是 MS 的 4.6 倍。BF 每次迭代的能耗要低於 MS 的約 1/4.6，才會真的省電。
- 若 BF 上限設為 20 次，RBER 0.4% 就有 2.6% 的 frame 需要升級。
- **限制**：PGDBF 每輪只翻轉能量最高的位元，收斂本來就慢。多門檻、column-layered 或 two-bit GDBF 可能快得多，但尚未測試。

## 4. 跨報告的衝突與處理

| 衝突 | 查核結果 | 處理 |
|---|---|---|
| 硬體要正交分層，碼設計刻意避免固定分組 | C4 的 120 對 layer **沒有一對不重疊**；C4b 也一樣 | 獨立成 WS1「碼與硬體共同設計」 |
| BF 平均 4 次迭代的假設 | 不成立（§3） | A、B 架構並列 |
| 前沿報告的 BF 採用標準：差距 ≤10–15% | 目前 PGDBF 比 MS 低約 26% | 依此標準 PGDBF 不合格；標準是否合理須由團隊決定 |
| AWGN 上 dv=4 最佳，硬讀取 BF 則 dv=5 較佳 | 兩者不矛盾，取決於主要工作模式 | 主力 dv=4，保留 dv=5 對照 |
| TLC benchmark 只掃到平均 RBER 1.2% | 3 次讀取的 waterfall 在約 1.6%，掃不到 | 延伸到 2.0%（§6） |
| 硬讀取 benchmark 掃到 1.2% | 0.9% 以上幾乎必然失敗 | 0.4–0.85% 加密 |

## 5. 候選清單

### 演算法（4KB、dv=4、碼率約 0.89，FER 1e-2）

| 順位 | 演算法 | 用途 | 可容忍 RBER | 狀態 |
|---|---|---|---|---|
| 1 | Layered NMS，4-bit message、6-bit posterior | 所有層級的基準 | 硬 0.76%／軟 1.63% | 已交叉驗證 |
| 2 | RCQ 類 3-bit layered MS | 減少繞線（不太省記憶體） | 軟 1.58% | 單一模擬器 |
| 3 | 快速收斂 BF（two-bit GDBF、column-layered、多門檻） | 低功耗第一級 | **未測** | 最需要補的缺口 |
| 4 | PGDBF | BF 對照組 | 硬 0.56%／軟 1.18% | 硬讀取已交叉驗證 |
| 5 | FAID、訓練過的靜態權重 | 改善 floor | 未測 | 等 floor 工具 |

暫緩：SCMS 與 momentum（測試中無明顯增益）、single-minimum MS（約損失 0.22 dB 且對參數敏感）、informed dynamic scheduling、polar、非二元 LDPC、全域 OSD/GRAND。

### 架構

| 候選 | 內容 | 勝出條件 | 主要風險 |
|---|---|---|---|
| A | BF 第一級＋小型 layered MS | 找到收斂夠快的 BF，且多數 frame 處於低 RBER | 高 RBER 時吞吐量驟降；已有相關專利 |
| B | 單一 layered MS，可切換量化精度 | 正交分層的碼 floor 夠低，且低 RBER 功耗可壓低 | 繞線與面積 |
| C | Column-layered | A、B 都遇到瓶頸 | 公開實例少，floor 不明 |

### 碼

主力 C4（16×146，Z=256）與 C4b（8×73，Z=512），皆已由兩套程式確認 girth 8、滿秩。另需新增一組**正交分層的 C4-orth**，目前尚不存在。

## 6. Benchmark v0 草案

| 組別 | 內容 | 相對原報告的調整 |
|---|---|---|
| T0 正確性 | 轉移機率、LLR；§2 的四個點 | 新增四個回歸點 |
| B1 硬讀取 | BSC，RBER 0.2–0.9% | 0.4–0.85% 每 0.025% 一點 |
| B2/B3 軟讀取 | AWGN，3 次與 7 次讀取 | 1.2–2.0% 加密 |
| B4 TLC | 8 階電壓模型、三種 page 分開報 | 平均 RBER 延伸到 2.0% |
| B5 失配 | 保存偏移、讀取偏移、LLR 不匹配 | 重新校正與解碼器分開計分 |
| B6 缺陷 | 壞 column、burst、群聚錯誤 | 不變 |

**規則**
- 比較解碼器時使用相同雜訊 seed；一般點至少 100 個錯誤 frame，並附 95% 信賴區間。
- 使用隨機碼字。全零碼字會讓「0 視為正號」的解碼器虛假變好，演算法代理就踩過這個問題。
- 每個結果都報 RBER@FER（1e-3、1e-6）、平均與 p99.9 迭代次數、記憶體 bits、每 info bit 的 edge 運算量。
- 碼率不同時，同時報與理論極限的差距。

**重要門檻**（完整版見 `research/05` §8.5）
- 工具通過校準前，不引用任何 importance sampling 結果。
- FER 1e-8 以上不得出現 floor。
- UBER 1e-15 的 4KB 驗證需約 9.2e10 frames 零錯誤，40 Gb/s FPGA 約 1 天。
- 模型沒有真實 NAND 校準前，**結果不能換算成特定元件的壽命**。

## 7. 開源採用建議

| 用途 | 選擇 | 注意 |
|---|---|---|
| 浮點對照 | AFF3CT（MIT） | layered NMS 不支援 8-bit；3–5 bit message 需自己的模型 |
| 矩陣檢查 | ldpc-toolbox（MIT/Apache-2.0） | 無法模擬 CCSDS C2 的 BER |
| RTL 功能對照 | dshekhalev/FEC（MIT） | 約 79 Mb/s，未合成；只適合功能核對 |
| 自行開發 | bit-true 模擬器、4KB 高碼率 layered RTL | 沒找到授權寬鬆的現成品 |

GPL-3.0 與沒有授權檔的專案，未經法務確認前不要複製程式碼。

## 8. 平行工作分解

| 工作線 | 產出 | 可立即開始 | 繼續／淘汰條件 |
|---|---|---|---|
| **WS0 Benchmark 與模擬器** | 凍結的 benchmark v1、bit-true 模擬器 | 是 | 與 AFF3CT 浮點結果的信賴區間重疊 |
| **WS1 碼與硬體共同設計** | C4-orth 及停頓週期比較 | 是 | girth 8 且 waterfall 損失 ≤2% 則採用 |
| **WS2 第一級解碼器** | 快速 BF 對 MS 的比較 | 是，用 C4 | 每 info bit 能耗代理值 ≤MS 的一半才保留架構 A |
| **WS3 軟讀取策略** | 讀取順序、LLR 表、升級規則 | 是，理論部分 | 與「固定順序重試」比較成功時間 |
| **WS4 Error floor** | trapping set 清單、importance sampling、FPGA 計畫 | 是，用短碼 F1 開發 | 短碼上與直接模擬相符 |
| **WS5 硬體模型與 RTL** | 面積、功耗、吞吐量模型，再做 RTL | 模型可以；RTL 等 WS1、WS2 | A、B 使用相同 RBER 與製程比較 |
| **WS6 長碼與系統級** | 4KB＋16KB、LDPC＋XOR、QLC 跨頁 | 是，先做計算 | 扣除碼率損失後增益 <5% 就停 |

```
WS0 ─┬─> WS2 ─┐
     ├─> WS3  ├─> WS5 RTL ─> FPGA 驗證
WS1 ─┴────────┤               ▲
WS4 ──────────┴───────────────┘
WS6：獨立計算，過關才併入
```

表中的門檻都是建議值，不是業界標準。

**最先做的三個實驗**
1. 快速收斂 BF 在 RBER 0.2–0.6% 的迭代次數與失敗率，決定 A 或 B。
2. 能否做出正交分層且 girth 8 的 4KB 碼，決定 B 的吞吐量是否成立。
3. 在短碼上校準 importance sampling，決定能否談論 error floor。

## 9. 需要你決定或提供

| 項目 | 影響 |
|---|---|
| Codeword 大小與 parity 上限 | 碼與所有排名 |
| TLC、QLC 的優先順序與目標 RBER | A/B 架構選擇 |
| 目標吞吐量、功耗、製程 | WS5 |
| 是否有 NAND 特性量測資料 | benchmark 能否對應真實元件 |
| 論文 PDF：UP-GDBF（IEEE 9902993）、TTGDBF（IEEE 11644306） | 與 CL2 比較 |
| 專利檢索與開源授權審查 | 架構凍結前必須完成 |

## 10. 檔案

- `research/01`–`06`：六份主題報告（保留代理原文；與本文件衝突時以本文件為準）
- `results/crosscheck.csv`：交叉驗證數據
- `experiments/`：E1–E3 報告、程式與資料
- `papers/`：文獻清單、查核結果、NAND 參考資料
- `sim/ldpcsim.cpp`：共用模擬器；缺陷與 RCQ 功能尚未驗證，`clbf` 收斂太慢，請改用 E1 的 `fastbf`
- `sim/codes/C4.txt`、`C4b.txt`：由附錄抽出並重新檢查的碼
- `sim/agent-prototypes/`：代理的原型程式，僅供參考
