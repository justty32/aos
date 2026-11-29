# proto8 討論紀錄：2026-11-29

← [2026-11](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [pack欄位對照-1129](pack欄位對照-1129.md) | aos-daemon 的 proc 設定與 mini 各 kernel 設定逐欄對照（使用者經 main 說「做」）：28 欄裡相同 3、都有但不同 6、只有 daemon 11、只有 mini 8；daemon 從空的拼 `/`、mini 從主機 `/` 遮；兩種攔截用現有 `bind` 就能做，「一包套一包」daemon 還做不到；第 4 輪「指定幾個帶 `.aos` 的資料夾」翻成 daemon 的表、合併程式約 300～500 行【估】；**都還沒定**，八題等使用者 |
| [pack實驗-1129](pack實驗-1129.md) | 「資料夾＋資源限制→一包 kernel pack」小實驗（使用者經 main：「好，總之都先按照推薦」）：`proto9/experiments/pack-1129/` 的 `pack` 四種子層都經 aos-daemon 跑過、28 項測試全過；組一包 <40 ms、起一支 2.3 ms、overlay 開檔多 0.3 µs、約 12 MB、佔 1 層；意外：daemon 的 overlay 路徑上限 255 字、組包時疊包是蓋不是合、proc 裡不能再起一包；全是先照推薦的【擬】，新兩題等使用者 |
