線 p9-wca-spec-1210 給 eca-aos 的回報：wca 這條線第四站的兩份定稿（webchat介面、wca）搬進規範夾 proto9/spec/aos/（施工計劃 04c 的步 S）。

# p9-wca-spec-1210：webchat介面與 wca 進規範夾

DONE。只動 `proto9/spec/aos/`（規範與 `map/`）與這份回報；程式、原話檔、`wf/ws/eca-aos/p9-wca-1210/` 都沒動。依據原話第 344～352 段。

## 新增與改動的各份

| 檔 | 系列 | 版號 | 改了什麼 |
|---|---|---|---|
| `webchat.md`（新） | webchat介面 | 0.1.0 | 04a 兩條分隔線之間的全文；推的地方加「（暫定，洞 N）」 |
| `wca.md`（新） | wca agent | 0.1.0 | 04b 兩條分隔線之間的全文；推的地方加暫定；第5條一處引用改第7條（見下） |
| `map/webchat.md`（新） | — | — | 每一條的出處、拿不準（洞 261～274）、檔頭的需要 |
| `map/wca.md`（新） | — | — | 每一條的出處、agent 規範逐條對照（04b 那張表，當開頭那句的根據）、拿不準（洞 275～288）、檔頭的需要 |
| `eca.md` | eca agent | 0.14.2 → 0.14.3 | 第一行補全名「eca（external coding agent）」（第 350 段） |
| `llm.md` | llm介面 | 0.1.1 → 0.1.2 | 第一行與第2條「現在照這份的」加 wca |
| `agent.md`＋`agent/05-…` | agent・執行中的本體 | 0.6.0 → 0.6.1 | 第61條「X ext ls」那行的括號加 wca |
| `README.md` | — | — | 主線 15 → 17 個；加 webchat、wca 兩列；eca、llm介面、agent 三列版號；「誰需要誰」加兩行 |
| `ext/README.md` | — | — | 第 5 行加「wca的（這版還沒有）見 wca 第17條」 |
| `map/README.md`、`map/eca.md`、`map/llm.md`、`map/agent/02-…` | — | — | 表加列（改既有的條照第 341 段甲加列，不改舊列）；map/llm「沒列的引用」加 wca |
| `map/iface-check.md` | — | — | 洞 258 補：照 wca、webchat 規範要多兩種，加好之後五種；webchat 沒有 `"ext"`、只看實際 |

版號升法：eca、llm介面、agent 都是補一個名字或全名，不加新東西，升 Z。各份「需要」不用動。

## 新洞（261～288）

暫定的標法照先例（`（這一句暫定，洞 N）`、`（這條暫定，洞 N）`）寫在條文裡，每個洞在 map 說明是誰推的。04a、04b 各九項拿不準逐項成洞；出處表裡標「推的」、又沒被那九項包到的，照條歸成另外的洞。

webchat（`map/webchat.md`）：
- 261 子指令、事件、狀態的名字是第三站取的，他親口只定了 `webchat`。
- 262 六個返回碼怎麼分是推的；3 跟 llm介面的 3 撞意思。
- 263 對話 id 由 W 編、人自己在頁面上開的不認。
- 264 webchat proc 算不算一種 kernel；介面檢查程式只能看實際，SIGKILL 留下的舊 status 檔會被認錯。
- 265 字元怎麼算、上限由 W 回答（頁面算 UTF-16）。
- 266 半截回答不給。
- 267 webchat proc 怎麼起、設定怎麼寫，條文沒寫。
- 268 話寫在 argv 後面的分法比 agent 第1條簡單。
- 269 頁面上那一段不在了怎麼認，要真頁面驗。
- 270 一隻 webchat proc＝一個站一個帳號；log 只記長度與時間。
- 271 對話子指令的細節：ls 的欄、rm 可有可無、rm／forget 的返回碼、帶 --conv 又給 --model 回 2、一次性失敗不留 id。
- 272 斷線＝取消、offline 時不排隊、停時怎麼回。
- 273 哪些必有、哪些可有可無、features。
- 274 hook 的細節（只有 before_send、事件 JSON、擋下回 5、叫不起來記 log）。

