# E11 獨立抽查
- `rt.cpp`：另寫的 router（依連線與 floorplan，不用 `gr.cpp`），並算切線下界：bounding box 跨過整條切線的 net 數對該線所有 track。下界與 router 無關，但只適用於該 floorplan 擺法。
- `run.py`：讀 E11 的 `pins.txt`／`info.json`（在 scratch，需先重跑 E11）。`sys_comb.py`：E9b 系統模型＋E11 輸入＋E12 新舊查表，輸出在 `sys_comb.txt`。
- 沒有重做：floorplan、單元 detailed routing、時序、功耗。connectivity 與 capacity 的假設沿用 E11。
