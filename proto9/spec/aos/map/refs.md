這份是總表：各規範檔裡的跨檔引用佔位（搬檔時寫的 `〔→<檔名>：<UA 的系列名與版號> 第N條〕`），12-08 照 `map/` 各對照表換成了什麼新條號、依據是哪一列、有問題的有哪些。

← [map](README.md)

## 引用的寫法（全夾統一）

挑的是換之前檔裡已經用得最多的寫法：系列名是英文結尾的，系列名與「第」之間空一格；系列名是中文結尾的，不空格（照現有的「agent・執行中的本體第14條」「hook介面第3條」「擴充goal第1條」）。使用者專區、安裝佈局照調度者給的樣子空一格（llm.md 原本已寫「使用者專區 開頭、第2條」）。

| 對象 | 寫法 |
|---|---|
| proc | `proc 第N條` |
| kernel | `kernel 第N條` |
| llm kernel | `llm kernel 第N條`；沒編號的寫 `llm kernel 開頭的「定位」` |
| timer、mail | `timer 第N條`、`mail 第N條` |
| tooldef | `tooldef 第N條` |
| agent 執行中的本體 | `agent・執行中的本體第N條` |
| agent 原始碼 | `agent・原始碼第N條` |
| hook介面、llm介面 | `hook介面第N條`、`llm介面第N條` |
| 使用者專區 | `使用者專區 第N條`；沒編號的寫 `使用者專區 開頭` |
| 安裝佈局 | `安裝佈局 第N條` |
| 擴充 | `擴充goal第N條`、`擴充tools-call第N條` |
| 指整個系列（佔位只寫版號，那版就是整個系列） | `<系列>規範`（照檔裡現有的「照proc規範」「kernel規範的exec」），例如 `timer規範` |
| 同一個系列好幾條 | `proc 第11、14條`、`agent・執行中的本體第10、11、32條`（系列名只寫一次） |

## 每一處

「依據」寫對方對照表的哪一列（`map/<檔>.md` 的「UA 版・條 → 新檔」）。共 122 個佔位（分在 99 行），加 README 1 行。

