# proto8 討論紀錄：2026-12-03

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [一晚上的想法-1203](一晚上的想法-1203.md) | 早（公司）：使用者一晚上的想法，三段原話只記不評：自身所在（一個 unix 路徑）、周遭＝namespace、動態靜態用 aos proc 介面標示、認知三分（`X/.aos/decl` 宣稱／`self/.aos/odecl` 自己的看法／客觀只能看它跑）、鴨子型別、自由（可只做一部分，後果自擔）、要進主要架構就必須有介面、宣告就被相信出事自擔；先 agent 後 kernel。下午第 4～7 段：元表＝元介面，最後定在 `zzz/.aos/.meta/`（第 6 段一度改成跟 `.aos` 並排，第 7 段「全面放回.aos底下」）、「介面的介面」沒意義、問 JSON Schema 與 Lua class；**裁定**：`.aos/agent`、`.aos/kernel` 可用，odecl 先不做，`AOS_SELF`＝個體自己視角中放著針對自己的 ctl／state 的地方，動態就看 `.aos/proc`，iface 改叫 schema 配 JSON Schema 工具，先不管版本，其餘照推薦 |
| [五層介面規劃-1203](五層介面規劃-1203.md) | 午（公司）：使用者「派fable去思考一下…規劃好agent介面、kernel介面、aos proc介面、aos的元介面、aos的介面的介面」；fable 擬（**全【擬】**，除了引用的「定」）：元介面管物件的 `.aos/` 怎麼擺、介面的介面管介面定義夾怎麼擺（不合併）、aos proc 必須只有 `X/.aos/proc` 走得進活的 `/proc/<PID>`、agent 必須 `X/.aos/agent/use/say` 能執行（主架構再加四樣，agent-sock-1202 幾乎已符合）、kernel 必須 `K/.aos/kernel/exec`；分辨一次 stat 約 1.4 µs，起 sh 約 1.6 ms／Python 約 29 ms；五頁 artifact：總覽 https://claude.ai/artifact/RbZR9QnQ2kc6zYZTjEj8qJ （源檔 `proto9/docs/pages/interfaces-1203/`） |
| [五層介面待定-1203](五層介面待定-1203.md) | （標題已改「裁定結果」）18 題 12-03 傍晚全裁定：跟推薦不同的 Q1、Q5、Q11、Q18（元介面＝`.meta`、「介面的介面」不用、iface→schema、odecl 先不做、不管版本），使用者點名 Q2、Q7、Q8、Q10，其餘十題照推薦；「沒列成題的小事」仍【擬】 |
| [五層介面對照1125-1203](五層介面對照1125-1203.md) | 下午：fable 拿規劃對 11-25 aos proc 草稿與之後的【定】：沒有嚴重衝突，中 3（狀態格式改純文字為主、daemon 併進 kernel 名冊 `K/.aos/kernel/procs/`、元介面 11-26 已定義）、小 5、漏 10；規劃已照改（頂端「12-03 下午修訂」） |
