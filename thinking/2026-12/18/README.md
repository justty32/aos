# proto8 討論紀錄：2026-12-18

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [llm-proxy-shape-1218](llm-proxy-shape-1218/README.md) | cost-llm-1217 的 13～19 照「llm-proxy 一個物件、兩種身分（agent、llm kernel）」重對：沒有要重裁的，十三處換說法、五樣要補；公司那台已經是一個物件、只差帶上 llm；合起來的樣子、架的程式、邊緣 33～42；四題 12-18 都裁了（照推薦），施工在線 llm-carry-1218 |
| [ext-facet-1218](ext-facet-1218/README.md) | 物件的面向與協議：本體清單 "ext" 列了的同名子夾就是面向夾，協議從登記起算，`aos exec X eca …` 與 `aos exec X/eca …` 是同一件事；十題 12-18 全照建議裁了、同一天施工完（掛載的節點夾長面向小夾與 `.exec`、`.sock` 連結；規範新檔 `base/ext/aspect.md`；`aos` 對面向夾多說一句怎麼打）；exec-real-1217 的「`aos` 指令那一半」先放著；活樹要重裝重掛才看得到 |
| [call-abi-1218](call-abi-1218/README.md) | 統一的呼叫介面與宣告格式：以 exec、req 為底，物件身上放一份宣告 `.decl`（檔或夾，登記＝放一個檔），鍵沿用 `.cost` 的寫法，欄位全部可省、最小就是 help 的一列；十二題 12-18 都裁了（第 6 題 `aos call` 兩邊都答就報錯，其餘照建議），同一天在線 call-abi 做完：規範、`aos decl`（含 `--check`）、本體自己寫 `.decl/`、掛載的連結、工具 `aos_decl`／`aos_call` 都交了，沒 push、沒重裝；施工紀錄在 11 |
| [llm-carry-1218](llm-carry-1218/README.md) | 照 llm-proxy-shape-1218 施工的紀錄：agent 帶得上 llm kernel（X ext add llm）、流水線的按鈕與通知、一行架好的 llm-setup、規範兩棵樹（as-llm、queue、impl 改成夾）都進 repo，暫存樹用假模型驗、另一隻獨立審過；活樹沒動，等換版、他在座；通知要不要每次新對話等他說 |
| [idle-agent-1218](idle-agent-1218/README.md) | 閒著的 agent 怎麼變便宜（起因：問撐不撐得住一千隻）：kernel 替它守行程與入口、像 socket activation 有事才起；每隔一段時間醒來看一次（proto8 的樣子）；他說兩個都記下來，沒裁、沒派 |
| [eca-override-1218](eca-override-1218/README.md) | eca 預設覆寫接手夾：B 段 patch、筆記、審查與待裁決定，給家機週末接手 |
| [eca-interject](eca-interject.md) | eca 畫面關著時中途插話的可行性：走 claude -p 的 stream-json 輸入、stdin 不關，待一次 haiku 實測（opus 研究、只讀） |
| [decl-version-1218](decl-version-1218.md) | 宣告與實作對不上時 C（.h／.a）、C++（virtual class、COM）、Go（interface、一致性測試）各怎麼處理，放到 aos 的想法：自己宣稱、形狀檢查、他觀記錄與一致性測試三層；他說先記下來統一思考，沒裁 |
| [portable-updatable-1218](portable-updatable-1218.md) | portable 與 updatable 拿前人的坑對照：連結＝ELF rpath（home 外寫 $AOS_HOME/…、.exec 改成讀它的小程式）、跟上新預設＝Debian conffile（留當初的樣子做三方比對），他認了這兩個方向；版本握手（zlib）跟 .decl 一起談；條文沒擬 |
| [proc-river-1218](proc-river-1218.md) | 接 722 段：aos 的終極用途（RSI 網路、把 LLM 蒸餾成人懂、可控、便宜的程式）、公開時五個賣點與「一切取決於你」；無始無終的 proc 用視角取視窗、狀態差當梯度；窗口對照 RL 的 TD、時間抽象、分叉重跑；都沒裁 |
| [why-unix-plan9-1218](why-unix-plan9-1218.md) | 他說 aos 用 unix＋plan9 當基底是工程取捨、為了求快：LLM 熟、最大公約數與現成工具、人和笨模型好懂；後兩條以後會變，不然他會從零用 lisp／lua／python |