| 哪個檔 | 第幾條 | 原佔位 | 換成什麼 | 依據 |
|---|---|---|---|---|
| agent-src.md | 第2條 | 〔→proc：proc v0.1.5〕 | proc 第6條 | map/proc.md：v0.1.5 不認得的呼叫 → 第6條 |
| agent-src.md | 第5條 | 〔→kernel：kernel v0.1.5 第2條〕 | kernel 第5條 | map/kernel.md：v0.1.5 第2條 exec --cwd → 第5條 |
| agent-src.md | 第5條 | 〔→proc：proc v0.1.2 第2條〕 | proc 第8條 | map/proc.md：v0.1.2 第2條 cwd → 第8條 |
| kernel.md | 第29條 | 〔→agent：本體 v0.1.10〕 | agent・執行中的本體第27條 | map/agent.md：本體 v0.1.10 → 第27條 |
| kernel.md | 第33條 | 〔→agent：本體 v0.1.10〕 | agent・執行中的本體第27條 | 同上 |
| iface-check.md | 第1條 | （照〔→kernel：kernel v0.1.0（只收絕對路徑）〕那條認） | （照kernel 第9條認） | map/kernel.md：v0.1.0「exec與v0.1.1的add：只收絕對路徑」→ 第9條。**拿掉了「那條」兩字**（見有問題的第 9 項） |
| iface-check.md | 第6條 | 〔→kernel：kernel v0.1.0 第1條〕 | kernel 第1條 | map/kernel.md：v0.1.0 第1條 exec（AOS_PROC_SELF 在這條）→ 第1條 |
| iface-check.md | 第6條 | 〔→agent：本體 v0.1.4（AOS_AGENT_SELF）〕 | agent・執行中的本體第17條 | map/agent.md：本體 v0.1.4 tools → 第17條（「叫工具時，env多一個 AOS_AGENT_SELF」在這條） |
| hook.md | 第12條 | 〔→proc：proc v0.1.4 第2、5條〕 | proc 第11、14條 | map/proc.md：v0.1.4 第2條 → 第11條、第5條 → 第14條 |
| mail.md | 檔頭 | 由執行中的本體〔→agent：本體 v0.1.25〕接上 | 由agent・執行中的本體第56～60條接上 | map/agent.md：本體 v0.1.25 第1～5條 → 第56～60條（v0.1.24 第4條也併在第59條）。**「執行中的本體」併進引用**（見有問題的第 9 項） |
| mail.md | 開頭 | say的from（〔→agent：本體 v0.1.16〕） | agent・執行中的本體第35條 | map/agent.md：本體 v0.1.16 第1條 --from → 第35條（「from是讓…要另外回覆（例如寄信）的人知道是誰說的」在這條） |
| mail.md | 第1條 | 〔→agent：本體 v0.1.16 第2條〕 | agent・執行中的本體第36條 | map/agent.md：本體 v0.1.16 第2條 → 第36條 |
| mail.md | 第4條 | 〔→kernel：kernel v0.1.8〕 | kernel 第30條 | map/kernel.md：v0.1.8 第1條 → 第30條（kernel 拿掉結束的 proc 留下的 .sock） |
| mail.md | 第4條 | 〔→agent：本體 v0.1.25 第3條〕 | agent・執行中的本體第58條 | map/agent.md：本體 v0.1.25 第3條 → 第58條 |
| mail.md | 第4條 | 〔→proc：proc v0.1.4 第2條〕 | proc 第11條 | map/proc.md：v0.1.4 第2條 → 第11條（「自己執行叫起來的行程…不記log」） |
| mail.md | 第5條 | （〔→kernel：kernel v0.1.4〕的wake、start） | （kernel 第23條的wake、第22條的start） | map/kernel.md：v0.1.4 第3條 sleep、wake → 第23條；第2條 start → 第22條。**多了「第22條」幾個字**（見有問題的第 9 項） |
| mail.md | 第5條 | 〔→proc：proc v0.1.4 第2、5條〕 | proc 第11、14條 | map/proc.md：v0.1.4 第2、5條 → 第11、14條 |
| mail.md | 第7條 | 〔→kernel：kernel v0.1.0（只收絕對路徑那條）〕 | kernel 第9條 | map/kernel.md：只收絕對路徑 → 第9條 |
| mail.md | 第9條 | 〔→ext/goal：本體 v0.1.7〕 | 擴充goal第1條 | map/agent.md：本體 v0.1.7 goal → ext/goal 第1條（goal 用 emit 發事件在這條） |
| mail.md | 第9條 | 〔→agent：本體 v0.1.16 第2條〕 | agent・執行中的本體第36條 | map/agent.md：本體 v0.1.16 第2條 → 第36條 |
| mail.md | 第10條 | 〔→agent：本體 v0.1.6〕 | agent・執行中的本體第20條 | map/agent.md：本體 v0.1.6 emit → 第20條 |
| mail.md | 第10條 | 〔→ext/tools-call：本體 v0.1.17 第5條〕 | 擴充tools-call第5條 | map/agent.md：本體 v0.1.17 第5條 → ext/tools-call 第5條 |
| mail.md | 第11條 | 〔→proc：proc v0.1.4 第8條〕 | proc 第17條 | map/proc.md：v0.1.4 第8條 子領域的log → 第17條 |
| mail.md | 第11條 | 〔→proc：proc v0.1.4 第2、5條〕 | proc 第11、14條 | map/proc.md |
| mail.md | 第11條 | 〔→proc：proc v0.1.4 第6條〕 | proc 第15條 | map/proc.md：v0.1.4 第6條 不放進log → 第15條 |
| mail.md | 成敗 | 〔→agent：本體 v0.1.1〕 | agent・執行中的本體第8條 | map/agent.md：本體 v0.1.1 第2條 status → 第8條（「agent的指令一律不往stderr印東西」在這條） |
| timer.md | 檔頭 | 由執行中的本體〔→agent：本體 v0.1.19 第1～5條〕接上 | 由agent・執行中的本體第51～55條接上 | map/agent.md：本體 v0.1.19 第1～5條 → 第51～55條。**「執行中的本體」併進引用**（同 mail.md 檔頭） |
| timer.md | 第2條 | 〔→kernel：kernel v0.1.0（只收絕對路徑那條）〕 | kernel 第9條 | map/kernel.md |
| timer.md | 第2條 | 名字照事件id的規則（〔→agent：本體 v0.1.5〕） | hook介面第3條 | map/agent.md：本體 v0.1.5 → 第19條＋hook.md；map/hook.md：事件 id 的規則 → hook.md 第3條 |
| timer.md | 第4條 | cwd（〔→agent：本體 v0.1.13〕） | agent・執行中的本體第28條 | map/agent.md：本體 v0.1.13 → 第28條 |
| timer.md | 第4條 | （同工具，〔→agent：本體 v0.1.4〕） | agent・執行中的本體第17條 | map/agent.md：本體 v0.1.4 → 第17條 |
| timer.md | 第4條 | 〔→agent：本體 v0.1.16 第2條〕 | agent・執行中的本體第36條 | map/agent.md |
| timer.md | 第5條 | started（〔→agent：本體 v0.1.14〕） | agent・執行中的本體第21條 | map/agent.md：本體 v0.1.14 第1條 started → 第21條 |
| timer.md | 第6條 | 〔→ext/goal：本體 v0.1.7〕 | 擴充goal第1條 | map/agent.md：本體 v0.1.7 → ext/goal 第1條 |
| timer.md | 第7條 | 〔→proc：proc v0.1.4 第2、3、8條〕 | proc 第11、12、17條 | map/proc.md：v0.1.4 第2、3、8條 → 第11、12、17條 |
| timer.md | 第7條 | 〔→proc：proc v0.1.4 第5條〕 | proc 第14條 | map/proc.md |
| timer.md | 第7條 | 〔→proc：proc v0.1.4 第6條〕 | proc 第15條 | map/proc.md |
| timer.md | 第8條 | 〔→agent：本體 v0.1.0 第3條〕 | agent・執行中的本體第3條 | map/agent.md：本體 v0.1.0 第3條（含「下次問模型前加進去」、--queue）→ 第3條 |
| timer.md | 第8條 | 有擱著的輪（〔→agent：本體 v0.1.15〕） | agent・執行中的本體第30條 | map/agent.md：本體 v0.1.15 第2條 擱著 → 第30條 |
| timer.md | 第8條 | 照〔→agent：本體 v0.1.15〕自己開新的一輪 | agent・執行中的本體第30條 | 同上（「之後的話自己開新的一輪」在第30條） |
| timer.md | 第10條 | 〔→agent：本體 v0.1.6〕 | agent・執行中的本體第20條 | map/agent.md |
| timer.md | 第10條 | 〔→ext/tools-call：本體 v0.1.17〕 | 擴充tools-call第5條 | map/agent.md：本體 v0.1.17 第5條 誰能call → ext/tools-call 第5條（見有問題的第 6 項） |
| proc.md | 第5條 | 〔→agent：本體 v0.1.12 第3條〕 | agent・執行中的本體第43條 | map/agent.md：本體 v0.1.12 第3條 → 第43條 |
| proc.md | 第10條 | 名字照〔→agent-src：原始碼 v0.1.3（找檔規則）〕： | 名字照agent・原始碼第4條的找檔規則： | map/agent-src.md：原始碼 v0.1.3（擺法＋找檔規則）→ 第4條。**補了「的找檔規則」**（第4條還有擺法，要說清楚借的是哪一段） |
| proc.md | 第11條 | 〔→agent：本體 v0.1.1 第2條〕 | agent・執行中的本體第8條 | map/agent.md：本體 v0.1.1 第2條 → 第8條 |
| llm.md | 第5條 | 見〔→user：使用者專區 v0.1.0〕 | 見使用者專區 第2條 | map/user.md：v0.1.0 第2條 brain → 第2條（回3的就是 brain） |
| llm.md | 第7條 | 〔→llm-kernel：llm kernel v0.1.2〕 | llm kernel 第11條 | map/llm-kernel.md：v0.1.2 第1條 usage → 第11條 |
| ext/llm-self.md | 檔頭 | 〔→agent：本體 v0.1.16 第2條〕 | agent・執行中的本體第36條 | map/agent.md：本體 v0.1.16 第2條 → 第36條（那一句在第三行，已對過）。前後的空格 12-08 檢查後拿掉（見有問題的第 10 項） |
| ext/llm-self.md | 第1條 | 〔→agent：本體 v0.1.4〕 | agent・執行中的本體第17條 | map/agent.md：本體 v0.1.4 → 第17條（「叫工具時，env多一個 AOS_AGENT_SELF」，已對過） |
| ext/llm-self.md | 第2條 | 〔→agent：本體 v0.1.16 第2條〕 | agent・執行中的本體第36條 | 同檔頭 |
| ext/tools-call.md | 第3條 | 〔→proc：proc v0.1.3 第2條〕 | proc 第5條 | map/proc.md：v0.1.3 第2條 → 第5條 |
| ext/tools-call.md | 第3條 | 〔→kernel：kernel v0.1.6〕 | kernel 第3條 | map/kernel.md：v0.1.6 kill 先讓它自己停 → 第3條 |
| ext/compact.md | 第4條 | 〔→proc：proc v0.1.4 第5條〕 | proc 第14條 | map/proc.md |
| ext/compact.md | 第8條 | 用timer（〔→timer：timer v0.1.0〕） | 用timer（timer 第2條） | map/timer.md：v0.1.0 第2條 add → 第2條（見有問題的第 6 項） |
| ext/compact.md | 第10條 | 身體是人腦（〔→user：使用者專區 v0.1.0〕） | 身體是人腦（使用者專區 開頭） | map/user.md：v0.1.0 開頭「人不另做一種東西…把U的llm換成人腦B」→ 檔頭下（不編號） |
| user.md | 第1條 | 〔〔→agent：本體 v0.1.3〕〕 | 〔agent・執行中的本體第14條〕 | map/agent.md：本體 v0.1.3 → 第14條（llm set 留在這條） |
| user.md | 第1條 | 〔→kernel：kernel v0.1.0（只收絕對路徑那條）〕 | kernel 第9條 | map/kernel.md |
| user.md | 第2條 | 〔→agent：本體 v0.1.15〕：這一輪擱著 | agent・執行中的本體第30條 | map/agent.md：本體 v0.1.15 第2條 → 第30條 |
| user.md | 第2條 | "round"（〔→agent：本體 v0.1.15〕） | agent・執行中的本體第29條 | map/agent.md：本體 v0.1.15 第1條 round → 第29條 |
| user.md | 第2條 | 〔〔→agent：本體 v0.1.0 第3條〕〕 | 〔agent・執行中的本體第3條〕 | map/agent.md |
| user.md | 第3條 | from（〔→agent：本體 v0.1.16〕） | agent・執行中的本體第35條 | map/agent.md：本體 v0.1.16 第1條 → 第35條（見有問題的第 6 項） |
| user.md | 第3條 | 〔〔→agent：本體 v0.1.2〕〕 | 〔agent・執行中的本體第13條〕 | map/agent.md：本體 v0.1.2 history → 第13條 |
| user.md | 第3條 | 〔同〔→agent：本體 v0.1.0〕的say〕 | 〔同agent・執行中的本體第1條的say〕 | map/agent.md：本體 v0.1.0 第1條 say → 第1條 |
| user.md | 第3條 | 〔〔→agent：本體 v0.1.15〕〕（answer→retry） | 〔agent・執行中的本體第31條〕 | map/agent.md：本體 v0.1.15 第3條 ctl retry → 第31條 |
| user.md | 第3條 | 〔同〔→agent：本體 v0.1.0 第5條〕的3〕 | 〔同agent・執行中的本體第5條的3〕 | map/agent.md |
| user.md | 第3條 | 〔〔→agent：本體 v0.1.8〕、…〕 | 〔agent・執行中的本體第10、11、32條〕（兩個佔位併寫） | map/agent.md：本體 v0.1.8 第2條 ctl cancel <id> → 第10條、末兩行（listen 拿到 cancelled）→ 第11條（見有問題的第 6 項） |
| user.md | 第3條 | 〔…、〔→agent：本體 v0.1.15 第4條〕〕 | （同上一列） | map/agent.md：本體 v0.1.15 第4條 → 第32條 |
| user.md | 第4條 | 〔〔→agent：本體 v0.1.0〕、…〕 | 〔agent・執行中的本體第1、2、35條〕（兩個佔位併寫） | map/agent.md：本體 v0.1.0 第1、2條 say、ask → 第1、2條 |
| user.md | 第4條 | 〔…、〔→agent：本體 v0.1.16〕〕 | （同上一列） | map/agent.md：本體 v0.1.16 第1條 --from → 第35條 |
| user.md | 第4條 | 〔→agent：本體 v0.1.16 第2條〕 | agent・執行中的本體第36條 | map/agent.md |
| user.md | 第5條 | 〔〔→home：安裝佈局 v0.1.0〕〕 | 〔安裝佈局 第2條〕 | map/home.md：v0.1.0 $AOS_HOME/bin/ → 第2條 |
| user.md | 第6條 | 照〔→proc：proc v0.1.4〕：往stderr印；不記話與答案的內容 | 照proc 第11、15條： | map/proc.md：v0.1.4 第2條 內容（往stderr印）→ 第11條、第6條 不放進log → 第15條（見有問題的第 6 項） |
| user.md | 第6條 | 照〔→agent：本體 v0.1.3〕沒問成 | agent・執行中的本體第14條 | map/agent.md：本體 v0.1.3 → 第14條（沒問成之後停下留在這條） |
| user.md | 第7條 | 〔→agent：本體 v0.1.15 第5條〕 | agent・執行中的本體第33條 | map/agent.md：本體 v0.1.15 第5條 → 第33條 |
| user.md | 成敗 | 〔同〔→kernel：kernel v0.1.0〕、…〕 | 〔同kernel 第7條、agent・執行中的本體第8條〕 | map/kernel.md：v0.1.0「kernel的指令一律不往stderr印東西」→ 第7條 |
| user.md | 成敗 | 〔…、〔→agent：本體 v0.1.1〕〕 | （同上一列） | map/agent.md：本體 v0.1.1 第2條 → 第8條 |
| eca.md | 第5條 | 〔→ext/tools-call：本體 v0.1.17〕 | 擴充tools-call第1條 | map/agent.md：本體 v0.1.17 第1條 tools call → ext/tools-call 第1條 |
| llm-kernel.md | 定位 | 〔→proc：proc v0.1.4（log）〕 | proc 第10～18條 | map/proc.md：v0.1.4 第1～9條 → 第10～18條（同 kernel 第27條的寫法） |
| llm-kernel.md | 第3條 | 〔→agent：本體 v0.1.15 第1條〕 | agent・執行中的本體第29條 | map/agent.md |
| llm-kernel.md | 第3條 | 〔→agent：本體 v0.1.16 第2條〕 | agent・執行中的本體第36條 | map/agent.md |
| llm-kernel.md | 第4條 | 〔→proc：proc v0.1.3 第2條〕 | proc 第5條 | map/proc.md |
| llm-kernel.md | 第4條 | 〔→kernel：kernel v0.1.6（kill）〕 | kernel 第3條 | map/kernel.md |
| llm-kernel.md | 第12條 | 〔→proc：proc v0.1.4 第5條〕 | proc 第14條 | map/proc.md |
| llm-kernel.md | 第12條 | 〔→proc：proc v0.1.4 第8條〕 | proc 第17條 | map/proc.md |
| agent.md | 第7條 | 〔→kernel：kernel v0.1.4 第2、3條〕 | kernel 第22、23條 | map/kernel.md：v0.1.4 第2條 start → 第22條、第3條 sleep、wake → 第23條 |
| agent.md | 第12條 | 〔→proc：proc v0.1.2 第1條〕（第一行） | proc 第7條 | map/proc.md：v0.1.2 第1條 ctl pause、ctl resume → 第7條 |
| agent.md | 第12條 | 〔→proc：proc v0.1.2 第1條〕（最後一行） | proc 第7條 | 同上 |
| agent.md | 第16條 | 〔→llm-kernel：llm kernel v0.1.0 第5條〕、〔→llm-kernel：llm kernel v0.1.3 第3條〕 | llm kernel 第5、17條（兩個佔位併寫） | map/llm-kernel.md：v0.1.0 第5條 返回碼 → 第5條、v0.1.3 第3條 被擋下回5 → 第17條 |
| agent.md | 第17條 | 合tooldef介面（〔→tooldef：tooldef v0.1.0〕） | tooldef 第1、2條 | map/tooldef.md：v0.1.0 第1、2條 → 第1、2條（tooldef 只有這一版、這兩條） |
| agent.md | 第22條 | 〔→proc：proc v0.1.4 第2、5條〕 | proc 第11、14條 | map/proc.md |
| agent.md | 第26條 | 〔→kernel：kernel v0.1.4 第2、3條〕的start、wake | kernel 第22、23條 | map/kernel.md |
| agent.md | 第27條 | 〔→kernel：kernel v0.1.0～v0.1.5〕 | kernel 第1、2、4～9、11～20、22～27條 | map/kernel.md「新檔每一條的來處」：v0.1.0～v0.1.5 ＝ 1、2、4～9、11～20、22～27（見有問題的第 3 項）。**12-08 檢查後改成整份「kernel規範」、不列條號**（使用者第 213 段） |
| agent.md | 第27條 | AOS_KERNEL（〔→kernel：kernel v0.1.5 第1條〕） | kernel 第4條 | map/kernel.md：v0.1.5 第1條 → 第4條 |
| agent.md | 第27條 | 〔→kernel：kernel v0.1.4 第4條〕的「kernel停時」 | kernel 第24條 | map/kernel.md：v0.1.4 第4條 → 第24條 |
| agent.md | 第28條 | 〔→proc：proc v0.1.2 第2條〕的cwd | proc 第8條 | map/proc.md |
| agent.md | 第28條 | 本體夾（〔→kernel：kernel v0.1.5 第2條〕） | kernel 第5條 | map/kernel.md |
| agent.md | 第28條 | 〔→kernel：kernel v0.1.5 第2條〕「target自己的規範…」（最後一行） | kernel 第5條 | map/kernel.md（見有問題的第 1 項）。**12-08 檢查後拿掉了後面落空的括號** |
| agent.md | 第35條 | 〔→kernel：kernel v0.1.0（只收絕對路徑那條）〕 | kernel 第9條 | map/kernel.md |
| agent.md | 第38條 | 〔→llm-kernel：llm kernel v0.1.2 第1條〕 | llm kernel 第11條 | map/llm-kernel.md：v0.1.2 第1條 → 第11條。同一個括號裡「llm介面第7條、第15條」會讀成 llm介面第15條，12-08 檢查後換順序成「（第15條、llm介面第7條、llm kernel 第11條）」（05b 發現 3；紀錄在 map/agent.md） |
| agent.md | 第40條 | 〔→llm-kernel：llm kernel v0.1.2 第3條〕 | llm kernel 第13條 | map/llm-kernel.md：v0.1.2 第3條 llm tokens → 第13條 |
| agent.md | 第42條 | 〔→proc：proc v0.1.4 第8條〕 | proc 第17條 | map/proc.md |
| agent.md | 第42條 | 〔→llm-kernel：llm kernel v0.1.2 第2條〕 | llm kernel 第12條 | map/llm-kernel.md：v0.1.2 第2條 流水帳 → 第12條 |
| agent.md | 第43條 | 〔→proc：proc v0.1.3 第2條〕 | proc 第5條 | map/proc.md |
| agent.md | 第44條 | 〔→kernel：kernel v0.1.6〕的kill | kernel 第3條 | map/kernel.md |
| agent.md | 第44條 | 〔→kernel：kernel v0.1.4 第3、4條〕的sleep、kernel停時 | kernel 第23、24條 | map/kernel.md：v0.1.4 第3、4條 → 第23、24條 |
| agent.md | 第44條 | 送完收尾再停（〔→proc：proc v0.1.3 第2條〕） | proc 第5條 | map/proc.md |
| agent.md | 第44條 | 要馬上回（〔→proc：proc v0.1.3 第2條〕） | proc 第5條 | map/proc.md |
| agent.md | 第44條 | 〔→kernel：kernel v0.1.6〕等滿5秒之後的SIGKILL | kernel 第3條 | map/kernel.md |
| agent.md | 第47條 | 〔→proc：proc v0.1.3 第2條〕 | proc 第5條 | map/proc.md |
| agent.md | 第51條 | 有timer子領域（〔→timer：timer v0.1.0〕） | timer規範 | map/timer.md：timer 只有 v0.1.0 一版，整份 1～10 條（見有問題的第 6 項） |
| agent.md | 第52條 | 〔→timer：timer v0.1.0 第2條〕 | timer 第2條 | map/timer.md：條號跟 UA 一樣 |
| agent.md | 第52條 | 〔→timer：timer v0.1.0 第5條〕 | timer 第5條 | map/timer.md |
| agent.md | 第53條 | 〔→proc：proc v0.1.3 第2條〕 | proc 第5條 | map/proc.md |
| agent.md | 第53條 | 〔→kernel：kernel v0.1.6〕 | kernel 第3條 | map/kernel.md |
| agent.md | 第56條 | 有mail子領域（〔→mail：mail v0.1.1〕） | mail規範 | map/mail.md：v0.1.1 ＋ 照舊的 v0.1.0 併成整份 1～11 條 |
| agent.md | 第56條 | 〔→mail：mail v0.1.1 第4條〕 | mail 第4條 | map/mail.md：v0.1.1 第4條 → 第4條 |
| agent.md | 第57條 | 〔→mail：mail v0.1.1 第4條〕 | mail 第4條 | map/mail.md |
| agent.md | 第58條 | 〔→mail：mail v0.1.1 第9條〕 | mail 第9條 | map/mail.md：v0.1.0 第9條（v0.1.1 照舊）→ 第9條 |
| agent.md | 第60條 | 〔→proc：proc v0.1.3 第2條〕 | proc 第5條 | map/proc.md |
| agent.md | 第60條 | 〔→kernel：kernel v0.1.6〕 | kernel 第3條 | map/kernel.md |
| agent.md | 第60條 | 〔→mail：mail v0.1.1 第4條〕 | mail 第4條 | map/mail.md |
| README.md | 「規矩」最後一段 | 搬檔時還沒換掉的引用寫成佔位 `〔→<檔名>：…〕`，之後照 `map/` 的對照表統一換成新條號。 | 改成過去式：當時寫成指到 UA 系列名與版號的佔位；12-08 已照 `map/` 的對照表統一換成新條號，見本檔 | 不是引用，是說明佔位格式的一句；照調度者「同樣規則處理」，拿掉 `〔→` 字樣、指到本檔 |

