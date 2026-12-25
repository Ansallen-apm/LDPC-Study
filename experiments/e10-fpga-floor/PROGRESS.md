# E10 進度
- 17:05 UTC 讀完背景；確定架構：Speck64/128 counter 式雜訊、幾何間距抽樣、4 frames 交錯 barrel、每 lane 一個 bank（P20 38 banks、C4-orth 37 banks，每 bank ≤4 columns，已找到解）。工作目錄 scratchpad/e10。
- 17:22 RTL（gen/dec/core）首次與軟體模型逐 frame 相同（100/100，含 scalar MsRef）。Verilator 用 --hierarchical 約 90 秒編譯。軟體 mc/replay/gentest 完成。接著：PREREG、synth、完整驗證。
- 17:50 主機端 sw/host.py＋sw/fakecore（假板子）可用；第一次 synth（F=4 P20）約 460 秒、313k LUT（未攤平 sm_add）。背景：gentest（V4）、rtl_verify（V1）、fer_compare（V5），結果寫在 results/。待做：C4-orth／F=2／F=8 的 RTL 驗證、注入錯誤、UART／AXI 測試、synth 各設定、REPORT、HANDOFF、reproduce.sh。
- 17:45 V1 P20 四組 0 mismatch；V3 前兩項通過；chain.sh → chain2.sh（synth F=8/4/2、C4-orth、netlist_check）在背景。之後：synstat.py → plan.py → rows.py → REPORT.md。
- 17:56 V1 全部（P20 F=2/4/8、C4-orth F=4、soft）0 mismatch；chain3.sh（UART/AXI、replay、M1 週期）待跑。
- 18:06 事故：synth.sh 的 ltp pass 寫出 16 GB log，磁碟約 3 分鐘全滿；已停掉自己的 yosys、刪除該 log、移除 ltp 並加檔案大小上限。未發現其他檔案受損。synth 重跑中。
- 18:45 synth 全部完成（results/synth.json、plan.csv、dse_rows.csv）；UART/AXI、replay 通過；netlist_check：第一版刺激測不到比較器低位（負控制漏掉），已加近似相等刺激，mutation 重測中（mut.log）。剩 REPORT.md、交回。
- 18:57 全部完成；V4 追加檢查寫入報告；REPORT／HANDOFF／reproduce.sh 定稿。整支 reproduce.sh 未從頭跑。
