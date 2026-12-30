# LDPC-Study

以 TLC/QLC NAND 為目標的 LDPC 解碼硬體研究。從 [00-overview.md](00-overview.md) 開始看。

**先看 [進度總結 STATUS.md](STATUS.md)**（2026-12-30）。目前的選型見 [總覽 §1](00-overview.md)（E9c 選型，經 [E11](experiments/e11-pnr/REPORT.md) 佈局繞線與 [E13](experiments/e13-close/REPORT.md)–[E15](experiments/e15-route/REPORT.md) RTL 補完與時序修正），上板步驟見 [E10](experiments/e10-fpga-floor/HANDOFF.md)，進度與待決定事項見 [ROADMAP.md](ROADMAP.md)。

- `rtl/`：解碼子系統、輸出介面與 encoder 的 RTL 與測試
- `research/`：主題報告
- `sim/`：模擬器、碼、合成的 TLC/QLC 通道
- `experiments/`：各實驗的報告、程式與資料
- `benchmark/`：benchmark v1 規格與執行程式
- `dse/`：參數空間與共用結果格式
- `papers/`：文獻清單、查核與 NAND 參考資料
- `results/`：交叉驗證資料

```bash
cd sim
g++ -O3 -march=native -ffast-math -std=c++17 -pthread -o ldpcsim ldpcsim.cpp
python3 channels.py          # 需要 numpy、scipy
./ldpcsim sim --code codes/C4.txt --chan file --dmc channels/tlc_CSB_g_r3_0.0160.dmc \
  --dec nms --qm 4 --qp 6 --amp 7 --iters 20
```

通道是合成模型，不是任何元件的量測資料。
