# E10 進度
- 17:05 UTC 讀完背景；確定架構：Speck64/128 counter 式雜訊、幾何間距抽樣、4 frames 交錯 barrel、每 lane 一個 bank（P20 38 banks、C4-orth 37 banks，每 bank ≤4 columns，已找到解）。工作目錄 scratchpad/e10。
- 17:22 RTL（gen/dec/core）首次與軟體模型逐 frame 相同（100/100，含 scalar MsRef）。Verilator 用 --hierarchical 約 90 秒編譯。軟體 mc/replay/gentest 完成。接著：PREREG、synth、完整驗證。
- 17:50 主機端 sw/host.py＋sw/fakecore（假板子）可用；第一次 synth（F=4 P20）約 460 秒、313k LUT（未攤平 sm_add）。背景：gentest（V4）、rtl_verify（V1）、fer_compare（V5），結果寫在 results/。待做：C4-orth／F=2／F=8 的 RTL 驗證、注入錯誤、UART／AXI 測試、synth 各設定、REPORT、HANDOFF、reproduce.sh。
