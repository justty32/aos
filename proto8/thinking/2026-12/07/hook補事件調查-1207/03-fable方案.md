這檔是「hook 補 started 事件與 -r 改寫」調查的 fable 設計稿：各方案評估與比較表、推薦與次佳、條文擬稿、給使用者的拍板題、原型要改哪裡。

依據：[02-匯總](02-匯總.md)（F1～F21、P1～P7、W1～W3、S1～S8、R1～R11）、三份蒐集、UA＝`proto9/user-advice/20261207-aos呼叫格式.md`（行號照 12-07 下午的檔案）、原型 `proto9/experiments/agent-1207/agent.py`。全部是推薦與【擬】，沒有一條已定；沒有改任何別的檔。使用者沒有直接講過 `started` 或 `-r`，只有第 124 段「剩下的都得做」。

## 一、先結論

1. **started 推薦 SA**：每次起來都發一次（第一次、start、wake、kernel 再起時的自動 wake），事件 JSON 帶 `"restored": true|false`。agent 分不出 start 與 wake（F10），只分得出本體裡有沒有存著的東西，所以只給這一個區分。
2. **時刻**：`.sock` 開好、它起的 proc 叫醒之後，開 timer 與做第一輪之前。hook 這時回頭 say、emit、看 `kernel ls` 都叫得到。
3. **started 只通知**。hook 失敗不影響 agent 起來。這跟 proto8「after_start 失敗＝起不來」（使用者 11-20、11-21）不一樣，要他點頭（拍板題 2）。要讓它停的 hook 自己叫 `X ctl stop`。
4. **一次性的 `S agent ask` 不發**（沒有 proc，`"agent"` 沒有值，hook 回頭叫不到）。
5. **-r 推薦只開 before_tool、只能換 `args`**。stdout 是一個 JSON 物件 `{"args": {...}}`；空的 stdout 或 `{}`＝不改；非 0、當掉、逾時＝擋（同 `-b`）；返回碼 0 卻不是合法的物件＝擋。
6. **串法**：先跑所有 `-r`（照 ls 順序，後一支看到前一支改過的），再跑所有 `-b`（看最後的版本）。守門的 hook 一定看到實際要跑的那一份。
7. **改完再驗一次 inputSchema**。驗不過就不執行，當這次呼叫的結果回給模型。
8. **誰看到哪一份**：history 裡模型的那次呼叫照模型原本給的；工具收到改後的；before_shell、`tool` 事件帶改後的 `args`，另多一個 `"orig_args"`；回給模型的結果前面多一行，只說被哪支 hook 改過（不印改後的內容，免得把 hook 塞的金鑰寫進對話）。
9. **before_shell 自己不開 -r**。要改指令，在 before_tool 用 `-r` 改 `args`；before_shell 看到的 `command` 是從改後的 `args` 取的。before_shell 擬稿第 3 題照舊選甲。
10. 要動的規範：執行中的本體一版（佔位 v0.1.17，約 22 行）、原始碼一版（佔位 v0.1.7，約 4 行）。呼叫格式、kernel、proc、tooldef 都不動。

## 二、要回答的問題（照匯總 S1～S8、R1～R11）

| # | 問題 | 這份的答案 |
|---|---|---|
| S1 | 什麼時候發 | 每次起來都發（第一次與每次再起） |
| S2 | 怎麼分第一次與再起 | 一個事件，帶 `"restored"` |
| S3 | 什麼時刻 | `.sock` 開好、子 proc 叫醒之後；開 timer、做第一輪之前 |
| S4 | 只能 notify？失敗要不要讓它起不來 | 只能 notify；失敗不管（拍板題 2） |
| S5 | 一次性 ask | 不發 |
| S6 | 原始碼夾怎麼掛、第一次誰收得到 | `S/agent/hooks/started/notify/`，現有擺法就能用；第一次只有原始碼預設的收得到 |
| S7 | 停的那一頭 | 不補（狀態變 stopping 時已經發 `status`） |
| S8 | 事件 JSON | `agent`、`restored`；不帶上次怎麼停的 |
| R1 | 能掛在哪些事件 | 只有 before_tool（拍板題 3） |
| R2 | stdout 怎麼寫 | `{"args": {...}}`；空的或 `{}`＝不改（拍板題 4） |
| R3 | 返回碼、寫壞的 JSON | 非 0＝擋；0 但寫壞＝擋 |
| R4 | 好幾支怎麼串 | 先全部 `-r`，再全部 `-b`（拍板題 5） |
| R5 | 改完再驗 inputSchema | 驗；不過就不執行 |
| R6 | 改工具名、id、via | 不行；stdout 裡有 `args` 以外的鍵＝寫壞＝擋 |
| R7 | 誰看到哪一份 | 見第五節的表 |
| R8 | 要不要告訴模型 | 告訴一行，只說哪支 hook（拍板題 6） |
| R9 | tools call（via=call） | 照吃 `-r`；呼叫的人的 stdout 不加那一行，要知道就看 `tool` 事件 |
| R10 | 原始碼夾、`hook ls` | 第三個資料夾 `rewrite/`；ls 第三個值 `rewrite` |
| R11 | 進不進 log、status | 不進；程式要知道走 `tool` 事件的 `orig_args` |

