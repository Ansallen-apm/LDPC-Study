# Reset 檢查（2026-12-29，E15 RTL）
暫存器初值隨機（Verilator `unique`＋`randReset(2)`），並在每個 frame 前先做一次隨機的載入／解碼，再中途 reset，之後與參考模型逐位元比對。
`RL`＝中途 reset 週期數（0＝不 reset，負控制；-1＝不做中途 reset），`IR`＝開機 reset 週期數。RTL 沒有修改；只測 RTL，沒有測閘級。

- `p4f4d`：1 週期以上都正確。
- `bp8d`：**reset 只有 1 週期、下一週期就 `clr`＋載入時，60 frames 有 45 個錯**。2 週期以上，或 1 週期後空 1 拍，都正確（環境變數 `GAP=1`；`results.txt` 中 RL=1 而 0 不符的 bp8d 那列）。
  原因：`bf_top.sv` 的 `v3`、`s`、`ds` 沒有被 `rst` 直接清掉，晚一拍才歸零，殘留的翻轉寫進剛清空的 syndrome。
- 不 reset 時兩顆都會錯，表示測試抓得到問題。

**2026-12-30 更新**：已在 [`rtl/`](../../rtl/README.md) 修正，一週期 reset 即可；E15 目錄裡的舊 RTL 不改。
