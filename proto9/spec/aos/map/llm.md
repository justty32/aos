這份是 [llm.md](../llm.md)（aos llm介面 0.1.0）的對照表：每一條、每一句是從切之前的 agent.md 哪一條來的（＝UA 哪版哪條）、字動了哪些、別的檔的佔位怎麼處理、拿不準的。

UA＝[proto9/user-advice/20261207-aos呼叫格式.md](../../../user-advice/20261207-aos呼叫格式.md) 條文區。12-08 使用者第 211 段「都按照推薦」（四題的第 1 題：「呼叫 llm 的格式」要不要也像 hook 一樣獨立成一套介面規範，推薦獨立成「llm 介面」）、第 212 段「好，就照這個切法」：叫的人與被叫的 llm 之間的約定（llm 是可呼叫的東西、stdin 與一則的形狀、stdout 一則回覆、返回碼 0／非0／3 的意思、多帶的鍵用不到的一方不理、接哪一家由 llm 自己轉換）進這份；agent 拿到結果之後自己怎麼辦（`llm`、`llm set`、沒問成或擱著之後這一輪怎樣、`parked`、`ctl retry`、`llm_failed` 與 `exit`、不自動重試、`"round"`、`"ids"` 填什麼、用量）留在 [agent.md](../agent.md)；`llm call` 的旗標、preset、模型名單、金鑰、返回碼 1／2／5、流水帳、`usage` 鍵留在 [llm-kernel.md](../llm-kernel.md)。判斷原則跟 hook 那次一樣：講「叫的人與被叫的 llm 之間怎麼講話」的進這份，講「agent 拿到結果之後自己怎麼辦」的留 agent。

下面「agent舊第N條」指切之前（commit `6f5e4e7d1` 那時）的 agent.md。對應 UA：

- agent舊第13條＝本體 v0.1.2；agent舊第14條＝本體 v0.1.3（llm、呼叫llm，一版一條）；agent舊第15條＝本體 v0.1.18（一版一條）；agent舊第29條＝本體 v0.1.15 第1條；agent舊第30條＝本體 v0.1.15 第2條；agent舊第33條＝本體 v0.1.15 第5條；agent舊第37條＝本體 v0.1.16 第3條。