`map/` 底下各對照表裡抄的佔位字樣是紀錄，沒動；只在 [iface-check.md](iface-check.md)、[llm-kernel.md](llm-kernel.md) 的「佔位一覽」與 [llm.md](llm.md) 的「別的檔的佔位怎麼處理」最後加一句指到本檔。各規範檔頭的版號沒動（只換引用，意思沒改）。

## 有問題的

1. **agent.md 第28條最後一行「（那句舉的agent例子不適用）」落空**：佔位換成 kernel 第5條沒問題，但 kernel.md 第5條在搬檔時已經把 UA 的那個 agent 例子（「例如agent用原始碼的預設…」）拿掉了（map/kernel.md 拿不準第 2 項、map/agent.md 拿不準第 12 項）。現在讀起來是「那句舉的例子」卻找不到例子。照規矩沒刪字。建議：拿掉後半括號，或整行改成「agent不另定」；兩邊的對照表都要跟著記。
   - **結果（12-08 檢查後）**：拿掉括號，改成「…：agent不另定。」；map/agent.md、map/kernel.md 都記了（檢查報告 05a 發現 3、05b 發現 2、05c 同意）。
2. **mail.md 第4條「被硬收掉的由kernel收，kernel 第30條」**：UA 只寫 kernel v0.1.8（整版）。選了第30條（kernel 拿掉結束的 proc 的 .sock）。X 是由 agent 當 kernel 管的時候，還要加 kernel 第33條（agent 也是 kernel，照第30～32條收）。建議維持第30條；要更完整可寫「kernel 第30、33條」。
3. **agent.md 第27條「也合kernel規範（kernel 第1、2、4～9、11～20、22～27條）」**：照 UA「kernel v0.1.0～v0.1.5」逐條換，結果是一串很長的號碼，而且把後來 kernel 加的第3條（kill 先讓它自己停）、第10條（不認得的子指令）、第21條（added）、第28～33條（log、收拾 .sock）排除在外。可是本體別的條（第44、53、60條）又要求 agent 照 kernel 第3條停，kernel 第33條也說 agent 照第30～32條收。照字面的範圍跟現在全文的意思對不上。建議：改成整份「kernel規範」，不列條號（要使用者點頭，因為這等於擴大 agent 要合的範圍）。
   - **結果（12-08 檢查後）**：使用者第 213 段「按推薦。」改成「執行中的本體也合kernel規範：…」（整份，不列條號）；agent 當 kernel 時也照 kernel 第3、10、21、28～33條。紀錄在 map/agent.md「字動了哪些」第27條〔檢查後修〕。
