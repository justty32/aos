凍結：12-12 從 map/agent.md（入口）、map/agent/01-對照表-本體v0.1.0到v0.1.17.md 搬來，不再更新。原文整段照搬，只把連結的相對路徑改成從這一夾算起。

← 現行的出處 [map/agent.md](../agent.md)（以現行條號為鍵）｜規範 [agent.md](../../agent.md)

---

（以下原是 `map/agent.md`）

這份是 [agent.md](../../agent.md) 與四個擴充 [ext/goal.md](../../ext/goal.md)、[ext/compact.md](../../ext/compact.md)、[ext/tools-call.md](../../ext/tools-call.md)、[ext/as-kernel.md](../../ext/as-kernel.md) 的出處：UA 哪版哪條到新檔哪條、檔頭的需要、還開著的拿不準。本體有一部分句子現在在 [hook.md](../../hook.md)、[llm.md](../../llm.md)，那兩份每句的出處在 [map/hook.md](../hook.md)、[map/llm.md](../llm.md)。

UA＝[proto9/user-advice/20261207-aos呼叫格式.md](../../../../user-advice/20261207-aos呼叫格式.md) 條文區（執行中的本體在第 237～601 行）。

## 分件

| 分件 | 涵蓋的段 |
|---|---|
| [01-對照表-本體v0.1.0到v0.1.17](agent-本體v0.1.0到v0.1.17.md) | agent.md 的小節；對照表（UA 本體 v0.1.0～v0.1.17） |
| [02-對照表-本體v0.1.18起](agent-本體v0.1.18起.md) | 對照表（UA 本體 v0.1.18～v0.1.27） |
| [03-拿不準與需要](../agent/03-拿不準與需要.md) | 拿不準的；檔頭的需要（agent.md、ext/goal.md、ext/compact.md、ext/as-kernel.md、ext/tools-call.md） |

<a id="agentmd-的小節"></a>
<a id="對照表"></a>
<a id="拿不準的"></a>
<a id="檔頭的需要"></a>
<a id="agentmd"></a>
<a id="extgoalmd"></a>
<a id="extcompactmd"></a>
<a id="extas-kernelmd"></a>
<a id="exttools-callmd"></a>

---

（以下原是 `map/agent/01-對照表-本體v0.1.0到v0.1.17.md`）

map/agent 第 1 部分：agent.md 的小節，與對照表裡 UA 本體 v0.1.0～v0.1.17 那些列。
← [入口 map/agent.md](../agent.md)｜下一份 [02-對照表-本體v0.1.18起](agent-本體v0.1.18起.md)

## agent.md 的小節

| 小節 | 條號 |
|---|---|
| 對話：say、ask、listen、chat 與返回碼 | 1～6 |
| agent ctl 與 status | 7～12 |
| history 與 system | 13 |
| llm | 14～16 |
| tools | 17～18 |
| hook 與事件 | 19～25 |
| 停了再起、起別的 proc、cwd | 26～28（第27條搬去 ext/as-kernel，留空號與一句指路） |
| 擱著與重跑 | 29～34 |
| 發話者 --from | 35～37 |
| 用量 | 38～42 |
| 被停時還在等的 | 43～50 |
| 接上 timer | 51～55 |
| 接上 mail | 56～60 |
| 接上 ext | 61 |
| 給圖 | 62～66 |
| llm 的上限 | 67 |

四個擴充：goal 3 條、compact 12 條（另有沒編號的前言兩行）、tools-call 8 條、as-kernel 2 條。

## 對照表

