# proto8 討論紀錄：2026-12-15

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [界面結構施工-1215](界面結構施工-1215/README.md) | 照 12-14 界面結構六題的推薦整理 base、iface 兩夾：三份出處表進各夾、tooldef 做成第一個三位一體的夾（自己量自己答 ok）；已施工交件（412da06ca、a1b9ee4ff、529fc47b0、0b9e68399） |
| [aos指令施工-1215](aos指令施工-1215/README.md) | aos 指令先讀 `.aosm` 指路（meta 的 `"mapping"` 管 `.exec`／`.ls`／`.sock`）、req 回覆改成分框 o／e／x；分三段，審過、已交（3c3039a25、53950a36f、d3cc94356、條文 24db2e3e8）；整棵樹要一起換 |
| [換版施工-1215](換版施工-1215/README.md) | 換版改成同路徑重裝、aos9-up／down／switch 整套刪掉，改 aos-boot、aos-shutdown（安裝佈局 0.4.0）；公司這台已照操作單換完（9e3bd7c1d）；家機還沒換 |
| [aos-mount施工-1215](aos-mount施工-1215/README.md) | aos-mount 包 p9ft、install 只多裝 bin/aos-mount 與 lib/p9ft/；已交（e84b0cc44、b36c955b1），在活樹試過可用 |
| [spec-aos合併整理-1215](spec-aos合併整理-1215/README.md) | proto9/spec/aos 合併整理並改名 proto9/iface，裝成 `$AOS_HOME/iface/`（第一層只留節點會符合的介面與 other/）；三筆已交（28a2eb863、e2474358e、cc1b3fe92）；未決：公司這台要再重裝一次，照 08 短單 |
| [介面定義來源-1215](介面定義來源-1215/README.md) | `aos-mount --view` 的名字從 `$AOS_HOME/iface/` 與 `AOS_IFACE_DEFS` 找；計畫第二版，待再審、待做（條文接在合併整理之後） |
| [maigpt搬私有repo-1215](maigpt搬私有repo-1215/README.md) | wca 裡 MaiGPT 頁面那半搬進公司本機的私有 repo aos-maigpt（WSL 一份、Windows clone、GitHub 私有）、從 aos 刪掉留一行的計畫；審過（09）、照改完，等 wca 線收工再動手 |