4. **agent.md 第27條這句講的是「三種切法都叫得到」**，切法在 kernel.md 開頭沒編號的那行；換成的號碼裡不含那行。跟第 3 項一起看。
   - **結果（12-08 檢查後）**：第 3 項改成整份，開頭那行也在裡面了。
5. **ext/compact.md 第8條「用timer（timer 第2條）」與 timer 只寫整份的地方**：UA 原本只寫「agent規範v0.1.0・timer」整個系列。compact 這句講的是用 timer 去叫，所以指 add（第2條）；agent.md 第51條「有timer子領域」、第56條「有mail子領域」講的是整個子領域，寫成「timer規範」「mail規範」。兩種寫法不一樣，是照句子選的；若要全夾一律寫條號，第51、56條可改「timer 第1～10條」「mail 第1～11條」。
6. **一個佔位拆成好幾條時怎麼選的**（其他沒列的都只有一個對得上的條）：
   - timer.md 第10條「〔→ext/tools-call：本體 v0.1.17〕的tools call」：UA 寫整版 v0.1.17；這句講「誰能對它say，誰就能用」，對上 tools-call 第5條（誰能call），也跟 mail.md 第10條同一句一致。
   - mail.md 開頭、user.md 第3條「from（本體 v0.1.16）」：v0.1.16 拆成第35～37條；選第35條（--from 是什麼、給誰看）。user.md 那句是 B 從 round 讀到的 from，第37條（from 記在哪）也說得通。
   - user.md 第3條 drop「〔agent v0.1.8、v0.1.15第4條〕」：v0.1.8 拆成第9～11條；drop 用的是 ctl cancel <id>（第10條），問的人拿到 cancelled（第11條），不給 id 的第9條沒用到，所以寫第10、11、32條。
   - user.md 第4條「〔agent v0.1.0、v0.1.16〕」：v0.1.0 是 say、ask（第1、2條），v0.1.16 是 --from（第35條；B 自己帶 --from，不靠第36條的發起端補）。
   - user.md 第6條「照proc v0.1.4：往stderr印；不記話與答案的內容」：v0.1.4 是 proc 第10～18條；冒號後面講的兩件事是第11條（往stderr印）與第15條（不放對話內容），寫第11、15條。llm-kernel.md 定位那句「log照proc v0.1.4（log）」沒講細節，寫整段第10～18條。
   - timer.md 第2條「名字照事件id的規則（本體 v0.1.5）」：事件 id 的規則 12-08 已經切去 hook介面，指 hook介面第3條，不指 agent。timer.md 檔頭的「需要」沒有 hook介面（見第 8 項）。