## 三、方案評估

### started

每個方案固定幾項：hook 分不分得出／對不對得上 proto8／條文成本／原型成本／漏掉什麼。

**SA　每次起來都發，帶 `"restored"`（推薦）**

- 分不分得出：分得出「第一次」與「接著原本體再起」。分不出 start 與 wake，也分不出人叫的還是 kernel 再起時自動叫的（F10）。
- 對 proto8：after_start 就是每次起來都發（P5）；proto8 不分第一次與再起，handler 自己看檔。SA 多給一欄，舊用法都搬得過來。
- timer 擬稿「起來就跑」的用法、使用者專區「再起時對每副身體叫一次 retry」，都要每次都發才用得上。
- 條文約 7 行。原型約 6 行（`restore()` 的回傳值現成）。
- 漏掉：上次怎麼停的。

**SB　只有第一次起來發**

- 用途只剩「初始化一次」。再起時要做事的（撤掉延後關畫面、補通知）沒地方掛，等於 proto8 after_start 只搬了一半。
- 條文約 5 行，原型約 5 行。
- 而且第一次只有原始碼預設的 hook 收得到（F9）：執行中 `hook started add` 的永遠不會被叫到，掛得上卻沒有用。

**SC　兩個事件 `started`、`restarted`**

- 要兩邊都做同一件事的 hook 得掛兩次（或靠 `AOS_HOOK_EVENT` 分）；內建名多佔一個。
- 好處只有「只要第一次的 hook 不用讀 JSON」。業界多是一個事件加欄位（W1）。
- 條文約 8 行，原型約 7 行。

**SD　再多帶上次怎麼停的**

- agent 停的時候要多記一筆；被 kill -9、斷電時記不到，要多一個值「不知道」。kernel 收它（sleep、kernel 停時）跟 `ctl stop` 對 agent 來說都是「被叫停」，分不清。
- 沒有哪個要搬的 proto8 handler 用得到。之後要加，就是事件 JSON 多一個鍵，不破壞 SA。

**時刻 T1／T2**

- T1（`.sock` 開好就發）：hook 回頭 say 得到，但這時它起的子 proc 還沒叫醒，`kernel ls` 看到的是 sleeping。
- T2（子 proc、timer 都起好）：狀態完整，但錯過的 timer 補叫可能先發出 `timer_failed`，排在 `started` 前面。
- **取中間**：`.sock` 開好 → 叫醒子 proc → 發 `started` → 開 timer → 開始做第一輪。這樣 `started` 排在 timer 相關事件的前面，子 proc 也已經起來。
- notify 不等：agent 發完就往下走，不保證 hook 跑完才做第一輪。`.sock` 開好到發事件之間有人 say，那句的 `received` 可能排在 `started` 前面（不保證 `started` 是第一個事件）。

**失敗的處理**

