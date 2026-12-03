# proto8 討論紀錄：2026-12-03

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [一晚上的想法-1203](一晚上的想法-1203.md) | 早（公司）：使用者一晚上的想法，三段原話只記不評：自身所在（一個 unix 路徑）、周遭＝namespace、動態靜態用 aos proc 介面標示、認知三分（`X/.aos/decl` 宣稱／`self/.aos/odecl` 自己的看法／客觀只能看它跑）、鴨子型別、自由（可只做一部分，後果自擔）、要進主要架構就必須有介面、宣告就被相信出事自擔；先 agent 後 kernel |
| [五層介面規劃-1203](五層介面規劃-1203.md) | 午（公司）：使用者「派fable去思考一下…規劃好agent介面、kernel介面、aos proc介面、aos的元介面、aos的介面的介面」；fable 擬（**全【擬】**，除了引用的「定」）：元介面管物件的 `.aos/` 怎麼擺、介面的介面管介面定義夾怎麼擺（不合併）、aos proc 必須只有 `X/.aos/proc` 走得進活的 `/proc/<PID>`、agent 必須 `X/.aos/agent/use/say` 能執行（主架構再加四樣，agent-sock-1202 幾乎已符合）、kernel 必須 `K/.aos/kernel/exec`；分辨一次 stat 約 1.4 µs，起 sh 約 1.6 ms／Python 約 29 ms；五頁 artifact：總覽 https://claude.ai/artifact/RbZR9QnQ2kc6zYZTjEj8qJ （源檔 `proto9/docs/pages/interfaces-1203/`） |
| [五層介面待定-1203](五層介面待定-1203.md) | 上一份要使用者定的 18 題（12 題＋對照後加 6 題），各附推薦與後果；前三：元介面與介面的介面的讀法與要不要分兩個、agent 掛在哪、agent 主架構必須幾樣；Q12.1 幾乎已答、Q1／Q9／Q12.2 半答 |
| [五層介面對照1125-1203](五層介面對照1125-1203.md) | 下午：fable 拿規劃對 11-25 aos proc 草稿與之後的【定】：沒有嚴重衝突，中 3（狀態格式改純文字為主、daemon 併進 kernel 名冊 `K/.aos/kernel/procs/`、元介面 11-26 已定義）、小 5、漏 10；規劃已照改（頂端「12-03 下午修訂」） |
