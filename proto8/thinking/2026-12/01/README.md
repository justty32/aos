# proto8 討論紀錄：2026-12-01

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [不要inst格式-1201](不要inst格式-1201.md) | 使用者想到「不需要 inst 格式，shebang／腳本就好」→ 定共存 → 再定 **aos-run／aos-exec 先放著，根基是一般 `#!` 腳本與執行檔**；接著「kernel 也可以直接是一支程式，`K CMD`」「這就代表他捨棄了這套介面」→ 讀成【擬】kernel＝能寫成 `K CMD` 用的東西，只是程式的 kernel 自己放棄 `.aos/` 介面；資料夾 kernel 的程式就是 `K/.aos/exec`；配方要不要出單檔版未談 |
