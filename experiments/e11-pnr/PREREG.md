# E11 事前登記

寫下時間：2026-12-26 00:45 UTC。此時已看過：E6–E9c 全部報告與數字；一個 pilot（`bp8:bf_zlane0`，最小的單元，用來除錯流程：0 DRC、routed setup +482 ps、
hold +41 ps，IO 延遲是假設值）。尚未看過：任何其他單元的 routed 結果、任何 routed 功耗、任何頂層（跨單元）繞線結果。
紙上估算（已看過）：用 E9b 的導線模型反推，p4 的跨單元導線總長約 150 m，而 0.85 mm² 上 M6–M9 全部 track 只有約 48 m，所以預期 p4 的使用率達不到 E9b 假設的 65%。

## 量什麼
- 設定：bp8、p4f4、p4（P20、ASAP7 TT 0.7 V、1 GHz）。單元 netlist 直接用 E9b 的合成結果，不重新合成。
- 單元：floorplan → placement → CTS → GR → detailed routing（M2–M5，M6 只放 pin）→ OpenRCX → STA → 用 E9b 同一份 stimulus 的 gate-level sim 與功耗。
- 頂層：真實 P20 連線、256-lift 全尺寸，單元為 hard macro（M1–M5 全擋，M6 擋 pin），global routing（每層保留 25% 給電源與 detail routing）。
- 主指標：floorplan 面積、跨單元最差 setup slack、nJ/iteration、系統 pJ/bit 與 GB/s、A/B。

## 判準（之後不放寬）
- **C0 功能**：每個引用功耗的 routed netlist，gate-level 對 RTL trace mismatch = 0；負控制（故意改壞一個 cell）mismatch 必須 > 0。
- **C1 單元 routing**：DRC = 0；單元內 reg-to-reg setup 與 hold slack ≥ 0（TT，OpenRCX SPEF，propagated clock）。
- **C2 頂層可繞**：global routing overflow = 0 為「可繞」；總 overflow ≤ 總使用量的 0.1% 為「邊緣可繞」；更高為「不可繞」。面積取掃描過的最小可繞（或邊緣可繞，須註明）floorplan。
- **C3 1 GHz**：跨單元與單元內最差 setup slack（含 repeater 後的頂層導線延遲與 clock skew）≥ 0 才算達成；否則報告實際 fmax，不得引用 1 GHz。
- **C4 能量**：整顆 decoder 的 nJ/iteration 對 E9b nominal 的偏差 |Δ| ≤ 20% 為「E9b 成立」；20–50% 為「需要修正」；> 50% 為「E9b 導線模型失效」。
  單元內能量（cell＋input）與跨單元導線分開報告，同一門檻。
- **C5 A/B**（P20，E9b 系統模型換掉輸入，RBER 0.2／0.4／0.6%）：≤ 0.5 為「至少減半」仍成立；若任一點 > 0.5，E9b 的主要結論要改。
  另外 A/B 相對於 E9b 同設定值的變化 > 25% 時，要說「比值不穩」。
- **C6 E9c 選擇是否改變**（只在有 routed 資料的 bp8、p4f4、p4 之間判斷）：
  - 省電（p4f4＋1×bp8）：若 p4＋1×bp8 或只用 min-sum 的 0.2／0.4／0.6% 平均 pJ/bit 低 5% 以上 → 改變；若 0.4% 吞吐量 < 8 GB/s → 改變。
  - 吞吐量（p4＋6×bp8）：若 p4 不可繞；或修正後 p4＋6×bp8 在 0.8% 的 GB/s 不到 p4f4＋6×bp8 的 1.5 倍；或 0.4% 的 GB/s/mm² 低於 p4f4＋6×bp8 的 0.7 倍 → 改變。
- **修正**：若 C3 未過，至多試兩個便宜的修正，與 baseline 分開列，含 cycle 代價；RTL 改動要重新 bit-exact 驗證。

## 事前就知道的限制
單一 corner（TT）；頂層只做 global routing（沒有 detailed routing）；IR drop、天線效應、signal EM、SRAM、I/O 不在範圍。

