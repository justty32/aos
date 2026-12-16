# impl-webchat-1216：webchat 程式跟上 spec-new/webchat 與 base/call

← [2026-12-16](../README.md)

使用者 12-16 定「程式照規範」。範圍是 proto9/experiments/agent-1207 的 `webchat`、`webchat-llm` 和它們用到的 `wc*.py`。對照的規範：spec-new/webchat（readme、main、main-send、main-queue、main-stage、main-detail、optional、hook）、base/call（每一級都收 help、不認得的字回 2、共通返回碼），寫法照 spec-new/impl。沒有 commit，也沒裝進 `~/aos/home`。

## 改了什麼（一條一條對過規範）

| 對不上的 | 規範 | 改成 |
|---|---|---|
| `webchat` 這一級不收 `help` | base/call「help」 | `W webchat help`（`W/webchat help` 也一樣）一個字一行「字 TAB 一句」。可有可無的字（`rm`、`hook`、`reload-page`）conf 的 features 有才列，`models` 不列。`help x` 回 2。`W help`、`webchat hook help`、`webchat hook <event> help` 本來就有 |
| 不認得的字、沒給字 | proc「Unknown calls」 | 改用 `L.unknown_word`：回 2，stdout 說這一級收哪些字、叫 `webchat help`。`queue`／`limit`／`status`／`state`／`features` 後面多給字也回 2，另外說明。沒有的可有可無項一律回 2「has no …」（統一走 `self.feature`，`rm`、`reload-page` 裡重複的檢查拿掉） |
| `send -t` 沒把 hook 的時間算進去 | main-send「send -t」：從 W 收到這次呼叫起算、含排隊 | Job 多一個 `t0` 參數，期限從收到呼叫起算；hook 跑完時間已經到了就回 1，不排隊 |
| W 斷線時把佇列裡等著的 send 收掉（回 5 或 1） | main-queue「Queue」：只寫斷線時新的 send 不排隊 | 等著的留在佇列，`-t` 到了回 1（「still waiting in line」） |
| 「忙」的判法：`ls` 只看正在送的；`rm`／`forget` 連排隊中的也算 | main「ls」「rm」「forget」：忙＝正在送或正在出字 | 三處都用 `busy_sessions()`（交給分頁的才算）。W 自己的 rm 避免重複排的檢查改名 `has_job` |
| `queue` 也列 rm、reload-page 的 job；running 那列的秒數從分頁接手才算 | main-queue「webchat queue」：列的是話 | 只列 send；秒數一律從 W 收到呼叫算起 |
| stopping 時 status 少了 rm-by-hand、max_sessions、max_sends 那幾行 | main-queue「Limit…」、main-stage「Who deletes」：第一行後面列一行 | stopping 也接 `status_more()` |
| 停的時候 send 的返回碼 | main-queue「When W stops」：正在送的按停、回 3 | 先照規範改成一律回 3；使用者 12-16 裁定後改成：真的送進去的（phase sent）回 3，只打了字、還沒送進去的回 1，也不記成一段對話。W 自己的 rm、reload 回 1 |
| 轉接器一次性模式沒帶 `--from` | main-queue「--from」：程式一律報名字 | 帶 `AOS_AGENT_SELF`，沒有就帶 `webchat-llm` |
| `W webchat send help` 把「help」當一句話送出去 | 使用者 12-16 裁定（規範之後補） | 回 send 的 help：每個旗標一行「字 TAB 一句」，`--model`／`--effort` 要 features 有開才列。`send help x` 回 2。`send --new help` 也回 2，並說明要送「help」這幾個字就從 stdin 給，或寫在 `--` 後面。字表在 wcbase 的 `SEND_HELP` |
| hook 登記不認得的事件 | hook.md：非 0、列出有的事件；call.md：2 | **本來就是 2**，訊息會列出 before_send。沒改 |

`max_sends`、`reload-page` 照留（規範那邊另外有人在補）。

格式：動到的檔第一行都改成 200 字以內，多的移到下面的註解；動到的檔裡「rule N」「04a」這類舊編號，一律改成引 spec-new 的節名（例：`"send -t"`、`"When W stops"`）。動到的檔都在 300 行內（webchat 194、wcsend 249、wcsession 260、wcpage 289）。help 的字表放在 wcbase 的 `HELP`／`OPTIONAL`。agent-1207/README 的 webchat 那一列改成「叫法在 `W webchat help`」。