- 只通知（推薦）：照 v0.1.5，notify 不看返回碼。`-b` 只能掛 before_，`started` 掛不上。
- 照 proto8「失敗＝起不來」：要嘛讓 `started` 破例能掛 `-b`，要嘛加一個 `before_start`。兩種都要再定：kernel exec 要「一秒內回完」，hook 逾時卻是 60 秒；起不來時本體留不留、kernel 記什麼狀態；再起時 hook 是存檔帶回來的，一支壞掉的 hook 會讓它永遠起不來，只能去改存檔。
- 現成的替代：hook 判斷不該起來，就自己叫事件 JSON 裡的 `"agent"` 的 `ctl stop`。這是 hook 明說要停，不是「hook 壞了就跟著停」。

### -r

每個方案固定幾項：改得到什麼／模型以為的與實際的差多少／條文成本／原型成本／寫壞時／跟 before_shell、tools call 合不合。

**RA　只有 before_tool，改 `args`（推薦；stdout 形狀另見下）**

- 改得到：模型叫的與 `tools call` 叫的每一次工具呼叫的參數。proto8 第一個要搬的就是這個（before_tool 改 arguments）。
- 差多少：只差一支工具的參數；`tool` 事件帶兩份，查得到。
- 條文約 13 行，原型約 45 行。
- 寫壞時：擋。
- 合不合：before_shell 排在 before_tool 後面，自然看到改後的；`via` 照帶，hook 可以只改模型叫的。

**RB　所有 before_ 都能 `-r`**

- before_received 改 `text`：改的是寫進 history 的那句話。proto8 的做法是原文不留（P3）；說話的人不知道自己的話被改了，`received` 事件要定帶哪一份。用途有（去掉金鑰、加前綴），但現在沒有要搬的 handler。
- before_shell 改 `command`：`command` 是照指標從 `args` 取出來的，改它等於改 `args` 的那一欄，要寫回去再驗一次；同一件事在 before_tool 用 `-r` 就做得到。多開一個入口沒有多出能力。
- before_llm：事件 JSON 只有 `history_len`（F7）。要改得先把整份 system、history、tools 放進事件，很大，而且 hook 就看得到整份對話；要改對話現在有 `history set`、`system set`。
- 條文約 22 行（每個事件一張「能換哪幾鍵」的表），原型約 80 行。

**RC　不加 `-r`**

- 要改就擋下，理由寫「請改成…」，模型自己重叫。模型以為的與實際的永遠一樣。
- 做不到的：不想讓模型看到的改寫（塞金鑰、換成沙盒裡的路徑）；模型不照理由改時只能一直擋。
- proto8 出廠 handler 沒有一支用改寫（P4），所以不做也不會搬不過來；但第 124 段說「剩下的都得做」，放拍板題 3 的丙。

**stdout 的形狀**

- 換鍵的物件 `{"args": {...}}`（推薦）：`{}` 與空的 stdout 都是「不改」，不會有歧義；以後別的事件要開 `-r`（例如 `{"text": "..."}`）是同一個樣子；跟 proto8（P1）與搬移 I12 的草樣一樣。代價是多包一層。
- 整份新的 args：少一層。但 `{}` 是「參數換成空的」還是「不改」會弄錯；以後 before_received 要開時，stdout 變成一個字串，兩個事件兩種讀法。
- `args` 以外的鍵：proto8 是靜默丟掉。這份改成「寫壞＝擋」，照第 18 段「當掉也算擋」的方向：hook 想改工具名卻被悄悄忽略，工具照原名跑，比擋下危險。
- stderr：自己執行時 stderr 預設混進 stdout（呼叫格式第 7 條）。`-r` 的 hook 往 stderr 印東西，JSON 就解不開＝擋。條文提醒一句。

**串法 Q1／Q2**

- Q1 照 ls 順序混排：規則最少。但排在前面的 `-b` 守門 hook 看的是改之前的參數，後面的 `-r` 可以把它改成守門的本來會擋的樣子。要安全，掛的人得自己顧順序，而 ls 的順序是掛上去的先後，改不了。
- Q2 先全部 `-r`、再全部 `-b`（推薦）：守門的一定看到最後要跑的那一份（W2，Kubernetes 的做法）。多一句條文。
- 兩種都一樣的：`-r` 之間照 ls 順序、後一支看到前一支改過的（P2）；任何一支擋下就停，後面的不跑。

**誰看到 V1／V2／V3**

