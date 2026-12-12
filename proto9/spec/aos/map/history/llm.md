凍結：12-12 從 map/llm.md 搬來，不再更新。原文整段照搬，只把連結的相對路徑改成從這一夾算起。

← 現行的出處 [map/llm.md](../llm.md)｜規範 [llm.md](../../llm.md)

---

這份是 [llm.md](../../llm.md) 的出處：UA 哪版哪條到新檔哪條、檔頭的需要、還開著的拿不準。

UA＝[proto9/user-advice/20261207-aos呼叫格式.md](../../../../user-advice/20261207-aos呼叫格式.md) 條文區。

下面「agent舊第N條」指切之前（commit `6f5e4e7d1` 那時）的 agent.md。對應 UA：

- agent舊第13條＝本體 v0.1.2；agent舊第14條＝本體 v0.1.3（llm、呼叫llm，一版一條）；agent舊第15條＝本體 v0.1.18（一版一條）；agent舊第29條＝本體 v0.1.15 第1條；agent舊第30條＝本體 v0.1.15 第2條；agent舊第33條＝本體 v0.1.15 第5條；agent舊第37條＝本體 v0.1.16 第3條。

## 對照表

| llm.md | 哪一句 | 從哪來（agent舊・UA） | 備註 |
|---|---|---|---|
| 檔頭 | aos llm介面 0.1.0（需要 基礎通用規範 ≥ 0.1.0、tooldef ≥ 0.2.0；承繼…） | — | 新寫。版號 0.1.0 照「新系列從 0.1.0 起」；需要基礎通用規範是因為第1條「照呼叫格式」，需要 tooldef 是因為第3條 stdin 的 `"tools": [tooldef, ...]`（見拿不準第 1 項） |
| 第1條 第1行 | llm：模型，是一個可呼叫的東西（根基）。呼叫llm照呼叫格式。 | agent舊第14條第1行「llm：它用的模型，是一個可呼叫的東西（根基）。」＋「呼叫llm（照呼叫格式）：」（本體 v0.1.3） | 「它用的」拿掉 |
| 第1條 第2行 | 要接哪一家模型，由那個llm自己轉換。 | agent舊第14條最後一行（本體 v0.1.3） | 原字 |
| 檔頭、第1條第1、2行（這一版的字） | llm 是照這份收 stdin、回 stdout 與返回碼的東西；可以是程式（跑它），也可以是收請求的；登記成哪一種由登記那一方的規範寫 | 第 386 段（跑對方的程式是自己在跑、寫對方的 sock 是發請求，兩樣分開）、第 389 段（請求那套改名）、第 394 段①甲（叫請求規範）、③乙（agent 登記的 llm 一律只跑程式） | 頂層的讀法照線 p9-root-1211 的設計（`wf/ws/eca-aos/p9-root-1211/設計.md` 2.6 llm介面）：llm介面本身不限定是哪一種，限定的是登記那一方（agent 一律是程式）。原本的「可呼叫的東西」「呼叫llm照呼叫格式」換掉 |
| 第2條 | 這份只講叫llm的一方與被叫的llm之間怎麼講話；…以下把叫llm的一方寫成「叫的人」。／現在照這份的：三行 | — | 新寫。任務書要的「誰是 llm、誰照這份」那層關係；三行各引各自原文的說法（見拿不準第 2 項） |
| 第2條 agent 那行 | 它用的模型（X agent llm 印的那個）就是一個llm，它是叫的人 | agent舊第14條第1、2行（本體 v0.1.3） | 「它用的模型，是一個可呼叫的東西」「X agent llm：印出現在用的llm」 |
| 第2條 llm kernel 那行 | 它的 llm call 就是一個llm | llm-kernel.md 定位（llm kernel v0.1.0 開頭）原字、第3條「stdin、stdout照…呼叫llm」 | |
| 第2條 eca 那行 | eca的llm（X agent llm印的那個）是一支CLI轉接，照這份被叫 | eca.md 第5條（eca v0.1.1 第1條）「eca的llm（X agent llm印的那個）是一支CLI轉接：照…的「呼叫llm」被叫」 | |
| 第2條 wca 那行、第一行「wca都照它」 | wca的llm（X agent llm印的那個）是一支webchat轉接，照這份被叫 | —（UA 以後） | 第 344 段（wca 要符合 agent 規範）、第 350 段（名字 wca、webchat轉接）；照 [wca.md](../../wca.md) 第1條，寫法對齊 eca 那行 |
| 第3條 | stdin：{"system", "history", "tools"}／一則 = … | agent舊第14條「stdin：」兩行（本體 v0.1.3） | 原字；縮排改成這份的條 |
| 第4條 | stdout：一則回覆 {"text", "calls"}；沒有calls就是最後的回答。 | agent舊第14條「stdout：」那行（本體 v0.1.3） | 原字 |
| 第5條 第1行 | 返回碼：0表示回了；非0表示這次沒問成，原因在stdout。 | agent舊第14條「返回碼：」那行（本體 v0.1.3） | 原字 |
| 第5條 第2行 | 返回碼3：收下了，還沒有答案。 | agent舊第30條第1行前半（本體 v0.1.15 第2條） | 「llm的返回碼3：」→「返回碼3：」；後半「這一輪擱著：」留 agent 第30條 |
| 第5條 第3行 | llm的3有固定意思，別的失敗不要用3。 | agent舊第30條第3行前半（本體 v0.1.15 第2條） | 後半「用了，那一輪就被擱著，只有ctl retry救得回」是後果，留 agent 第30條 |
| 第6條 | stdin（含history裡的一則）可以多帶別的鍵，例如agent多帶的 "round"、"ids"、"from"（…第29、33、37條）；llm用不到就不理。 | agent舊第29條「llm用不到就不理」（本體 v0.1.15 第1條）、agent舊第33條同一句（本體 v0.1.15 第5條）、agent舊第37條同一句（本體 v0.1.16 第3條） | 三處同一句共通化成一條；「可以多帶別的鍵」是 AI 照第 212 段切法寫的（見拿不準第 3 項） |
| 第7條 | llm的回覆（第4條的「一則回覆 {"text", "calls"}」）可以多帶別的鍵，例如 "usage": {"in": N, "out": N}（〔→llm-kernel：llm kernel v0.1.2〕）。 | agent舊第15條前半（本體 v0.1.18） | 後半「回覆裡agent不認得的鍵一律不理，不算錯」留 agent 第15條（見拿不準第 4 項） |
| 第3條 user 那則的 "media" | 項的形狀、path 只讀、這版只有 image 四種 mime | —（UA 以後） | 第 412、414 段；形狀是線 p9-media-1211 的設計（`wf/ws/eca-aos/p9-media-1211/設計.md`）第二節、第三節 2 |
| 第6條第二行 | "media" 不是用不到就不理的鍵；round 裡的副本一樣算 | —（UA 以後） | 第 412 段；設計第三節 2 |
| 第7條第二行 | 回覆不帶 "media" | —（UA 以後） | 設計第五節 2（這版不做模型回圖） |
| 第8條 | 不准偷偷丟掉：交不到就整次不問、非0、說是哪一則哪一張 | —（UA 以後） | 第 412 段；設計第三節 2、第四節 D3。「哪一則」寫成 history 裡從1算，照計劃定-10 |
| 第8條最後一行（模型自己會讀檔：寫 path 請它讀也算交到） | 同上 | —（UA 以後） | 第 414、415 段（eca 給檔案路徑讓它自己讀）；線 p9-media-1211 的設計補遺（`wf/ws/eca-aos/p9-media-1211/設計-補遺-eca收圖.md`）第三節。0.3.0 同版改字（還沒裝過） |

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

12-12 整理時從 map/llm.md『還開著的』搬來：已過時

5. **llm kernel 還指到 agent 的地方**：切完 llm-kernel.md 本文還有兩個 agent 佔位——第3條「例如〔→agent：本體 v0.1.15 第1條〕的 "round"」（舉例）、第3條「〔→agent：本體 v0.1.16 第2條〕的「發起端補」只管say、ask、chat」（說明為什麼 agent 叫 llm 時沒人補 --from）；另有沒佔位的字「agent這樣接：X agent llm set …」（舉例）、「可以是agent的根基」（舉例）。都是舉例或說明，拿掉也讀得通 llm kernel 自己的規定；檔頭要不要列 agent 由調度者定，這次沒加。