wca（`map/wca.md`）：
- 275 「對不上」判得太勤（工具清單一變就重貼）；對得上的定義、截過算對得上。
- 276 刪不掉舊的那一段只警告；新的答到之後才刪。
- 277 強制壓時 ask 先拿到 3。
- 278 agent 第16條的例外：回 6 → compact → retry、一輪只壓一次、沒帶 compact 照樣回 6。
- 279 壓過還超過只截送出去的那一份；第二、三種截法；system 不截。
- 280 檔頭只列 compact、llm-self 兩個擴充。
- 281 llm 中途換成或換掉 webchat轉接時算不算 wca。
- 282 原型認 wca 看檔名 `webchat-llm`。
- 283 擺在 llm kernel 後面、沒帶 llm-self 的不算 wca（第15條要帶 llm-self）。
- 284 工具走文字約定。
- 285 「新的」算到哪、X wca conv 印什麼、X wca new 的做法。
- 286 一次性那種與 compact 那一趟另開一段；--keep 寫在轉接上。
- 287 轉接的返回碼（6 是新的、webchat 的 3 變 1）。
- 288 這版不管的、這版沒有的、被停（第13、14、16條）。

## 04c 第六節核出來對不上的

1. **wca 第5條的引用錯了**（04b 細化第 7 處）：定稿寫「第9條cancel的『等於這一輪沒發生過』」，理由是「草案寫第7條，現行第7條是 ctl 總述」。現行原文那句在 agent 第7條 cancel 那一行（`agent/01-對話-ctl-history.md` 第 35 行）；第9條是 ctl cancel 不給 id 時怎麼丟，引的是第7條。照現行原文改回第7條，記在 map/wca.md 開頭。
2. **洞 258「現在五種」**：04c 要寫成「現在五種」，但 `proto9/py/kinds/` 現在只有 agent、eca、kernel 三個檔（步 4 還沒做）。寫成「照 wca、webchat 規範要多兩種，加好之後五種」，註明 7b6cb2455 只有前三種。
3. **驗收用的 grep 會誤中**：`chat介面` 會中 `webchat介面`、`chat-llm` 會中 `webchat-llm`。改用 `grep -rnP '(?<!web)chat介面|website chat|門口|(?<!web)chat-llm|maigpt-door'`，沒有東西。
4. **README 主線表 wca 那列**：04c 寫「擴充 compact、llm-self ≥ 0.1.0」，照 eca 那列的寫法改成「各 ≥ 0.1.0」。wca 檔頭照定稿原字沒動。
5. **llm.md 第2條 wca 那行**：04c 給的是「wca：它的llm是一支webchat轉接…」，照 eca 那行的寫法改成「wca：wca的llm（X agent llm印的那個）是一支webchat轉接，照這份被叫（wca 第1條）」。
6. **map/agent/02 第61條**：04c 說在第61條那列的備註加字；照 README 規矩（改既有的條時出處表加一列），另加一列，舊列沒動。
7. **「agent 規範逐條在 wca 上怎麼成立」那張表**：04c 要放進 map/wca.md。README 規矩說 map 只放出處與拿不準，所以標題寫成「開頭『agent規範每一條在wca上照舊』的根據」，當那句的出處。
8. 04c 說「17 處」，表其實有 18 列（README 拆成四列）；逐列都做了。條號與原文都對過：README 第 31 行、eca 第一行、llm 第一行與第2條、agent 第61條的括號、map/agent/02 第61條那列、ext/README 第 5 行，都跟 04c 寫的一樣。04c 說不用改的 home.md、ext-common.md、iface-check.md 條文、base、proc、hook、llm-kernel、agent-src 也對過：只有舉例，沒有列種類或領域的清單要跟著改。
9. 兩份定稿引的條號（proc、hook介面、llm介面、基礎通用規範・呼叫、agent・執行中的本體、擴充 compact、llm-self、擴充通用規範）另外對過現行原文，除了第 1 項都對。檔頭「需要」的最低版號抽查過：基礎通用規範 0.4.0（呼叫第3條 a 的 JSON 字串）、agent 0.2.0（`8c4f3e70d` 裡有第9、13、14、16、26、31、37、44條）。

## 實作線（p9-wca-1210 第五站）要知道的

- **條文跟定稿只差一個字**：wca 第5條引 agent 的「第9條cancel」改成「第7條cancel」。行為沒變。
- 條文裡多了「（暫定，洞 N）」，照現在的做法做就好；他之後若推翻某個洞，條文與程式再跟著改。
- llm介面升 0.1.2、agent・執行中的本體升 0.6.1、eca 升 0.14.3：都只是加名字（llm介面第2條與第一行加 wca、agent 第61條括號加 wca、eca 補全名），程式不用跟著改。
- 洞 258 現在寫「要多兩種」：步 4 的 `kinds/wca.json`、`kinds/webchat.json` 加好之後，map 這一句可以改成「現在五種」（交給下一次規範線，或步 4 交完通知我這條線）。
- 定稿「原型怎麼做」的實作細節（UTF-16、conv.json、協定、kinds 檔的內容）沒進規範，只在洞裡當「原型這樣做」提到，照 04a、04b 做就好。
- 隱私：規範與 map 只寫「MaiGPT」，沒有主機名、網址、公司名、對話內容。
