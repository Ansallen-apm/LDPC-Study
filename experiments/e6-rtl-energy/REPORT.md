# E6：CL2 與 layered min-sum 的 RTL 能耗比 ρ

標記：[測] bit/cycle-accurate 模擬量測；[合] 合成＋placement 估計線長＋實際 toggle 的功耗；[模] 模型；[假] 假設。沒有做 P&R。channel 皆為合成的 BSC，不是真實元件。

## 1. 結論

1. **ρ ≈ 0.036**（ASAP7，MS D=4，0.2／0.4／0.6%：0.037／0.036／0.037）[合]。單因子敏感度範圍 **0.027–0.068**。位元數代理值 0.18–0.21 高估約 5 倍。
2. **依 PREREG 判準，三個 RBER 全部通過保守門檻**（≤0.20；0.6% 用較嚴的 0.17）。沒有任何單因子接近門檻。
3. **每 frame 能耗：架構 A 約為 B 的 0.13–0.17 倍**（B 取對它最有利的理想逐層停止）[模，用 E1 平均迭代]。A 的初始 syndrome pass 不可忽略，在 0.2% 占 A 的 55%。
4. **面積**：CL2 是 min-sum 的 **16.6%**（ASAP7）／15.2%（Nangate45）[合]，架構 A 就是多出這些。已含 fallback 用的 channel bit 副本。
5. **判定：以能耗為準，0.2–0.6% 選架構 A。** 代價是約 17% 面積與較長的延遲尾端。
6. **但若把所有不利假設同時疊加**（§4 末），ρ 升到 0.12（4-bit MS）／0.17（3-bit MS），每 frame 比值升到 0.47–0.62（4-bit MS）或 0.65–0.87（3-bit MS）：A 仍省電，但**不保證減半**。這個角落刻意悲觀，並非預測。
7. **E1 需更正**：E1 稱 CL2「不讀 channel bit」、每 VN 2 bits。實際量測用的 `luts/CL2.lut` 在 mismatch=1 與 0 的列**不同**，需要第三個狀態 bit（§3）。

## 2. 做了什麼

| | CL2（`rtl/bf_*.sv`） | MS（`rtl/ms_*.sv`） |
|---|---|---|
| 平行度 | 4 columns/cycle，更新延遲 2 | 1 layer/slot，37 lanes×Z |
| 儲存（flop＋ICG） | y、mismatch、strength 各 1 bit/VN；syndrome 4096 | posterior 6 bit/VN；壓縮 C2V 49 bit/check |
| Shifter | 17 條讀、17 條寫，1 bit | 每 lane 一個，6 bit，合併讀寫旋轉 |
| cycles/iter [測] | 35.1–37.6（kick 39、非 kick 40，含提早停止） | 64.6（D=4，C4 排程需插 bubble） |

- 參數化：Z、W、qm、qp、縮放、pipeline 深度、LUT（可載入）。LLR amplitude 在 testbench／載入端，沒有寫死。
- 功耗流程：取樣單元 → yosys/abc → OpenROAD placement、buffering、線長估計 → 用實際解碼錄下的輸入做 gate-level 模擬（SDF cell delay，含 glitch）→ 逐 net toggle → OpenSTA → 乘單元個數。
- 為何單元級足夠：lanes、slices、check nodes 是相同電路的重複；Z=256 的 stimulus 是整顆 RTL 的真實 trace，沒有縮放 Z。MS 取樣數由 5 加倍到 10 個單元，能耗只變 −0.9%。
- OpenSTA 的 activity 單位以一條 net 手算核對（½·C·V²·f＝1.614 µW，與工具相同）。

## 3. 驗證

| 檢查 | 向量 | mismatch |
|---|---|---|
| CL2 RTL，Z=256，隨機 codeword，0.2／0.4／0.6／0.75%（含 75 個解碼失敗） | 1050 frames、39.2M hard-decision bits、迭代數、column group 數 | **0** |
| MS RTL，同上 4 點（全部解碼成功） | 240 frames、53.8M posterior bits、停止 slot | **0** |
| MS RTL，Z=32，0.7%（含 10 個失敗，all-zero codeword） | 80 frames（amp 7 與 5 各 40）、2.2M posterior bits | **0** |
| gate-level 單元 vs RTL trace（全部製程與設定） | 每單元 399–2234 cycles | **0** |

