原話補錄：12-17～12-21 散在 thinking 裡、還沒進原話檔的深聊搬進 aos-原話，第 729～750 段（港口、流水線上的員工、12-18 晚 .decl 與 C .h、終極用途、為何 unix＋plan9、12-19 對 fable／astra 的回應、12-20 decl／信任／視角／招牌與框架、資源框架、12-21 decl 重點是說明）；決策與指令沒搬。

# quotes-catchup-1221：補錄原話

← [12-21](../README.md)｜原話入口 [aos-原話](../../../quotes/aos-原話/README.md)

依據：他 12-21「我記得thinking中有一些原話，沒有被放進thinking/quote」（alt 轉派）；12-20 交接說 decl-trust-view-1220 的原話要讓 agent 搬。

## 怎麼做的

- 候選：sol3 掃 12-15～12-18、sol4 掃 12-19～12-21（他說可多隻 sol 同時搬），各列出原話檔沒有的引文；opus 另外 grep 長引文與引用框補漏（sol3 漏了 decl-version-1218 第 51、77、98 行）。12-15、12-16 窗口當時已記到第 721 段，這次沒有新的。
- 判：照 aos-原話 README「收什麼」那一題；拿不準的照 alt 交代當決策、不搬。
- 寫：引文由腳本從出處原樣取出（「」之間或 `> ` 之後），`quotes-put` 帶 expect 逐段接，每段讀回逐字比對；之後另驗每段都是出處的子字串。`quotes check` 0 問題。先在複本上跑過一次。
- 分件：第 725 段起接到 738，新開第 739 段起、第 749 段起；README 表的日期欄改成實際範圍。濃縮版不動（README 說那是窗口收工時寫的）。

## 搬了哪些

| 段 | 日期、地點 | 出處 |
|---|---|---|
| 729 | 12-17 公司 | 17/link-sandbox-1217/08-裁決.md（港口集裝箱） |
| 730 | 12-17 公司 | 17/cost-llm-1217/14-流水線上的員工.md |
| 731～741 | 12-18 家機 | 18/decl-version-1218.md 第 9、10、11、51、63、75、76、77、81、91、98 行（同一串深聊） |
| 742、743 | 12-18 家機 | 18/proc-river-1218.md 第 13、23 行 |
| 744 | 12-18 家機 | 18/why-unix-plan9-1218.md |
| 745 | 12-19 家機 | 19/think-1219/he-1219.md |
| 746～748 | 12-20 家機 | 20/decl-trust-view-1220/原話.md 三段 |
| 749 | 12-20 家機 | 20/decl-trust-view-1220/資源框架.md 第一段 |
| 750 | 12-21 公司 | 21/decl-wave2-1221/README.md 第 13 行 |

地點：12-18 晚那幾份出處沒寫地點，照 commit 時間（22:05～23:16、當天已下班關樹）記家機；12-19 是週六，同日 723 段也是家機。

## 判成決策、沒搬的

- 12-20 發佈與作業系統.md 四句（1/1 發佈、寒酸、聖誕節、獨創性）：是問題與擔心，深的是窗口的回答。
- 12-20 資源框架.md 第二句「是的，cost太粗糙了…」：指令。
- 12-20 res-kernel-1220 eca kernel 的設計兩句、「拋磚引玉」一句：濃縮不丟東西。
- 12-21 「我們有說：你一定要全部0…放寬吧」「把aos decl --check這個功能刪掉。」：決策。
- 12-19 think-1219 對第二輪的裁決（walk、include、portable…）、「三位一體」「@1 @2」「aaa-x.y.z」等：裁決。
- 12-19 tg-line（管家接專線）、token-cost（fable 是架構師）、harden、tree：指令帶一句理由。
- 12-18 ext-facet（物件的擴充面向）、call-abi（統一呼叫介面）、eca-override（golang interface 一句）、idle-agent、portable-updatable 三句：提案或短句，拿不準。
- 12-17 港口出港時機、流水線「喔喔還有」、user-butler／user-attention／link-sandbox／win-root／cost-llm 其餘裁決、handbook、newcomer 小實驗、litellm proxy 分工：決策或指令。
- 12-15～12-16 spec 結構（主線支線、不互相引用、檔名與大小）、gpt-image、cost-decl、help-plan 等：決策或指令，濃縮版 12-15 已有。
- 12-20 decl-require、book-simple、size-rule、mail-v2、spec-zh-out 等，12-21 agent-clear、wca、qwen4 等：決策或指令。