7. **user.md 第5條「〔安裝佈局 第2條〕」**：UA 寫安裝佈局 v0.1.0，那版講 bin/ 的是第2條；v0.1.1 加的第8條（bin/ 只放人會打的指令）也相關。照 UA 指第2條。
8. **檔頭「需要」沒列被引用的系列**（換成直接引用後看得比較清楚，沒改檔頭）：timer.md 引 hook介面第3條、iface-check.md 引 kernel 第1、9條與 agent・執行中的本體第17條、ext/compact.md 引 proc、timer、使用者專區、ext/tools-call.md 引 proc、kernel、mail.md 引 kernel、擴充 goal、tools-call，檔頭都沒列。各對照表的「拿不準」大多已說明是舉例或對照，所以沒列；要不要補由調度者定。
   - **結果（12-08 使用者第 214 段第 1 題）**：條文裡直接用到的補進檔頭、舉例與拿來比的不列、互相需要的照實列。各檔列了誰、沒列誰在各對照表的「檔頭的需要」一節；README 的表與「誰需要誰」跟著改。
9. **為了讀得通動了緊貼引用的字的地方**（除此之外只換佔位）：
   - iface-check.md 第1條：「（照〔→kernel…〕那條認）」→「（照kernel 第9條認）」，拿掉「那條」（不然讀成「照kernel 第9條那條認」）；跟 proc.md 第8條、mail.md 第7條的寫法一致。
   - mail.md 檔頭、timer.md 檔頭：「由執行中的本體〔→agent…〕接上」→「由agent・執行中的本體第N～M條接上」，原本的「執行中的本體」併進引用，不然會變成「執行中的本體agent・執行中的本體」。
   - mail.md 第5條：「（〔→kernel：kernel v0.1.4〕的wake、start）」→「（kernel 第23條的wake、第22條的start）」，wake、start 在不同條，各寫各的。
   - proc.md 第10條：「名字照〔→agent-src：原始碼 v0.1.3（找檔規則）〕：」→「名字照agent・原始碼第4條的找檔規則：」，佔位裡的「（找檔規則）」改成「的找檔規則」留在句子裡。
   - user.md 第3條、第4條、成敗與 agent.md 第16條：一對〔〕或括號裡的兩個佔位指同一個系列的，併成一個引用（系列名只寫一次，例如「llm kernel 第5、17條」）；user.md 外層原本的〔〕照留，只換裡層。