- 參考模型對 `fastbf`：同 seed、同 frame 的迭代 histogram 8/8 組完全相同。
- 判準要求 mismatch＝0：**最終達成**。gate-level 初次跑時 CL2 slice 幾乎每 cycle 不符，原因是 testbench 的 clock-gating 時序與舊格式 trace，修正後全部重跑為 0。過程中的失敗也記錄：CL2 第一版依 E1 文字只做 2-bit 規則，RTL 與我的模型一致，但平均迭代 5.73 對 fastbf 4.58；追查後才發現第 7 點。
- 拿掉 mismatch 依賴（不重新 tune，4000 frames，cap 30）：0.2／0.4／0.6% 失敗 21／47／3830，原 LUT 為 0／0／8 [測]。所以**不能直接省掉這個 bit**；重新 tune 是否能救回，未測。總儲存量與 E1 帳面相同（E1 已把 y 副本另計），面積結論不受影響。

## 4. ρ 與敏感度（0.4%，pJ/iteration）

MS 的一次 iteration＝實際執行的 16 層。PREREG 規定 nominal 取能耗較低的 MS：實測 D=3 比原定的 D=4 低 5%，依字面 nominal 應為 **ρ＝0.037–0.038**（只量了 0.4%）。下表與 §5 仍用三個 RBER 都有資料的 D=4，差異不影響判定。

| 設定 | CL2 | MS | ρ | |
|---|---|---|---|---|
| **nominal** | 3336 | 93727 | 0.036 | 合 |
| 無 glitch（兩者） | 2599 | 67713 | 0.038 | 合 |
| 只有 MS 無 glitch | 3336 | 67713 | 0.049 | 合 |
| library 預設 delay（glitch 更多） | 3786 | 111797 | 0.034 | 合 |
| 單元內導線電容 ×2 | 3910 | 109420 | 0.036 | 合 |
| 單元間導線＝0 | 2827 | 51228 | 0.055 | 模 |
| 單元間導線減半 | 3081 | 72478 | 0.043 | 模 |
| 單元間導線加倍 | 3845 | 136226 | 0.028 | 模 |
| clock tree ×5 | 3956 | 95070 | 0.042 | 模 |
| MS 用二補數 | 3336 | 111414 | 0.030 | 合 |
| MS 少一級 pipeline（D=3） | 3336 | 88926 | 0.037 | 合 |
| 3-bit MS（posterior 5 bit） | 3336 | 62126 | 0.054 | 合 |
| Nangate45（含 leakage） | 15245 | 555386 | 0.027 | 合 |
| MS C2V 儲存免費（任何 SRAM 的上界） | 3336 | 91764 | 0.036 | 模 |
| C2V 與 posterior 都免費 | 3336 | 85070 | 0.039 | 模 |
| 兩者都不做 clock gating | 11238 | 165582 | 0.068 | 模 |
| 疊加角落，4-bit MS | 6141 | 51169 | 0.120 | 模 |
| 疊加角落，3-bit MS | 6141 | 36539 | 0.168 | 模 |

- **為何遠低於代理值**：面積比 0.166，與代理值相符；其餘來自 activity。CL2 搬的 syndrome 與 flip 幾乎全是 0，讀 lane 約 7 fJ/edge-bit；MS 搬的 posterior 每 slot 換 column、近乎隨機，且多 bit 路徑 glitch 重，約 27 fJ/edge-bit。代理值只數 bits，看不到這點。
- MS 能耗分布（nominal）：單元間導線 45%、lane 26%、check node 17%、posterior 5%、C2V 儲存 2%。
- **最弱的一環**：單元間導線是模型（隨機擺放 Steiner 長度×0.5，repeater ×1.3），占 MS 近一半。但把它全設為 0，ρ 也只有 0.055。
- **SRAM**：fakeram7（ASAP7）所有尺寸能耗同為 1.345，是 **placeholder，不可用**；fakeram45 隨尺寸變化但有量化，只供參考。CACTI 7 在 22 nm 為 17–18 fJ/bit（32 rows）[模]，沒有 7 nm 資料。C2V 儲存只占 MS 2%，即使免費 ρ 也只到 0.036；連 posterior 也免費為 0.039，所以 SRAM 選擇**不影響結論**。
- **電壓**：兩者同電壓時 V² 相消，ASAP7 leakage <0.1%，ρ 幾乎不變 [模]；沒有用其他 corner 重跑。
- **疊加角落**：CL2 用最多 glitch、導線加倍、clock tree 5 倍；MS 無 glitch、單元間導線減半、C2V 儲存免費。4-bit MS ρ＝0.120，3-bit ρ＝0.168。依 nominal 的比例換到 0.6%，3-bit 角落約 0.172，**略超過**該 RBER 的保守門檻 0.17。未含 clock gating 失效。

## 5. 每 frame 能耗與判定（ASAP7，nJ）[模]