- V1 不告訴模型（proto8、Claude Code）：最省。模型看到結果對不上自己給的參數時不知道為什麼，可能一直重試。
- V2 把 history 裡模型的那次呼叫換成實際跑的：模型下一輪看到的是「自己說了沒說過的話」；hook 塞進去的金鑰也寫進 history。
- V3 留原本的，結果前面加一行（推薦）：模型知道被改過、被誰改；history 沒有被動手腳。只說哪支 hook、不印改後的參數，金鑰不會漏。代價是結果多一行。

## 四、比較表

**started**

| 方案 | 分得出第一次／再起 | 再起時能掛事 | 對得上 proto8 after_start | 內建名 | 條文行數 | 原型行數 |
|---|---|---|---|---|---|---|
| **SA** | 是（一欄） | 能 | 是，還多一欄 | 1 | 約 7 | 約 6 |
| SB | 只有第一次 | 不能 | 只搬一半 | 1 | 約 5 | 約 5 |
| SC | 是（兩個名） | 能 | 是 | 2 | 約 8 | 約 7 |
| SD | 是，再加停因 | 能 | 是 | 1 | 約 11 | 約 20 |

**-r**

| 方案 | 改得到 | 模型以為的與實際的 | 新東西 | 條文行數 | 原型行數 |
|---|---|---|---|---|---|
| **RA** | 工具的參數 | 差一支工具的參數，有一行告知 | 一個旗標、一個資料夾名、ls 一個值、事件多一鍵 | 約 13 | 約 45 |
| RB | 參數、收進來的話、指令、（問模型的內容） | 連說話的人的原話都可能不一樣 | RA 的全部＋每個事件一張表 | 約 22 | 約 80 |
| RC | 無 | 永遠一樣 | 無 | 0 | 0 |

## 五、其餘各點的決定與理由

**誰看到哪一份（R7）**

| 誰 | 看到的 |
|---|---|
| before_tool 的 notify hook | 模型（或呼叫的人）原本給的。現在就是先排隊再跑能擋的（F5），不變（約束 7） |
| before_tool 的 `-r` hook | 前一支 `-r` 改過的；有改過時多一個 `"orig_args"` |
| before_tool 的 `-b` hook | 全部 `-r` 跑完的那一份；有改過時多 `"orig_args"` |
| before_shell（擬）的 hook | `args` 是改後的，`command` 從改後的取；有改過時多 `"orig_args"` |
| 工具 | 改後的 |
| `tool` 事件 | `args` 是實際交給工具的；有改過時多 `"orig_args"`；`result` 是工具回的原樣，不含告知的那一行 |
| history 裡 assistant 的 calls | 模型原本給的 |
| 回給模型的結果 | 第一行 `(arguments rewritten by hook <名字>[, <名字>...])`，後面是工具的結果 |
| `tools call` 的人 | stdout 是工具的結果原樣，不加那一行（腳本要讀 stdout）；要知道看 `tool` 事件 |

**再驗 inputSchema（R5）**：`-r` 全部跑完後驗一次（不是每支之後都驗），在 `-b` 之前。驗不過：不執行、不跑 `-b`、不發 before_shell；錯誤當這次的結果回給模型，寫明是哪幾支 hook 改的。理由：v0.1.4「叫工具前先驗參數」說的是工具收到的參數，不再驗就繞過了。沒有 hook 真的改（全部回空的）就不用再驗。

**不能改的（R6）**：`name`、`id`、`via`。改名等於換一支工具，繞過 tools 名單與那支工具的 inputSchema。

**被擋的幾種寫法**（都照 v0.1.5 擋工具那條：不執行、理由當結果回給模型、不發 `tool` 事件、不算進 done 的 `"tools"`）：`-r` 返回碼非 0（理由是它的 stdout）；當掉、逾時；返回碼 0 但 stdout 不是 JSON 物件、有 `args` 以外的鍵、`args` 不是物件；改完驗不過。

**碰不到 `-r` 的**：timer 到點叫的東西（timer 擬稿：不經過 before_tool）；emit 發的事件（`timer_failed`、`new_mail`、goal 的三個，只通知）；`started`、`cancelled` 這些不是 before_ 開頭的內建事件；hook、llm 自己。`hook started add -r`、`hook before_llm add -r` 都回非 0，並列出能改寫的事件（現在只有 before_tool）。

