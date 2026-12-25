E10 的獨立核對程式。結果摘要在 `../e10_recheck.csv`。
- `ind.py`：依文件定義另寫的產生器與解碼器，逐 frame 比對 RTL 紀錄（`tb_core` 的 `dump=`）。
- `gt2.cpp`、`gt2_out.txt`：距離與間距檢定，含以實測錯誤率置中的版本；CONTROL 為非 Speck 對照組（編譯時改用替換過 `enc` 的 `model.h`，該檔未附）。
- `rate.cpp`、`rate.txt`：48 個 seeds 的總錯誤數。
