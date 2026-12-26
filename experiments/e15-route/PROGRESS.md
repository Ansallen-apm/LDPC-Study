# E15 進度（可續做）
scratch：`/tmp/claude-0/s/274633766428/scratchpad/e15`（`. env.sh` 後執行）。時間為 UTC。
- 12:44 寫 PREREG；腳本由 E14 複製。目標完成約 16:45，上限約 18:45。
- 12:50 `segroute.py`：把最終資料庫的每一段線各自繞線並寫 SPEF。**E14 的 bp8d 第 6 次以實際分段繞線有 4.0／5.3% overflow**（20/15、31/21），708 MHz、hold −111；E14 的 0.004% 是「沒有 repeater 的整條線」，不代表完成的資料庫可繞。所以改成先繞線、再把 repeater 放在路徑上（gr.cpp 內做緩衝器插入 DP）。