**`-r` 與 `-b` 一起給**：`-r` 隱含 `-b`，兩個都寫不算錯，就是 `-r`。

**存檔（v0.1.9）**：hook 的種類（notify、blockable、rewrite）跟著存，再起接著用。舊存檔沒有這一欄照舊讀。改寫本身不留狀態：停的那一刻正在跑的那一輪照 cancel 拿掉（原型洞 90），不會有「改到一半」。

**cancel**：`-r` 的 hook 正在跑時這一輪被 cancel，照現在 `-b` 的行為，不另寫條文。

**started 與 emit**：`started` 加進內建名，emit 不能發（同 `cancelled`）。已經有人在 emit 自己的 `started`、hook 掛在上面的，新版起來時那支 hook 會被叫到（v0.1.6「撞了也不管」）。

**原始碼夾**：`S/agent/hooks/started/notify/` 照原始碼 v0.1.3 就能用，不用新條文。`rewrite/` 是新的資料夾名，要開一版。

## 六、推薦與次佳

**推薦：SA＋只通知；RA＋換鍵的物件＋先 -r 後 -b＋再驗＋告知一行。**

1. `started` 用現成的 notify，新東西只有一個事件名與一個鍵。
2. `-r` 只開 before_tool：要搬的只有這一個，別的事件沒有人在用。以後要開別的事件，stdout 的樣子不用換。
3. 擋法、逾時、理由全部照 `-b`；「不改」與 `-b` 的「放行」完全一樣（空的 stdout、返回碼 0）。把一支 `-b` 的 hook 改掛成 `-r`，行為不變。
4. before_shell 擬稿不用改：它排在後面、看改後的。
5. 代價：模型給的與實際跑的可以不一樣（有一行告知、`tool` 事件有兩份）；hook 的種類從兩種變三種。

**次佳（started）**：SC 兩個事件名。使用者覺得「讀 JSON 才分得出來」麻煩時用。

**次佳（-r）**：RC 這版不做，只留 `started`。理由是 proto8 出廠沒有一支 handler 用改寫；等真的有人要再開。少約 15 行條文、45 行原型。

**不建議**：RB 全開。before_received 改話、before_llm 改內容各有自己的「誰看到哪一份」要定，現在沒有東西可驗。

## 七、條文擬稿（全部【擬】；版號是 AI 取的佔位，進 UA 時重編）

版號說明：UA 裡執行中的本體到 v0.1.13；今天別的擬稿佔了 v0.1.13～v0.1.16（before_shell、tools call 用 13；llm kernel、timer 用 14；mail、用量、盟約用 15；compact 用 16），這份先寫 v0.1.17。原始碼在 UA 到 v0.1.5，「檢查時呼叫」擬稿佔了 v0.1.6，這份先寫 v0.1.7。