改的檔：`webchat`、`webchat-llm`、`wcbase.py`、`wcsend.py`、`wcsession.py`、`wcpage.py`、`wcreload.py`、`README.md`（都在 proto9/experiments/agent-1207）。

## 測試

都在 `~/.aos/scratch/webchat-1216/`，用的是假頁面，沒碰活的 webchat（41319 埠那隻）：

- 舊的測試套件 35～41 節和 `tests/fake-page`，從 git `7c5891250^` 取出來放在 `old/`，跑法 `old/run-webchat.sh`（改成到 repo 的 agent-1207 跑程式）。這套跟現在的程式本來就有 34 項對不上，都是舊測試過時（例如 limit 50 撞上「Does not fit」、W/log 沒開）。改之前 257 過、34 不過；改之後 254 過、37 不過，多的 3 項只是錯誤訊息字句換了（35.17 兩項、36.3），沒有其他退步。裁定後的改動再跑一次，結果相同。
- 新寫的第 50 節 `old/tests/50-webchat-1216.sh`（跑法 `old/run-new.sh`）有 46 項，全過。裁定後新加的：`send help`、`send help x`、`send --new help`，`-- help` 和從 stdin 給 help 都照常送出；停的時候打了字的回 1、送進去的回 3（最後一行是它的 id）。其他的：各級 help、不認得的字、沒給字、`queue x`、`models`、沒開的 `reload-page`；hook 登記不認得的事件；-t 算進 hook 的 2 秒（-t 1 回 1、什麼都沒送到頁面；-t 4 大約 4 秒就回 3，不是 6 秒）；busy（排隊中的 `forget` 回 0，正在送的 `rm` 回 1，之後排隊的那句拿到 4）；queue 的格式；斷線時等著的那句留到 -t 才回 1；webchat-llm 的 log 是 `from webchat-llm`；停的時候 typing 中的 send 沒記成對話；stopping 時 status 有 rm-by-hand 和 max_sessions 兩行。
- 同一份第 50 節拿 HEAD 的程式（`head/`）跑：18 項不過，等於這些測試真的測得出改動。50.2（hook 事件）HEAD 也過，所以這一條本來就對。
- 測完沒留下任何程序：「end.2」檢查有過，`pgrep` 也是空的。

## 沒測到的

- 真的瀏覽器頁面和 Tampermonkey 腳本都沒碰：reload-page、--model／--effort、真頁面上「正在打字時按停」腳本實際怎麼做（會不會把打了一半的字送出去）。
- wca 整條（agent 加 webchat-llm 接同一段，wcllmsession）只靠舊套件 39、41 節跑過，那邊的程式沒改。

## 規範的疑點與使用者 12-16 的裁定

第 1、2、4、5 點使用者已經裁定，只改程式，規範之後由別人補；我沒動 spec-new、spec-zh。

1. 「When W stops」說正在送的回 3。可是還在打字、沒送進去的也回 3，叫的人就會以為「已經送進去了、不要再送」，其實那段對話沒變（照 1 的意思比較準）。**裁定：回 1**（只有真的送進去的才回 3），已改。
2. 「webchat queue」說「seconds so far」，沒說從什麼時候算起。我取 W 收到呼叫那一刻（跟 -t 一樣）。**裁定：照這樣。**
3. `queue` 只列話，可是 W 自己的 rm、reload 也佔「同時送幾句」的名額（這是實作），所以會看到 `running 0/1`，送話卻還在等。
4. 斷線時佇列裡等著的那句，規範沒寫要怎麼辦；現在等到 -t 才回 1。如果頁面已經說要人來處理（human），等著的那句最後也只回 1，不是 5。**裁定：-t 到了回 1，照這樣。**
5. `W webchat send help` 會把「help」當成一句話送出去：send 是動作字、不算一級。base/call 沒說動作字後面的 help 怎麼處理。**裁定：回 send 的 help**，已改（見上面的表）。
6. `--from` 最長 256 字、不能有空白。如果 `AOS_AGENT_SELF` 超過 256 字，轉接器會拿到 2。
7. webchat 的 3 和 base/call 共通的 3 意思不一樣（impl-agent-1216 已經記過）。
