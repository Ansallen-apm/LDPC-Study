# E15 進度（可續做）
scratch：`/tmp/claude-0/s/274633766428/scratchpad/e15`（`. env.sh` 後執行）。時間為 UTC。
- 12:44 寫 PREREG；腳本由 E14 複製。目標完成約 16:45，上限約 18:45。
- 12:50 `segroute.py`：把最終資料庫的每一段線各自繞線並寫 SPEF。**E14 的 bp8d 第 6 次以實際分段繞線有 4.0／5.3% overflow**（20/15、31/21），708 MHz、hold −111；E14 的 0.004% 是「沒有 repeater 的整條線」，不代表完成的資料庫可繞。所以改成先繞線、再把 repeater 放在路徑上（gr.cpp 內做緩衝器插入 DP）。
- 13:16 繞線器設定（用擺放＋繞線、沒有時序的試跑選定；之後固定）：GRMG=1、GRPD=0.25、GRCW=0.3（只有時脈線優先）、最多 40 次。bp8d 整條線＋控制線在 31/21% 為 0.041%。repeater 插在繞線路徑上（`rins.py`）。
- 13:31 只有擺放＋繞線的試跑（`rtop.py --stage place`，沒有時序，不計次）：repeater 放在路徑上之後，分段重繞 12 秒收斂，bp8d overflow 0.002%（E14 是 4%）；整條線 31/21%：bp8d 0.039%、p4f4d 0.059%。
- 13:31 兩顆第 1 次迭代開跑（`rtop.py … --out _i1`）。
- 13:46 bp8d 第 1 次：繞線長度 ×1.0 setup −166、hold −12.7（`sta_i1`）。
- 14:12 bp8d 第 1 次最終：T_min 1281 ps（780 MHz），hold −12.7，slew/cap 0，overflow 0.003/0.096%。原因：af、bf_synd.q 的線繞遠（路徑 1.36–1.5 mm，直線只有 0.6 mm）。
- 14:29 p4f4d 第 1 次最終：1352 ps（740 MHz），hold −37，slew 210，overflow 0.61/1.46%（不可繞）。原因：hold 邊際 35 ps 用估計線長插了 8214 顆緩衝，全擠在中央控制區；ld_d 繞 3 mm。
- 14:50 繞線器改：關鍵網走最短路徑樹（GRPDC=1）、每類匯流排給路徑長上限（超過者優先）、af 直達。bp8d 試跑 bf_synd.q p99 1155→895 µm、af 1356→765 µm，overflow 31/21 0.075%。只影響 repeater 插入時的繞線；檢查用的繞線設定不變。
- 14:55 bp8d 第 2 次：腳本錯誤（rins.py 沒有輸出任何 repeater），已出現中間時序但沒有最終結果，中止。因為有時序數字出現，保守地**計為一次**（bp8d 剩 2 次）。之後每次都先做 --stage place 試跑。
- 15:16 bp8d 試跑 d2（插入時容量用 32.5/22%，路徑上限 bf_synd.q 1000、flip 1150 µm）：分段重繞 0.0015/0.073%。→ 第 3 次開跑（`RLIM=bf_synd.q:1000,bf_slice.flip:1150,ld:1500`，--hm 20）。p4f4d 試跑 d1（RLIM=ld:1500,orlane.q:1400,ms_cnu.l:1900）。
- 15:26 bp8d 第 3 次在 15:22 因 Tcl 指令名稱錯（reset_path）中斷，沒有寫出資料庫。設定、RTL、約束完全不改，只改這個指令後重跑；依 PREREG 的定義是同一次迭代的續跑（仍是第 3 次），未因看到的中間時序改任何設定。
- 15:42 bp8d 第 3 次最終（`sta_i3`）：T_min 1133.6 ps（882 MHz），hold +12.7，slew 違反 1（控制閘 c8639/A 360 ps），cap 0，overflow 0.003/0.103%。未關閉。瓶頸：bf_flane.en 半週期 −67（af 來）、bf_synd.f −110（被修 slew 弄壞的 af 線）、bf_phase.s −82、rdlane.d −73。