| UA 版・條 | 新檔第幾條 | 備註 |
|---|---|---|
| 各版版頭的「依呼叫格式v0.0.x」「依proc規範v0.1.x」與括號裡的題目 | 檔頭／小節標題 | 依的版號改寫成檔頭「需要」；題目拿掉，小節標題是新取的 |
| 本體 v0.1.0 版頭（依呼叫格式v0.0.9，領域爲agent；本身是一個aos proc，有ctl stop、state、src） | 檔頭 | 「領域爲agent；本身是一個aos proc，有ctl stop、state、src」照留 |
| 本體 v0.1.0 第1條 say | 第1條 |  |
| 本體 v0.1.0 第2條 ask | 第2條 |  |
| 本體 v0.1.0 第3條 listen（含「它正在做一句話時又有人說話」、--queue 兩行） | 第3條 | 那兩行在 UA 是頂格（4格）沒編號，這裡縮排多兩格，算第3條（timer v0.1.0 第8條就是這樣引的） |
| 本體 v0.1.0 第4條 chat | 第4條 |  |
| 本體 v0.1.0 第5條 成敗 | 第5條 | 「返回碼4」那句不在 v0.1.0 原文，是 v0.1.17 第2條加的，去了 ext/tools-call 第2條 |
| 本體 v0.1.1 第1條 X agent ctl | 第7條 | 最後一行照 v0.1.9 末行改 |
| 本體 v0.1.1 第2條 X agent status | 第8條 |  |
| 本體 v0.1.2 history、system | 第13條 | 一版一條；system 那段縮排多兩格；「格式同下面llm的「一則」」指 llm.md 第3條 |
| 本體 v0.1.3 llm、呼叫llm | 第14條＋llm.md 第1、3、4條、第5條第1行 | 一版一條；「tools 在v0.1.4之前一律是空的 []」不搬（被 v0.1.4「呼叫llm時，stdin的tools就是各支的tooldef」換掉）。「是一個可呼叫的東西（根基）」「照呼叫格式」去了 llm.md 第1條第1行，stdin 兩行去了第3條，stdout 去了第4條，「返回碼：0表示回了；非0表示這次沒問成，原因在stdout」去了第5條第1行，「要接哪一家模型，由那個llm自己轉換」去了第1條第2行；llm、llm set、沒問成之後這一輪怎樣、ask／chat 不乾等留第14條 |
| 本體 v0.1.4 tools | 第17條 | 一版一條；「叫工具時，env多一個 AOS_AGENT_SELF」在這條 |
| 本體 v0.1.5 hook | 第19條＋hook.md 第1、3～11條 | 一版一條；hook 是什麼、AOS_HOOK_EVENT、事件 id 的規則、add／rm／ls／hook ls、只通知的、加 -b 的、被擋時 stdout 當理由，去了 hook.md（逐句見 map/hook.md）；"agent"、八個事件、before_ 保留給內建、任意指令的工具、被擋之後三種情形留第19條 |
| 本體 v0.1.6 emit | 第20條 | 一版一條；「事件id照v0.1.5的規則」現在指 hook.md 第3條 |
| 本體 v0.1.7 goal | ext/goal 第1條 | 擴充 goal |
| 本體 v0.1.8 第1條 ctl cancel | 第9條 |  |
| 本體 v0.1.8 第2條 ctl cancel <id> | 第10條 |  |
| 本體 v0.1.8 末兩行（被丟掉的話、cancelled 是內建事件名；沒編號） | 第11條 | 另成一條 |
| 本體 v0.1.9 第1段（接著原本體裡的history與設定）與三個子行 | 第26條 | 設定那一串裡的「goal」去了 ext/goal 第3條；「v0.1.11的cwd」照 v0.1.13 改 |
| 本體 v0.1.9 末行「v0.1.1那句…由kernel v0.1.4接上」 | 第7條最後一行 | 不另成條，直接把第7條那句改成現在算數的 |
| 本體 v0.1.10 agent也是kernel | ext/as-kernel 第1條 | 一版一條；主線第27條留空號 |
| 本體 v0.1.11 cwd；ws退場 | 不搬 | 被 v0.1.13 整條取代（v0.1.13 版頭「取代v0.1.11」）；「ws 退場、用 cwd」那半在第28條 |
| 本體 v0.1.12 第1條 goal 的 N | ext/goal 第2條 | 擴充 goal |
| 本體 v0.1.12 第2條 chat 1與3並存回3 | 第6條 |  |
| 本體 v0.1.12 第3條 ctl stop 時的 listen | 第43條 | 括號「chat裡等的也是」照 v0.1.27 第1條拿掉 |
| 本體 v0.1.13 cwd只歸kernel與proc | 第28條 | 一版一條 |
| 本體 v0.1.14 第1條 started | 第21條 |  |
| 本體 v0.1.14 第2條 before_tool 的 -b 能改參數 | 第22條＋hook.md 第9條第2行、第10條 | 「同一個事件上好幾支-b：照ls的順序一支接一支…任何一支擋下就停」去了 hook.md 第10條；「-b返回碼0時stdout不看，改不到」也是 hook.md 第9條第2行的出處（第22條照留、改指那條） |
| 本體 v0.1.14 第3條 任意指令的工具 | 第23條 |  |
| 本體 v0.1.15 第1條 round | 第29條＋llm.md 第6條 | 「llm用不到就不理」是 llm.md 第6條的出處之一（第29條照留、加注那條） |
| 本體 v0.1.15 第2條 llm 回3＝擱著 | 第30條＋llm.md 第5條第2、3行 | 「llm的返回碼3：收下了，還沒有答案（例如背後是人，見…）」去了 llm.md 第5條第2行，「llm的3有固定意思，別的失敗不要用3」去了第5條第3行；「這一輪擱著」與之後的（parked、用了3的後果、不併、ask、chat、返回碼3清單）留第30條 |
| 本體 v0.1.15 第3條 ctl retry | 第31條 |  |
| 本體 v0.1.15 第4條 擱著的輪算停著 | 第32條 |  |
| 本體 v0.1.15 第5條 assistant 那則帶 ids | 第33條＋llm.md 第6條 | 「llm用不到就不理」是 llm.md 第6條的出處之一（第33條照留、加注那條） |
| 本體 v0.1.15 第6條 停了再起（擱著的照樣擱著） | 第34條 |  |
| 本體 v0.1.16 第1條 --from | 第35條 |  |
| 本體 v0.1.16 第2條 沒寫 --from 時由發起端補 | 第36條 | 「hook、llm、人的殼沒有AOS_AGENT_SELF，不會自動帶」照原字在這條第三行；擴充 llm-self 換掉的就是這句 |
| 本體 v0.1.16 第3條 from 記在哪 | 第37條＋llm.md 第6條 | 「llm用不到就不理」是 llm.md 第6條的出處之一（第37條照留、加注那條） |
| 本體 v0.1.17 第1條 tools call | ext/tools-call 第1條 |  |
| 本體 v0.1.17 第2條 返回碼與stdout | ext/tools-call 第2條 | 「v0.1.0第5條從這版起多一句：返回碼4…」也在這條（改寫） |
| 本體 v0.1.17 第3條 各跑各的 | ext/tools-call 第3條 |  |
| 本體 v0.1.17 第4條 取消 | ext/tools-call 第4條 |  |
| 本體 v0.1.17 第5條 誰能call | ext/tools-call 第5條 |  |
| 本體 v0.1.17 第6條 before_tool、tool 的事件JSON | 第24條＋ext/tools-call 第6條 | 講「外面叫的」兩句（模型叫的與外面叫的事件一樣；外面叫的 id 由 agent 編、不重複）去了 ext/tools-call 第6條，其餘留第24條 |
| 本體 v0.1.17 第7條 tools ls -j | 第18條＋ext/tools-call 第8條 | 「原始碼上沒有call（原始碼v0.1.2只能看）」去了 ext/tools-call 第8條；「S agent tools ls -j 有」留第18條 |
