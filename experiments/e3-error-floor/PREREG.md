# 校準前凍結的判準（驗證用 Monte Carlo 開跑前寫下）
- 碼 F1（codes/F1.txt）、decoder：layered NMS qm4 qp6 num12 iters20；BSC amp=4（以 seed 7 選定）。
- 清單：enumts 只看圖；權重由 noise-free crit 與 pilot（seed 7）決定，不看任何 MC 失敗。列舉範圍 a<=8 是看過 seed 7 discovery run 後選的。
- 驗證 MC：seed 101；IS：seed 201、202，q=0.6，a0=0.1。操作點 BSC p=0.0030、0.0020、0.0015、0.0012。
- floor 失敗：最後 10 次迭代中最小殘留 <=20 bits；其餘算 waterfall。
- 通過：每點的總 FER 95% CI 重疊；IS 相對標準誤 <=20%、最大權重占比 <=10%、兩個 seed 的 CI 重疊；MC floor 失敗中未被清單涵蓋的比例要量化（95% 上界）。

## 修訂 1（0.0030 與 0.0020 的驗證 MC 已看過之後；0.0015、0.0012 的 MC 尚未完成）
- 第一輪 IS 每點只跑 60 秒（約 2 萬樣本）。0.0030/seed 201 與 0.0020/seed 202 的最大權重占比為 13.8% 與 42.4%，**不符判準**；0.0030/seed 202 的 CI 與 MC 不重疊。第一輪記錄保留，不刪除。
- 原因：以 MC 失敗樣本計算 mean(W) 可直接得到 IS 真實變異數（E*[1W²]=E_f[1W]），顯示 2 萬樣本遠遠不夠，IS 自報的標準誤偏小。
- 第二輪（正式判定用）：清單、權重、q、a0 全部不變，只把樣本數加到 8e5/6e5/4e5/3e5，換 seed 301、302。只加速權重計算（固定 seed 結果逐位相同）。

## 3-read 校準（驗證跑開始前寫下）
- 依協調者指示改用 Student-t nu=10 通道；低 RBER 檔由 scripts/mkchan.py 產生（同一模型，0.0080 檔逐字重現共用檔）。
- decoder：amp=5（LLR 5,1），以 seed 7 的 waterfall 選定。清單與 BSC 相同；權重由 crit＋soft pilot（seed 7）決定。share=0.1,0.15,0.4，a0=0.1。
- 操作點：TLC MSB 與 QLC b0，RBER 0.0060、0.0050。MC seed 101，IS seed 301、302（各 3e5 樣本）。判準同上。
- BSC 0.0030 追加 MC seed 102（3e7 frames），與 seed 101 合併報告並分開列出。

## C4 初探（BSC 校準之後才引用；預測在直接 MC 之前寫下）
- C4＋基準 decoder（amp=7），BSC p=0.005：seed 7 的 IS 試跑預測 FER 約 1.0e-6，主要來自 (5,8)。直接 MC（seed 101，3e7 frames）預期約 30 個失敗；若差異超出 95% CI，預測即為錯誤。
- C4 的清單只做 4-cycle-of-VN（8-cycle）＋單點擴展（a<=9、b<=8），比 F1 更不完整。
- 3-read：為節省 CPU，RBER 0.0050 的 MC 由 8e7 減為 5e7 frames（開跑前修改）。