平均迭代、升級率與理想層數取自 E1（CL2 3.1／4.6／10.0；NMS 2.0／2.9／4.2；層停止 23.6／36.9／58.4）。fallback 的 MS 迭代由 E1 表反推（0.6% 為 0.08 iter/frame，因四捨五入有誤差）。

| RBER | CL2 解碼 | 初始 syndrome | fallback | **A** | B 整數迭代 | B 理想層停止 | **A/B**（理想） | 疊加角落 4-bit／3-bit |
|---|---|---|---|---|---|---|---|---|
| 0.2% | 10.3 | 12.8 | 0 | **23.1** | 184.8 | 137.8 | **0.17** | 0.62／0.87 |
| 0.4% | 15.3 | 12.9 | 0 | **28.2** | 277.4 | 221.7 | **0.13** | 0.47／0.65 |
| 0.6% | 37.4 | 12.8 | 8.2 | **58.5** | 436.0 | 379.7 | **0.15** | 0.49／0.68 |

| RBER | ρ 範圍 vs 保守門檻 | 判定 |
|---|---|---|
| 0.2%、0.4% | 0.027–0.068 vs 0.20 | **通過，選 A** |
| 0.6% | 同上 vs 0.17 | **通過，選 A** |

- 敏感度只在 0.4% 跑；nominal ρ 三點相差 <5%，因此套用到 0.2% 與 0.6% [假]。
- 初始 pass 約等於 3.4–3.9 次 CL2 迭代，不是 E1 假設的 1 次：載入時 syndrome 隨機，toggle 高。用此實測值，「省一半」所需 ρ 為 0.20／0.23／0.16，結論不變。**下一個值得最佳化的是這個 pass**，例如載入時順便計算。
- 可實現的 MS early stop（連續 16 層乾淨）在相同 frame 上比整數迭代多約 13–28% 層數 [測]；表中未用它，用了只會更有利 A。
- 0.7%：E1 升級率 0.39，本實驗沒有量功耗；外插 A/B 約 0.55 [模]，不作判定。

## 6. 時序、面積與限制

- 面積（standard cell，不含控制）：ASAP7 CL2 97.5k、MS 588k、3-bit MS 480k µm²；Nangate45 1.24、8.14 mm²。
- **1 GHz 未全達成**：MS check node 差 160 ps（約 860 MHz；D=3 差 508 ps，約 660 MHz）；CL2 的 syndrome weight popcount 差 1.3 ns，需再切 pipeline，每次非 kick 迭代約多 2 cycles，它只占 CL2 能耗 0.3%。其餘單元達成。每迭代能耗與頻率近乎無關，ρ 不受影響。
- frames 少（CL2 6、MS 3／RBER；敏感度中的二補數、3-bit、D=3 只有 2），無信賴區間；三個 RBER 間的一致性是唯一佐證。
- 單元邊界的 glitch 不傳到下一單元；控制邏輯與 shift/select 表未計（兩邊都沒有）；clock tree 為模型。
- 開源合成品質不及商用工具，會同時高估兩者。要讓 ρ 到 0.20，必須有 5.6 倍的**相對**誤差。
- **P&R 會改變什麼**：真實導線、congestion 與 clock tree。MS 導線多，預期受影響較大，方向多半是 ρ 更低 [假]。絕對能耗、面積、fmax 需 P&R 才可引用。
- **縮減範圍**：沒跑 C4-orth、D=2、其他電壓 corner；Nangate45 只跑 0.4%；疊加角落只在 0.4% 計算後套用。

## 7. 檔案、重現與授權

- `reproduce.sh WORK`（約 2.5 小時、1 thread）；逐項結果 `results.csv`、`energy_curve.csv`、`verify.jsonl`；DSE 用 `dse_rows.csv`。
- 新 metric：`rho`（e(CL2)/e(MS)）、`energy_pj_per_frame_init`（載入；CL2 含初始 syndrome）、`energy_ratio_A_over_B`（對理想層停止）。
- PREREG 之後的變更：nominal 用 D=4 而非能耗較低的 D=3（見 §4）；新增 settled-toggle（無 glitch）與「儲存免費」上界，理由是初次 ρ 過低，需檢查 MS 是否被高估；clock tree 以倍率掃描；判準未改。
- 外部資料未放入 repo：ASAP7 與 Nangate45 取自 OpenROAD-flow-scripts `45fa57e`（ASAP7 BSD-3、Nangate45 附 Apache 類 LICENSE）；OpenROAD 2.0-12381（BSD-3）；CACTI 7（HewlettPackard/cacti）。RTL 為原創。