10. **ext/llm-self.md 檔頭的「換掉 agent・執行中的本體第36條 裡…」**：佔位前後原本各有一個空格，照留；讀起來多一個空格。要清就把兩個空格拿掉。
    - **結果（12-08 檢查後）**：兩個空格拿掉了，紀錄在 map/ext-llm-self.md「字動了哪些」。

## 順手抽查的直接引用

抽查了 ext/compact.md、ext/goal.md、ext/tools-call.md 引 agent・執行中的本體的每一處（第7、13、14、16、17、19、20、22、24、26、28、29、30、39、41、43條）、kernel.md 與 proc.md 互相引的每一處、llm-kernel.md 與 agent.md 引 hook介面、llm介面的每一處、llm.md 第2條、第6條、agent.md 引 agent・原始碼的四處：都指到講那件事的條，沒有發現指錯的。

唯一讀不通的是上面「有問題的」第 1 項（agent.md 第28條引 kernel 第5條，例子已拿掉）。另外 kernel.md 第29條「log併進proc規範（proc 第9～18條）」與第27條「proc 第10～18條」範圍不同，map/kernel.md 拿不準第 3 項已說明是故意的。

## 使用者第 214 段之後改的引用（12-08）

使用者第 214 段第 8 題：agent.md 的三份清單（返回碼3「只用在」、內建事件「現有」、emit 不能發）併回第5、19、20條，第11、21、30、41、45、49條改成指回去（改前改後在 [agent.md](agent.md)「使用者第 214 段第 8 題」那節）。併完之後逐處看了別的檔引這幾條的地方：

| 哪個檔 | 第幾條 | 改前 | 改後 | 為什麼 |
|---|---|---|---|---|
| ext/tools-call.md | 第2條 | （返回碼3用在哪幾處，照agent・執行中的本體第5條，加上第30、45、49條加的幾處） | （返回碼3用在哪幾處，照agent・執行中的本體第5條） | 七處都在第5條了；第30、45、49條已經不「加」 |

其他引這幾條的都還指得對、沒改：timer.md 第5條（第21條 started）、第8條（第30條 擱著的輪）、第10條（第20條 emit）；mail.md 第10條（第20條）；user.md 第2條（第30條）、第3條（第5條的3、第10、11、32條 cancelled）；ext/compact.md 第6條（第30條）、第8、12條（第41條 llm 事件）；ext/tools-call.md 第5條（第20條）。

另外：kernel.md 第15條拿掉「（就是AOS_PROC_SELF）」（第 214 段第 5 題），不是引用，記在 [kernel.md](kernel.md)；hook.md 新加第13條（第 214 段第 2 題），沒有引用別的檔。