## 變更紀錄
- 01:50：加入第二種頂層阻擋模型 `open`（macro 上方的 M4／M5 扣掉單元自己用掉的 track 與 25% 餘量後可給頂層用），與登記的 `strict`（M1–M5 全擋）並列。
  理由：第一批 routed 單元只用掉 7–31% 的 M4、3–21% 的 M5，全擋過度悲觀。此時已看過 bp8 的初步頂層結果（strict 在 0.23–0.31 mm² 仍有 >8% overflow，open 在 0.27 mm² 為 0.08%）。判準不變，兩者都報告。
- 01:50：面積掃描改用自寫的 2-D negotiated-congestion router（`gr.cpp`），因為 OpenROAD 的 GR 在擁塞的 bp8 上跑 25 分鐘仍未結束；挑選點再用 OpenROAD GR 複核。
- 01:50：單元 routing 順序改為能量占比大的優先；`bf_phase`（CL2 能量的 0.6%）與 p4 的 lane（33k cells）排最後，做不完就用 placement 估計並標明。
- 01:50：預先決定第一個「便宜的修正」：min-sum 的 column 選擇邏輯由 lane 移到 column（`p4f4r`，CSEL=1，不增加 cycle）。理由是 p4f4 的 floorplan 初步 HPWL 為 56 m，大多是 column→lane。
- 03:30：第二個（也是最後一個）修正定為 `p4f4q`：在 min-sum 輸出到 column 的長導線前加一級暫存器（D=5、PIPE_L=1），取代原本的 low-phase latch。
  理由：p4f4r 的初步頂層時序最差路徑是 `cnu.l→colsel.wd`（−209 ps）。排程表顯示 F=4 時每次迭代仍為 80 cycles（零代價）；F=1 會由 20 變 25 cycles，所以 `p4` 不採用。
- 03:30：bp8 試過一次加權 floorplan 加 act 驅動複製（`w2`，855→875 MHz）。這會成為第三個修正，所以**不採用**，只當作敏感度列出。
- 03:30：頂層繞線需求加入載入 bus 與控制線（`addext.py`）：載入資料 bus 在 p4f4 約 8 m，先前（含 E9b）漏算。先前的掃描會重跑。
- 03:30：C6 的吞吐量規則「0.8% 時 <1.5× 於 p4f4+6×bp8 就換」用 E9b 原始數字算就已經觸發（71/54＝1.31）。這是我登記時沒有先算的疏失；規則不改，但報告會寫明觸發與佈線無關。
- 03:42：min-sum 的載入 bus（RTL 為 4 columns×256×6 bits，每條線接 38 個 column）實際繞線要 22 m，比整個解碼資料路徑還長，照 RTL 原樣在 0.58–0.66 mm² 都繞不下。
  硬讀取時 6 bits 中只有 sign 會變，所以另跑「每個變數只繞 1 bit、強度在 column 端產生」的版本。這是介面假設，**RTL 沒有改**；兩種結果都列。
- 05:25（補記，都是實作選擇，判準未動）：
  - min-sum 的 column 單元 hold 修正改用 `--imin 300`（輸入最早到達時間由 130 改 300 ps）；原設定插入 3,456 個假性 hold buffer。原因：驅動端是長導線，實際更晚到。
  - min-sum 頂層 STA 用 `--nodpl`：15–25 萬個 repeater 的合法化在 15–20 分鐘內沒做完，因此 repeater 沒有合法擺放、也沒有做頂層 hold 修正。bp8 有做。
  - 單元 pin 放在 M6（area pin）；登記時已寫 M6 只放 pin，這裡明列。
  - p4／p4r 的頂層連線改由排程表直接產生（`genconn.py`），因為 yosys 22 分鐘沒過前端；同一程式對 p4f4、p4f4r 與 RTL elaboration 逐 bit 相同。p4／p4r 因此沒有控制邏輯。
  - p4r 頂層需求為容量的 1.9 倍，不做頂層 STA。
  - 沒有做「小的 flat 案例」；層次化的理由改用單元 detailed routing 的實測速度外推。
- 06:30：01:50 承諾的 OpenROAD GR 複核沒有完成（最後一次限制 4 次迭代、25 分鐘仍無輸出）。可繞性只有 `gr.cpp` 的結果。
