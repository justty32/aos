# proto8 討論紀錄：2026-12-01

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [不要inst格式-1201](不要inst格式-1201.md) | 使用者想到「不需要 inst 格式，shebang／腳本就好」→ 定共存 → 再定 **aos-run／aos-exec 先放著，根基是一般 `#!` 腳本與執行檔**（叫 kernel＝直接執行 `K/.aos/exec`；擱著的實驗留著不刪、不再補）；接著想「kernel 也可以直接是一支程式，`K CMD`」——好處（疊 kernel＝`K1 K2 CMD`、現成工具直接算 kernel）與五個邊緣（活的 kernel 要資料夾、配方是一包資料、資料夾不能執行、看說明得先執行、宣告沒處掛），**未定** |
