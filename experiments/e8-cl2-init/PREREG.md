# E8 事前登記（在任何 E8 功耗結果產生之前寫下）

寫下時間：2026-12-25 UTC。此時只讀過 E6 已有的 unit 結果並做了成分拆解；E8 尚未合成、模擬或量測任何新設計。

## 設定
- 基準 `bf0`：E6 的 CL2 RTL（全部選項關閉），在本流程**重新**合成、擺放、模擬。ASAP7 TT 0.7 V、Z=256、C4、seed 2100、每 RBER 6 frames、
  隨機 codeword 加 BSC 錯誤。不使用 all-zero codeword。
- `init` = 載入加初始 syndrome（E6 的 phase 2），以 E6 相同的公式（單元、單元間導線、clock root、tree）計算，每 frame。
- 候選（至少兩個）：
  - `bf_g`：syndrome 輸出在載入期間隔離；寫回 shifter 輸出加 low-phase latch（只在該 slot 有 flip 時打開）；沒有 flip 時 shift amount 不更新。
  - `bf_n`：`bf_g` 再加上每個 column slot 一條固定 shift 的 lane（把每個 block column 的 bit 重新編號，使該邊 shift 為 0），移除對應的讀、寫 rotator。
  - 時間允許時 `bf_d`：再把 layer 選擇移到 shifter 端。

## 判準（每個候選分別判，三個 RBER 都要過才算過）
| # | 條件 | 門檻 |
|---|---|---|
| C0 | 基準重現 | `bf0` init 與 E6 的 12.8 nJ 相差 ≤ 3% |
| C1 | init 能耗 | ≤ 0.50 × `bf0` 同 RBER |
| C2 | CL2 standard-cell 面積 | ≤ 1.05 × `bf0` |
| C3 | bit-exact | 對 E6 參考模型：hard decision、迭代數、group 數、成功旗標、載入後 syndrome，mismatch = 0；Z=256，0.2／0.4／0.6／0.75%，含解碼失敗；gate-level 對 RTL trace mismatch = 0 |
| C4 | 解碼能耗 | 每 frame 解碼能耗 ≤ 1.02 × `bf0` |
| C5 | 延遲 | 載入與每次迭代的 cycles 不增加（weight pipeline 另計，見 P1） |
| C6 | 時脈 | 改動後最長路徑不比 `bf0` 同一路徑慢超過 5%；合併路徑（flip register → shifter → syndrome register）另外合成檢查 |

第二優先 P1：syndrome weight 單元在 ASAP7 post-placement 估計下 slack ≥ 0 @ 1 GHz，且每次非 kick 迭代多 ≤ 2 cycles、解碼結果不變。

沒過就寫沒過。之後的任何變更記在本檔末尾並附理由。

## 變更紀錄（判準未改）
- 09:10 UTC：只跑過單一 write lane 的試驗後，(1) latch 的 clock gate 改用直接例化的 NOR2x2，因原本由 abc 產生的 gate 關得太慢，gate-level 模擬
  出現 race（輸出 toggle 比 settled 多 28%）；(2) 新增候選 `bf_r`＝`bf_n`＋radix-4 one-hot shifter（讀、寫皆是）；`bf_d` 改以 `bf_r` 為基礎。
  radix-4 對 min-sum 的 shifter 也適用，A/B 比較時另外註明。
- 09:50 UTC：看到 `bf_g` 的結果（init 0.61 倍，**C1 未過**）後，把 `bf_d` 改為 `bf_r`＋DMX（sel 也經 latch）＋OM（同一 slot 的 lane 互斥，故用 OR 合併、
  只在 4 個 slot 間做 XOR）。這是看過部分結果後新增的設計，不是事前指定；判準不變。另加一項檢查：把整組 write lanes 與一個 syndrome layer 合成在同一個單元，
  確認跨單元 glitch 沒有被漏算。
