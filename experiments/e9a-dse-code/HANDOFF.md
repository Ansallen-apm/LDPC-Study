# E9a → E9b：候選碼（第 2 版，2026-12-25 12:10 UTC）

payload 4KB＋512 bits、dv=4、Z=256、girth 8、可編碼。檔案格式同 `sim/codes/C4.txt`。**錯誤率模擬尚未做完，碼的去留未定**；結構與排程已是精確值。
Cycles/iter 為每 cycle 一個 layer（256 rows）、單一 frame（F=1）。P 碼的檔案 row 順序即發出順序（P16 在 D=4 有空槽，時槽 0,1,2,4,5,6,8,9,11,12,13,15,16,17,19,20）。

| 碼 | 檔案（`experiments/` 下） | mb×nb | 碼率 | Row weight | (5,8) orbits | Cycles D=3 | Cycles D=4 | 備註 |
|---|---|---|---|---|---|---|---|---|
| P22 | `e9a-dse-code/codes/P22.txt` | 22×152 | 0.8553 | 26–28 | 124 | 22 | 22 | 無 stall |
| **P20** | `e9a-dse-code/codes/P20.txt` | 20×150 | 0.8667 | 30–30 | 483 | 20 | 20 | 無 stall；row weight 30 |
| P18 | `e9a-dse-code/codes/P18.txt` | 18×148 | 0.8784 | 32–33 | 3,380 | 18 | 18 | 無 stall |
| P17 | `e9a-dse-code/codes/P17.txt` | 17×147 | 0.8844 | 30–36 | 2,757 | 17 | 20 | |
| C4-orth | `../sim/codes/C4-orth.txt` | 16×146 | 0.8904 | 36–37 | 6,063 | 16 | 20 | 參考 |
| P16 (=E5-P22) | `e9a-dse-code/codes/P16.txt` | 16×146 | 0.8904 | 36–37 | 3,569 | 16 | 22 | 參考 |
| C4 | `../sim/codes/C4.txt` | 16×146 | 0.8904 | 36–37 | 4,727 | 48 | 64 | 兩個 frame 交錯時每 frame 減半 |
| **P15** | `e9a-dse-code/codes/P15.txt` | 15×145 | 0.8966 | 38–39 | 7,094 | 17 | 22 | 高碼率 pipeline 碼 |
| U15 | `e9a-dse-code/codes/U15.txt` | 15×145 | 0.8966 | 37–39 | 6,506 | 45 | 60 | layer 全部重疊 |
| G14 | `e9a-dse-code/codes/G14.txt` | 14×144 | 0.9028 | 40–42 | – | 42 | 56 | **不是 girth 8**：剩 7 個 6-cycle orbits |
| G12 | `e9a-dse-code/codes/G12.txt` | 12×142 | 0.9155 | 45–48 | – | 36 | 48 | **不是 girth 8**：剩 167 個 6-cycle orbits |

初步 waterfall（u8，BSC，RBER@FER 1e-2）[測]：P22 1.165%、P20 1.036%、P18 0.910%、C4-orth 0.787%、C4 0.783%。

重點：碼率 ≤0.878 時可做到「每 cycle 一層、D=4 也沒有 stall」；P20 在 D=4 的週期與 C4-orth 相同（20），但 row weight 只有 30。
CL2（每 cycle 4 columns）的 cycles/iter 約為 ceil(nb/4)+2：C4 39、P18 39、P20 40、P22 40。
若 E9b 要先挑一個非 0.89 的碼合成，建議 **P20**（max row weight 30）。mb=17、D=4 做不到 17 cycles（girth 8 失敗，剩 65 個 6-cycle orbits）；mb=16 做不到 18 cycles。
