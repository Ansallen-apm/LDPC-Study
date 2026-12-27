# E15 最終佈局資料庫（第 4 次迭代）

| 檔案 | 內容 |
|---|---|
| `*_i4.odb.xz` | OpenROAD 資料庫：擺放、repeater、時脈樹 |
| `*_i4.lib.xz` | 單元 macro 的時序表（T=1000 ps） |
| `*_i4_rc1.0.spef.xz` | 逐段繞線的寄生參數，RC×1.0（×1.1 可由 `topeval.py` 重產） |

用 `xz -dk` 解壓。讀時序還需要 ASAP7 標準元件的 liberty（不在 repo）；讀法見 `../../../results/e15_check/mk.py`，改成自己的路徑。
**只夠重看與修復頂層。** 各單元的繞線資料庫不在 repo，要用各實驗的腳本重產。`p4f4d` 還有違規，不可簽核。
以 ASAP7 predictive PDK 產生，僅供研究。