```
aos agent規範v0.1.17・執行中的本體（hook補started事件與-r改寫）【擬】：
    1.started：這隻起來時發的內建事件，加進v0.1.5的現有事件；v0.1.6的emit不能發它（同cancelled）。
        每次起來都發一次：第一次被kernel exec起來，與每次被kernel再起（v0.1.9：start、wake、kernel再起時的自動叫醒）。
        事件JSON：{"agent", "restored": true或false}。restored是true＝這次是接著原本體裡存的東西起來的（v0.1.9）；false＝第一次。
            分不出是start還是wake，也不帶上次是怎麼停的。
        什麼時候發：它的.sock開好、它起的proc叫醒之後（v0.1.10），開始做第一輪之前。hook這時回頭叫它（say、emit、status…）叫得到。
        只通知：不是before_開頭，-b、-r都掛不上。hook失敗不影響它起來；要它停，hook自己叫 "agent" 的 ctl stop。
        第一次起來時，收得到的只有原始碼預設掛的（S/agent/hooks/started/notify/）；跑著時才掛上的，下一次再起才收得到（v0.1.9：hook接著用）。
        原始碼的一次性 agent ask（原始碼v0.1.1）不發。
        停的那一頭不另加事件：狀態變成stopping時已經發status（v0.1.5）。
    2.hook <事件> add -r|--rewrite [-t|--timeout S] <target>：能改寫的hook。-r隱含-b（-r與-b一起給就是-r），等它跑完才往下做。
        現在只能掛在before_tool上；掛在別的事件上，返回碼非0，stdout用英文說明並列出能改寫的事件。之後要加再加。
        hook的返回碼與stdout：
            返回碼非0、當掉、逾時：擋，照v0.1.5的-b（stdout當理由）。
            返回碼0、stdout是空的（或只有空白）、或 {}：不改，放行。
            返回碼0、stdout是 {"args": {...}}：這次呼叫的參數整份換成它。
            返回碼0但寫壞了（不是一個JSON物件、有 "args" 以外的鍵、"args" 不是物件）：擋，理由用英文說明是哪支hook。
                自己執行的hook，stderr預設混進stdout（呼叫格式第7條），要印別的東西自己導開。
        只能換參數；工具名、id、via（tools call擬稿）換不了。
        順序：驗inputSchema → before_tool的-r（照ls的順序，後一支拿到的 "args" 是前一支改過的）→ 有改過就再驗一次inputSchema → before_tool的-b → before_shell（擬）→ 執行。
            任何一支擋下就停，後面的不跑。再驗不過：不執行，錯誤當這次呼叫的結果回給模型（同v0.1.4），並說明是哪幾支hook改的。
        誰看到哪一份：
            不帶-b的hook（只通知）：照舊，拿到的是改之前的。
            -r之後的每一支hook（後面的-r、-b、before_shell的）與tool事件："args" 是改過的，多帶 "orig_args": 改之前的那一份。沒改過就沒有 "orig_args"。
            工具：收到改過的。
            history裡模型的那次呼叫：照模型原本給的，不改。
            回給模型的結果：前面多一行 (arguments rewritten by hook <名字>)，好幾支就用逗號列出；不印改後的參數。tool事件的 "result" 不含這一行。
        外面用tools call叫的（擬稿，via是call）一樣經過-r；它的stdout是工具的結果原樣，不加那一行。
        timer到點叫的（擬稿）不經過before_tool，所以改不到；emit發的事件只通知，也改不到。
        hook <事件> ls、hook ls -a 的那一欄多一個值：rewrite（原本是blockable或notify）。
        被kernel再起時（v0.1.9），hook是哪一種跟著接著用。

aos agent規範v0.1.7・原始碼（hook多一種擺法）【擬】：
    S/agent/hooks/<事件>/rewrite/：一個hook一個，放在這裡的就是-r的（執行中的本體v0.1.17第2條）；逾時照v0.1.3用預設60秒。
        只有能改寫的事件底下的rewrite/算數（現在只有before_tool）。
    S agent hook <事件> ls、S agent hook ls -a（v0.1.2）的那一欄一樣多一個值rewrite。
    started的hook照v0.1.3擺在 S/agent/hooks/started/notify/，不用另外定。
```

before_shell 擬稿那句「只能放行或擋，不能改指令」照留，建議補半句：「要改，在 before_tool 掛 -r 改參數；before_shell 拿到的是改過的」。

## 八、拍板題初稿（7 題）

**第 1 題　`started` 什麼時候發、hook 怎麼分第一次與再起**
- 甲【推薦】每次起來都發；事件裡帶 `"restored": true|false`。分不出是 start 還是 wake。
- 乙 只有第一次起來發。再起時要做事的 hook 沒地方掛；跑著時才掛上的永遠收不到。
- 丙 兩個事件名：`started`（第一次）、`restarted`（再起）。兩邊都要的 hook 得掛兩次。
理由：proto8 的 after_start 就是每次都發；timer「起來就跑」、使用者專區「再起時 retry」都要再起時也發。

**第 2 題　`started` 的 hook 失敗，agent 要不要跟著起不來**
- 甲【推薦】不要。只通知，失敗不管。要它停的 hook 自己叫 `ctl stop`。
- 乙 要，照 proto8（你 11-20「四個點都跟著停」、11-21「daemon 也停」）。要讓 `started` 破例能掛 `-b`，或加一個 `before_start`；還要定 kernel exec「一秒內回完」怎麼跟 hook 的 60 秒合、起不來時 kernel 記什麼。一支壞掉的 hook 存在本體裡，會讓它每次再起都起不來。
理由：甲不加機制。但這是改掉你在 proto8 定過的事，所以要問。

