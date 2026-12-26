# E11 進度
工作目錄 /tmp/claude-0/s/274633766428/scratchpad/e11（單元結果在 impl/CONFIG/UNIT，存在 `done` 檔即完成；頂層在 top/）。
- 00:45 PREREG 完成；pnr.py pilot 通過。
- 01:50 可用工具：pnr.py（單元）、pwr.py（routed 功耗＋負控制）、unitlib.py（邊界時序）、topsyn.py→topfp.py→sweep.py（頂層）、topsta.py（真 repeater＋CTS）、toproute.py（OpenROAD GR 複核）、energy11.py。
- bp8 g2.16_8.64 open 模型可繞（0.08% overflow），0.272 mm²，nJ/iter 1.60 對 E9b 1.72。
- 01:54 發現自己同時跑 4 個 CPU 工作（約 01:43–01:54），超過 2 threads 限制；已暫停兩個，之後以 slot.sh 限制為 2。
- 02:05 頂層工作改用 log/jobs.txt 逐行佇列（單執行緒），單元用 units.sh（單執行緒）。
- 02:49 p4f4r 在 0.583 mm² 可繞，但 25 萬個 repeater 塞不進 14% 的 channel（detailed placement 15 分鐘未完成，已中止）；改用列距 9.72 µm、repeater 間距 220 µm。
- 03:25 p4f4r（0.66 mm²、15 萬 repeater）detailed placement 20 分鐘仍卡在 shiftMove，中止；改 `--nodpl` 只做時序估計（repeater 未合法化）。
- 03:35 RTL 負控制：把參考模型 REC 最後一項 8→7，p4f4q 4/4 frames 不符（檢查確實會失敗）。
- 04:06 p4f4q 頂層時序完成（control 內 −543 為 early stop；資料路徑 −18 ps），energy11 可跑 bp8/p4f4/p4f4r/p4f4q；剩 p4r/p4 頂層、bp8 OpenROAD GR 複核、報告。
- 04:40 p4／p4r 的頂層 yosys 解析 22 分鐘未過前端，中止；改用 genconn.py 直接由排程表產生 macro 連線，並對 p4f4、p4f4r 的 RTL elaboration 逐 bit 比對（258,688 與 109,696 條全部相同）。p4／p4r 的頂層因此沒有控制邏輯。
- 05:02 p4r（1 layer/cycle 加重新切分）在 1.19 mm² 的需求是容量的 1.9 倍，繞不下；其頂層 STA 因此不做。
- 06:30 全部結束。p4f4 lane4 繞線 95 分鐘剩 82 個違規，停止；bp8 synd0/1/2、zlane4 已繞完並通過 gate sim；bf_phase 未繞。REPORT.md、results/、dse_rows.csv 完成。