切完之後 agent.md 每一條都還留著自己的內容（第14、15、30條也是），條號沒變（不必重排）；別的檔指到 agent 條號的地方（agent-src、ext/*.md）不用跟著改。

## 對照表

| llm.md | 哪一句 | 從哪來（agent舊・UA） | 備註 |
|---|---|---|---|
| 檔頭 | aos llm介面 0.1.0（需要 基礎通用規範 ≥ 0.1.0、tooldef ≥ 0.2.0；承繼…） | — | 新寫。版號 0.1.0 照「新系列從 0.1.0 起」；需要基礎通用規範是因為第1條「照呼叫格式」，需要 tooldef 是因為第3條 stdin 的 `"tools": [tooldef, ...]`（見拿不準第 2 項） |
| 第1條 第1行 | llm：模型，是一個可呼叫的東西（根基）。呼叫llm照呼叫格式。 | agent舊第14條第1行「llm：它用的模型，是一個可呼叫的東西（根基）。」＋「呼叫llm（照呼叫格式）：」（本體 v0.1.3） | 「它用的」拿掉（見字動了哪些） |
| 第1條 第2行 | 要接哪一家模型，由那個llm自己轉換。 | agent舊第14條最後一行（本體 v0.1.3） | 原字 |
| 第2條 | 這份只講叫llm的一方與被叫的llm之間怎麼講話；…以下把叫llm的一方寫成「叫的人」。／現在照這份的：四行 | — | 新寫。任務書要的「誰是 llm、誰照這份」那層關係；四行各引各自原文的說法（見拿不準第 3 項） |
| 第2條 agent 那行 | 它用的模型（X agent llm 印的那個）就是一個llm，它是叫的人 | agent舊第14條第1、2行（本體 v0.1.3） | 「它用的模型，是一個可呼叫的東西」「X agent llm：印出現在用的llm」 |
| 第2條 llm kernel 那行 | 它的 llm call 就是一個llm | llm-kernel.md 定位（llm kernel v0.1.0 開頭）原字、第3條「stdin、stdout照…呼叫llm」 | |
| 第2條 eca 那行 | eca的llm（X agent llm印的那個）是一支CLI轉接，照這份被叫 | eca.md 第5條（eca v0.1.1 第1條）「eca的llm（X agent llm印的那個）是一支CLI轉接：照…的「呼叫llm」被叫」 | |
| 第2條 使用者專區那行 | 人腦B符合llm的介面，brain 給U當llm叫 | user.md 開頭「把U的llm換成人腦B。B符合llm的介面」、第2條「brain --body <U>：給U當llm叫的」（使用者專區 v0.1.0） | |
| 第3條 | stdin：{"system", "history", "tools"}／一則 = … | agent舊第14條「stdin：」兩行（本體 v0.1.3） | 原字；縮排改成這份的條 |
| 第4條 | stdout：一則回覆 {"text", "calls"}；沒有calls就是最後的回答。 | agent舊第14條「stdout：」那行（本體 v0.1.3） | 原字 |
| 第5條 第1行 | 返回碼：0表示回了；非0表示這次沒問成，原因在stdout。 | agent舊第14條「返回碼：」那行（本體 v0.1.3） | 原字 |
| 第5條 第2行 | 返回碼3：收下了，還沒有答案（例如背後是人，見〔→user：使用者專區 v0.1.0〕）。 | agent舊第30條第1行前半（本體 v0.1.15 第2條） | 「llm的返回碼3：」→「返回碼3：」；後半「這一輪擱著：」留 agent 第30條 |
| 第5條 第3行 | llm的3有固定意思，別的失敗不要用3。 | agent舊第30條第3行前半（本體 v0.1.15 第2條） | 後半「用了，那一輪就被擱著，只有ctl retry救得回」是後果，留 agent 第30條 |
| 第6條 | stdin（含history裡的一則）可以多帶別的鍵，例如agent多帶的 "round"、"ids"、"from"（…第29、33、37條）；llm用不到就不理。 | agent舊第29條「llm用不到就不理」（本體 v0.1.15 第1條）、agent舊第33條同一句（本體 v0.1.15 第5條）、agent舊第37條同一句（本體 v0.1.16 第3條） | 三處同一句共通化成一條；「可以多帶別的鍵」是 AI 照第 212 段切法寫的（見拿不準第 4 項） |
| 第7條 | llm的回覆（第4條的「一則回覆 {"text", "calls"}」）可以多帶別的鍵，例如 "usage": {"in": N, "out": N}（〔→llm-kernel：llm kernel v0.1.2〕）。 | agent舊第15條前半（本體 v0.1.18） | 後半「回覆裡agent不認得的鍵一律不理，不算錯」留 agent 第15條（見拿不準第 5 項） |

### 留在 agent.md 的（沒進 llm.md）

| 句子 | 留在哪 | UA |
|---|---|---|
| X agent llm、X agent llm set、<路徑>只收絕對路徑 | agent.md 第14條 | 本體 v0.1.3 |
| 沒問成（或被before_llm擋下）時這一輪停下；ask、chat 不乾等、-k | agent.md 第14條 | 本體 v0.1.3 |
| 回覆裡agent不認得的鍵一律不理，不算錯 | agent.md 第15條 | 本體 v0.1.18 |
| 不自動重試、llm_failed 的 exit、llm回3不發llm_failed | agent.md 第16條 | 本體 v0.1.20 第1條 |
| 呼叫llm時 stdin 的 tools 就是各支的tooldef | agent.md 第17條 | 本體 v0.1.4 |
| stdin 多一欄 "round"、裡面是這一輪要答的哪幾句 | agent.md 第29條 | 本體 v0.1.15 第1條 |
| llm回3時這一輪擱著、parked、別的失敗用了3的後果、不跟之後的話併、ask／chat 怎樣 | agent.md 第30條 | 本體 v0.1.15 第2條 |
| ctl retry、擱著的算停著、停了再起 | agent.md 第31、32、34條 | 本體 v0.1.15 第3、4、6條 |
| 一輪答完時 assistant 那則多帶 "ids" | agent.md 第33條 | 本體 v0.1.15 第5條 |
| "from" 記在 history 那一則與 "round" 那一項 | agent.md 第37條 | 本體 v0.1.16 第3條 |
| 用量（讀 usage、last、total、tokens、llm 事件） | agent.md 第38～42條 | 本體 v0.1.23 |

llm-kernel.md 沒有句子搬進來：它原本就是寫「照 agent 的呼叫llm」，自己的（旗標、preset、名單、金鑰、返回碼 1／2／5、流水帳、`usage`、多的鍵原樣交給後面）都留著。eca.md、user.md 也沒有句子搬進來。

## 字動了哪些

種類：〔代稱〕＝只講 agent 的說法改成不分領域的；〔拿掉一邊的〕＝只講 agent 的半句拿掉（留在 agent.md）；〔共通化〕＝幾處同一句併成一條；〔新寫〕＝原本沒有的字。

- 第1條 第1行〔代稱〕：「llm：它用的模型，是一個可呼叫的東西（根基）。」→「llm：模型，是一個可呼叫的東西（根基）。」（「它」是 agent）
- 第1條 第1行〔代稱〕：「呼叫llm（照呼叫格式）：」→「呼叫llm照呼叫格式。」（原本是 stdin、stdout 那幾行的標頭）
- 第2條〔新寫〕：整條。「這份只講叫llm的一方與被叫的llm之間怎麼講話；叫的一方拿到回覆或返回碼之後怎麼辦，寫在它自己的規範裡。以下把叫llm的一方寫成「叫的人」。」與「現在照這份的：」四行。
- 第5條 第2行〔拿掉一邊的〕：「llm的返回碼3：收下了，還沒有答案（例如背後是人，見〔→user：使用者專區 v0.1.0〕）。這一輪擱著：」→「返回碼3：收下了，還沒有答案（例如背後是人，見〔→user：使用者專區 v0.1.0〕）。」
- 第5條 第3行〔拿掉一邊的〕：「llm的3有固定意思，別的失敗不要用3：用了，那一輪就被擱著，只有ctl retry救得回。」→「llm的3有固定意思，別的失敗不要用3。」
- 第6條〔共通化〕＋〔新寫〕：三處「llm用不到就不理。」（agent舊第29、33、37條）→「stdin（含history裡的一則）可以多帶別的鍵，例如agent多帶的 "round"、"ids"、"from"（agent・執行中的本體第29、33、37條）；llm用不到就不理。」
- 第7條〔拿掉一邊的〕：「llm的回覆（第14條的「一則回覆 {"text", "calls"}」）可以多帶別的鍵，例如 "usage": {"in": N, "out": N}（〔→llm-kernel：llm kernel v0.1.2〕）。回覆裡agent不認得的鍵一律不理，不算錯。」→「llm的回覆（第4條的「一則回覆 {"text", "calls"}」）可以多帶別的鍵，例如 "usage": {"in": N, "out": N}（〔→llm-kernel：llm kernel v0.1.2〕）。」（「第14條」改「第4條」是改寫引用）

agent.md、llm-kernel.md、eca.md、user.md 這次怎麼改的，各在 [map/agent.md](agent.md)、[map/llm-kernel.md](llm-kernel.md)、[map/eca.md](eca.md)、[map/user.md](user.md) 的「12-08 切出 llm」那幾處。

## 別的檔的佔位怎麼處理

只改「內容已經搬到 llm介面」的；指到 agent 其他東西的（--from、round 是哪幾句、擱著之後怎樣、retry、ids…）不動，留給換佔位的人照 [map/agent.md](agent.md) 換。

| 檔・條 | 原佔位 | 改成什麼／為什麼不動 |
|---|---|---|
| llm-kernel.md 定位 | 〔→agent：本體 v0.1.3（llm）〕說的那種可呼叫的東西 | 改「llm介面第1條說的那種可呼叫的東西」 |
| llm-kernel.md 第3條 | 照〔→agent：本體 v0.1.3（呼叫llm）〕的「呼叫llm」： | 改「照llm介面第3、4條：」（原句只講 stdin、stdout） |
| llm-kernel.md 第3條 | （例如〔→agent：本體 v0.1.15 第1條〕的 "round"） | 不動：round 是 agent 多帶什麼，留 agent 第29條；這裡是舉例 |
| llm-kernel.md 第3條 | （〔→agent：本體 v0.1.16 第2條〕的「發起端補」只管say、ask、chat） | 不動：--from，不是呼叫 llm 的格式 |
| llm-kernel.md 第5條 | （3的意思由〔→agent：本體 v0.1.15 第2條〕定） | 改「（3的意思由llm介面第5條定）」 |
| eca.md 第5條 | 照〔→agent：本體 v0.1.3〕的「呼叫llm」被叫 | 改「照llm介面第3～5條被叫」（UA 寫的「v0.1.3的呼叫llm」＝stdin、stdout、返回碼三行；返回碼3的那兩句是 v0.1.15 加的，跟返回碼同一條，一起算進第5條） |
| eca.md 第5條 | （〔→ext/tools-call：本體 v0.1.17〕） | 不動：tools call |
| user.md 開頭 | B符合llm的介面（〔→agent：本體 v0.1.3〕的「呼叫llm」） | 改「B符合llm的介面（llm介面第3～5條）」 |
| user.md 第1條 | 〔〔→agent：本體 v0.1.3〕〕（U agent llm set） | 不動：指的是 agent 的 llm set，留 agent 第14條 |
| user.md 第2條 | stdin、stdout照〔→agent：本體 v0.1.3〕的「呼叫llm」。 | 改「stdin、stdout照llm介面第3、4條。」 |
| user.md 第2條 | 返回碼3（〔→agent：本體 v0.1.15〕：還沒有答案，這一輪擱著） | 拆開：改「返回碼3（llm介面第5條：還沒有答案；〔→agent：本體 v0.1.15〕：這一輪擱著）」。「還沒有答案」去了 llm介面第5條，「這一輪擱著」是 agent 第30條，佔位照留 |
| user.md 第2條 | 看stdin的 "round"（〔→agent：本體 v0.1.15〕） | 不動：round 是哪幾句，留 agent 第29條 |
| user.md 第3條 | 〔〔→agent：本體 v0.1.15〕〕（answer→retry）、〔→agent：本體 v0.1.15 第4條〕（drop） | 不動：ctl retry、擱著的算停著 |
| user.md 第6條 | 那一輪照〔→agent：本體 v0.1.3〕沒問成、停下，話留著 | 不動：講的是 agent 沒問成之後這一輪停下（留 agent 第14條） |
| user.md 第7條 | （那則帶ids，〔→agent：本體 v0.1.15 第5條〕） | 不動：ids 留 agent 第33條 |
| timer.md 第8條 | 有擱著的輪（〔→agent：本體 v0.1.15〕）、照〔→agent：本體 v0.1.15〕自己開新的一輪 | 不動：擱著之後怎樣 |
| ext/llm-self.md 檔頭、第1、2條 | 〔→agent：本體 v0.1.16 第2條〕、〔→agent：本體 v0.1.4〕 | 不動：講叫 llm 時的 env 與 --from，不是 stdin、stdout、返回碼 |
| ext/compact.md 前言、第2、3條 | agent・執行中的本體第14條（不是佔位，直接條號） | 不動：第14條還在（llm、llm set、呼叫llm照llm介面第3～5條、沒問成之後怎樣），照第14條讀得到 llm介面 |
| ext/compact.md 第3、6條 | agent・執行中的本體第29條、第30條、第16條（直接條號） | 不動：round、擱著、不自動重試都還在 agent 那幾條 |

mail.md、kernel.md、proc.md、home.md、iface.md、iface-check.md、tooldef.md、agent-src.md、ext/goal.md、ext/tools-call.md 沒有指到「呼叫 llm」的佔位。

已於 12-08 統一換成新條號，見 [refs.md](refs.md)。

## 拿不準的

1. **系列名寫「llm介面」**：照任務書檔頭「aos llm介面 0.1.0」，別的檔的「需要」寫「llm介面 ≥ 0.1.0」、引用寫「llm介面第N條」，跟 hook介面一樣。檔名 `llm.md` 跟 `llm-kernel.md`（llm kernel）是兩個系列。
2. **檔頭需要 tooldef**：第3條 stdin 的 `"tools": [tooldef, ...]` 用到 tooldef 的那份 json。要是把它當成只是格式的名字，可以不列；這裡照條文用到的列。第2條、第5～7條提到 agent・執行中的本體、llm kernel、eca、使用者專區，都是「誰照這份」或舉例，沒列進「需要」（列了會跟它們互相需要）。
3. **第2條是新寫的**：任務書要寫明「誰是 llm、誰照這份」。四行各照原文的說法：agent 原文是「llm：它用的模型，是一個可呼叫的東西」，llm kernel 原文是「它的 llm call 就是一個llm」，eca 原文是「eca的llm…是一支CLI轉接：照…的「呼叫llm」被叫」，使用者專區原文是「B符合llm的介面」「給U當llm叫的」。前一句「叫的一方拿到回覆或返回碼之後怎麼辦，寫在它自己的規範裡」是 AI 寫的分界話，不是新規定；代稱「叫的人」是 AI 取的，全檔只在第2條出現（其他條原本的主詞就是 llm，不必換）。llm kernel 往後面接「另一個llm」時（llm-kernel 第1條「名字背後接什麼是實作」），L 自己也是叫的人；條文沒寫這層，這裡也沒寫。
4. **第6條「可以多帶別的鍵」**：UA 只在三處各寫一次「llm用不到就不理」（round、ids、from），沒有一句通則。第 212 段切法寫的是「stdin 與回覆裡多帶的鍵，用不到的一方不理」，所以併成一條。結果是：多帶的鍵不只這三個，別的叫的人也能多帶。會不會讓別的領域多出行為：llm kernel 本來就寫「stdin與一則裡多的鍵…原樣交給後面，L不看」（第3條），一致；使用者專區的 brain 用 round、from，一致；eca 承繼 agent，原本就照那三句。要是不想有通則，就把第6條改回「agent 多帶的 round、ids、from，llm用不到就不理」。
5. **「回覆裡agent不認得的鍵一律不理，不算錯」沒有共通化**：原句主詞是 agent，講的是 agent 拿到回覆之後怎麼辦，照判斷原則留 agent 第15條；llm介面第7條只放「回覆可以多帶別的鍵」。沒寫成「叫的人不認得的鍵不理」的原因：llm kernel 往後面接另一個 llm 時自己也是叫的人，寫成通則就等於多規定了 L 怎麼處理後面多帶的鍵（不理？原樣轉回？），原本沒有。第 212 段切法說的「用不到的一方不理」在回覆這一邊只做到「可以多帶」這半；要共通化，把第15條那句搬來改成「回覆裡叫的人不認得的鍵一律不理，不算錯」，agent 第15條就只剩一句引用（條號照留）。
6. **第5條的「沒問成」與返回碼3**：第1行「非0表示這次沒問成」照 v0.1.3 原字，第2行「返回碼3：收下了，還沒有答案」是 v0.1.15 加的；兩句放在同一條，3 是非0裡另有意思的那一個，沒加「3除外」之類的字（UA 也沒加）。agent 那邊「沒問成」與「擱著」怎麼分，照舊在 agent 第14、16、30條。
7. **返回碼3的例子「例如背後是人」**：原本在 agent 第30條；它說明 3 的意思，跟著進第5條，佔位 〔→user：使用者專區 v0.1.0〕 照原樣搬，沒換成條號。
8. **「呼叫llm照呼叫格式」**：照原字「照呼叫格式」，沒改成「基礎通用規範・呼叫」（hook.md 第1條也是這樣）。
9. **agent・執行中的本體、llm kernel、eca、使用者專區的版號沒動**：只搬句子、意思不變，又還沒打第一個 tag，照舊 0.2.0（同 hook 那次 map/hook.md 拿不準第 10 項）。**結果：使用者第 214 段第 7 題：第一個 tag 之前不升號**，各檔維持現在的版號。
10. **llm kernel 還指到 agent 的地方**：切完 llm-kernel.md 本文還有兩個 agent 佔位——第3條「例如〔→agent：本體 v0.1.15 第1條〕的 "round"」（舉例）、第3條「〔→agent：本體 v0.1.16 第2條〕的「發起端補」只管say、ask、chat」（說明為什麼 agent 叫 llm 時沒人補 --from）；另有沒佔位的字「agent這樣接：X agent llm set …」（舉例）、「可以是agent的根基」（舉例）。都是舉例或說明，拿掉也讀得通 llm kernel 自己的規定；檔頭要不要列 agent 由調度者定，這次沒加。

## 檔頭的需要

12-08 使用者第 214 段第 1 題：條文裡直接引到、而且不是舉例的，就列；互相需要的照實列。判準：拿掉那個引用，那一條就不知道該怎麼做的，列；例如、像、跟…一樣的比較、說明出處或為什麼的括號、提醒，不列；拿不準的偏列。版號下限寫各系列現在的版號。

- 改前、改後一樣：基礎通用規範 ≥ 0.1.0、tooldef ≥ 0.2.0。
- 列了誰、因為哪一條：基礎通用規範（檔頭「承繼基礎通用規範的呼叫」、第1條「呼叫llm照呼叫格式」）；tooldef（第3條 `"tools": [tooldef, ...]`，見上面拿不準第 2 項）。
- 沒列的引用：agent・執行中的本體、llm kernel、eca、使用者專區（第2條「現在照這份的」名單是說誰採用它；第5條「例如背後是人，見使用者專區 第2條」、第6條「例如agent多帶的…」、第7條「例如 "usage"…（llm kernel 第11條）」是舉例）。