**第 3 題　`-r` 能掛在哪些事件上**
- 甲【推薦】只有 before_tool，改工具的參數。
- 乙 再加 before_received，改收進來的那句話。說話的人的原話不留（proto8 是這樣），`received` 事件帶改後的。
- 丙 這版不做 `-r`，只做 `started`。要改就擋下、理由寫「請改成…」，模型自己重叫。
理由：要搬的只有 before_tool 改參數；proto8 出廠的 handler 沒有一支真的用改寫。before_llm 的事件裡沒有內容，不列。

**第 4 題　`-r` 的 hook 怎麼把新的參數交出來**
- 甲【推薦】stdout 一個物件 `{"args": {...}}`；空的或 `{}` 就是不改。以後別的事件要開，樣子一樣。
- 乙 stdout 直接是整份新的參數；空的就是不改。少一層，但 `{}` 會被當成「參數換成空的」。
兩種都一樣：非 0、當掉、逾時＝擋；返回碼 0 卻寫壞＝擋。

**第 5 題　同一個事件上有 `-r` 也有 `-b`，誰先跑**
- 甲【推薦】`-r` 全部先跑（照 ls 順序，一支接一支），再跑 `-b`。守門的 hook 一定看到最後要跑的那一份。
- 乙 全部照 ls 順序混著跑。規則最少；但先掛上的守門 hook 看的是改之前的，後面的 `-r` 改成什麼它不知道。
理由：ls 的順序是掛上去的先後，事後調不了。

**第 6 題　參數被改了，模型知不知道**
- 甲【推薦】知道一行：結果前面加 `(arguments rewritten by hook <名字>)`，不印改成什麼。history 裡它自己的那次呼叫不動。
- 乙 不告訴（proto8 與 Claude Code 是這樣）。結果對不上時模型不知道為什麼。
- 丙 把 history 裡它的那次呼叫換成實際跑的。模型看到自己沒說過的參數；hook 塞的金鑰會進 history。
三種都一樣：`tool` 事件帶實際跑的 `args`，有改過多帶 `orig_args`。

**第 7 題　before_shell（另一份擬稿的第 3 題）要不要也能改指令**
- 甲【推薦】不要。before_shell 只放行或擋；要改指令，在 before_tool 掛 `-r` 改參數，before_shell 看到的就是改過的。
- 乙 before_shell 也能掛 `-r`，改 `command`；agent 把它寫回參數裡指標指的那一欄，再驗一次。同一件事兩個入口。
理由：指令本來就是參數裡的一欄。

**不問，AI 取的（做了會報）**

1. 鍵名 `restored`、`orig_args`；旗標 `-r|--rewrite`；資料夾名與 ls 的值 `rewrite`。
2. `started` 發在子 proc 叫醒之後、開 timer 之前；不保證是這次起來的第一個事件（發之前就收下的話，`received` 可能排在前面）；不等 hook 跑完就開始做事。
3. 一次性的 `S agent ask` 不發 `started`。
4. `started` 不帶上次怎麼停的、不帶停著幾句話（hook 自己問 `"agent"`）。
5. `-r` 全部跑完才再驗一次，不是每支之後都驗；沒有 hook 真的改就不再驗。
6. stdout 有 `args` 以外的鍵算寫壞、擋（proto8 是靜默丟掉）。
7. 告知的那一行不印改後的參數；`tool` 事件的 `result` 不含那一行；`tools call` 的 stdout 不加那一行。
8. 只通知的 before_tool hook 照舊看改之前的（不讓舊 hook 的行為變）。
9. 掛 `-r` 在不能改寫的事件上回非 0（包括 before_received、before_llm、before_shell）。
10. 內建事件多一個 `started`，原型 emit 的英文訊息跟著改。

## 九、原型要改哪裡（`proto9/experiments/agent-1207`，只估、沒動）

| 檔／函式 | 動什麼 | 約幾行 |
|---|---|---|
| `agent.py:9` `EVENTS`、`check_emit` | 加 `'started'`；訊息裡的個數改掉 | 2 |
| `agent.py:1319` `run()` | 記下 `restore()` 的回傳；`wake_all()` 之後、開 loop 之前 `a.fire('started', {'restored': …})` | 4 |
| 新常數 | `REWRITE = {'before_tool': ('args',)}` | 1 |
| `load_source`（約 149～160） | 資料夾名清單加 `rewrite`；事件不在 `REWRITE` 裡就略過並警告 | 5 |
| hook 表、`save`／`restore` | 每個 hook 多 `"rewrite": bool`；舊存檔沒有就當 False | 3 |
| `h_hook` add、`hook_lines` | `-r|--rewrite` 旗標（隱含 blockable）；檢查事件在 `REWRITE` 裡；ls 印第三個值 | 10 |
| `gate()`（約 404） | 分兩段：先跑 rewrite 的（解 stdout、檢查鍵、換進 data、記下誰改的），呼叫端給的 `recheck` 回呼再驗，再跑 blockable 的；回傳多帶改後的 data 與改的 hook 名 | 25 |
| `run_tool`（約 691） | 用 gate 回來的 `args`；`orig_args` 放進 `tool` 事件；回給模型的結果前面加一行 | 10 |

程式合計約 60 行。`fire()`、`hook_loop`、`say`、`run_round` 不用動。

`run.sh` 新測項約 22 個：
- started：第一次起來原始碼夾的 hook 收得到、`restored` 是 false；`kernel start`、`wake` 之後收得到、是 true；跑著時掛的下次才收到；hook 裡回頭 `say` 叫得到；hook 回非 0 不影響；emit 發不了；`-b`、`-r` 掛不上；一次性 ask 不發。
- -r：改了工具收到新的；空的與 `{}` 不改；非 0 擋、理由回模型；逾時擋；不是 JSON 擋；有 `name` 鍵擋；兩支 `-r` 串起來；`-b` 看到改後的與 `orig_args`；notify 看到改前的；改完驗不過不執行；`tool` 事件有 `orig_args`；history 的 calls 是原本的；結果第一行有 hook 名；`hook ls` 印 `rewrite`；原始碼夾 `rewrite/`；再起後還是 `-r`；掛在 before_llm 上回非 0。

## 十、證據不足

1. **使用者沒講過 `started` 與 `-r`**。兩件事都是搬移 I12 的草樣加上第 124 段「剩下的都得做」。尤其 `-r`：proto8 出廠沒有 handler 在用（P4），他可能覺得不需要（拍板題 3 丙）。
2. **業界那份全憑記憶**（Claude Code 的 `updatedInput`、SessionStart 的 `source`、Kubernetes 的順序），沒有上網核對。這份只用了大方向，沒有照抄欄位名。
3. **proto8「after_start 失敗＝起不來」的原話**我只看到匯總 P6 的轉述，沒有回去讀 11-20、11-21 的原文；拍板題 2 引用時要再對。
4. **`started` 與 `received` 誰先**：`.sock` 開好到發事件之間的那個空隙只推理、沒實驗。要保證 `started` 是第一個，得先把事件排進列、再開 `.sock`，但那樣 hook 回頭叫可能碰到還沒開好的 `.sock`。
5. **timer、before_shell、tools call 都還是擬稿**：這份寫的順序（子 proc → `started` → timer；驗 → `-r` → 再驗 → `-b` → before_shell）建在它們上面，哪一份改了這裡要跟著對。tools call 外面叫的 `id` 兩份草稿寫法不一（`call-1` 與 `null`），這份沒碰。
6. **stderr 混進 stdout 會弄壞 `-r` 的 JSON**：原型 `call_capture` 是 `stderr=subprocess.STDOUT`。這份選「寫壞就擋」；走 `.sock` 的 hook 怎麼樣沒有試。實際寫 hook 的人可能常踩到，要不要讓 agent 叫 `-r` 的 hook 時把 stderr 分開，沒有處理。
7. **告知的那一行對模型有沒有用**沒有驗（模型會不會因此亂猜、或把那一行當工具的輸出）。
8. **事件 JSON 的鍵名（`name`、`args`、`id`）到現在不是條文**（原型洞 25）。這份的條文直接用了 `"args"`、`"orig_args"`，等於預設那幾個鍵名會被寫明。
9. **原型行號是 12-07 下午讀到的**，別的線正在改，動手前要重對。
