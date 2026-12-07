# 01 蒐集：proto8 的 hook 現況（為 `started` 事件與 `-r` 改參數旗標備料）

範圍：`proto8/py/aos/apps/hook/`、`apps/agent_fsm/`、`agentlib/hooks.py`、`agent_hooks.py`、`apps/eca|mcp/hooks.json`、`py/tools/aos/kernel/hooks.py`、`knowledge/aos/`、`cpp/aos-loop/docs`、`templates/agents/*`。
以下路徑都在 `/home/guanyu/repo/aos/proto8/` 底下（簡寫成 `py/…`）。引用格式 檔:行。
已有的摘要 `proto8搬proto9調查-1207/01-蒐集-agent-tools.md` 約 100-115 行（1.7 hook 表）我逐項對過原始碼，**內容吻合**，下面標出它沒寫到的細節。

---

## 一、loop 的 4 個點（after_start / after_stop / before_run / after_run）

### 1.1 怎麼接線（不是 Python 引擎發的，是 aos-loop 起 `aos-hook fire`）

- agent-fsm 範本 `templates/agents/agent-fsm/loop.json`：`on_start` = `aos-hook fire -q --stop-on-nonzero --def $AOS_CD after_start`，`on_stop` 同理 after_stop。eca-claude 的 loop.json 一樣寫法（`templates/agents/eca-claude/loop.json`）。
- `on_before_run`／`on_after_run` 預設**不接**（loop.json 的 description 寫明：要自己加那兩個鍵再重啟）。`py/aos/apps/hook/README.md` 「範本與編譯出的 loop.json」段：編譯時有 hook 掛那兩點才寫進去。
- aos-hook 本身只是「照名字依序起 handler、交回退出碼與 stdout」，不讀宣告（`py/aos/apps/hook/README.md` 開頭與「規矩」段；`py/aos/hook_run.py:1-3`）。
- `loop_hooks.json` 「只是參考，aos-hook 不讀它」（README 表格第 `loop_hooks.json` 列）。

### 1.2 after_start 什麼時候發

| 情況 | 會不會發 | 出處 |
|---|---|---|
| 第一次起 | 發：在讀完舊 state 之後、身體第一次跑之前，只發一次 | `cpp/aos-loop/docs/01-用法.md:28`；`py/aos/apps/hook/loop_hooks.json:4`（"before the first run of its body"） |
| auto_restart 重起 | **發**（是新的一支 loop） | `cpp/aos-loop/docs/01-用法.md:84`；`loop_hooks.json:4`（"also after a wake or an auto_restart"） |
| 開門 wake（sleep 後叫醒） | **發**（新的一支） | 同上 |
| daemon 被 kill -9 後 adopt 接回的 loop | **不發**（沒重起） | `cpp/aos-loop/docs/01-用法.md:84` |
| 被 SIGKILL 殺掉 | after_stop 跑不到；下次起來 after_start 照發 | `loop_hooks.json:4,12`；`01-用法.md:28` |
| 設定檔讀不了（loop 沒起來） | on_start／on_stop 都不跑 | `01-用法.md:28` |

結論：after_start = 「這支 loop 行程新起來了」，**不分第一次或重起**，事件本身**沒有任何欄位**告訴你是哪一種。

### 1.3 handler 收到什麼

- stdin：只有 `event`、`hook`、`stack` 三鍵（`loop_hooks.json:2,5-7`；`hook_run.py:12-14` 事件檔 `STACK/hookeds/NAME/event.json` = 資料加 event/hook/stack）。aos-hook 的事件資料來源是它自己的 stdin，aos-loop 起它時 stdin 接 `/dev/null` → 空物件 `{}`（`py/aos/apps/hook/README.md`「stdin 一定會被讀到底」）。
- 環境變數：after_start **沒有** `AOS_LOOP_*`。`AOS_LOOP_CODE／SIGNAL／CAUSE` 只在 `on_stop` 期間才設，aos-loop 一起來就 `unsetenv`，所以 on_start 與身體都看不到（`cpp/aos-loop/docs/01-用法.md:29-30`）。`knowledge/aos/me/self_hook.md` 的範例也說「`after_start` 這三個變數是空的」。
- after_stop 的 `AOS_LOOP_CAUSE` 值：stop、sleep、remove、shutdown、stuck、signal、max、body_exit、error 或空（`loop_hooks.json:16`）。
- before_run 有 `AOS_LOOP_RUNS`；after_run 有 `AOS_LOOP_RUNS／RUN_CODE／RUN_SIGNAL／RUN_MS`（`loop_hooks.json:24,35-36`）。
- `AOS_STACK`（handler 內）= `STACK/hookeds/NAME/`；要拿 agent 的 stack 讀事件的 `stack`（`loop_hooks.json:7`；`py/tools/agent/screen_linger/_entry` 的 HELP 明寫「Use the event's stack, not the handler's AOS_STACK」）。

### 1.4 能不能攔

- after_start **不能攔**，但**失敗會讓 loop 收工**：「身體一次都不跑、after_stop 照跑」（`loop_hooks.json:9`；`01-用法.md:54`：`PointFailed on_start …`，以它的碼收工，逾時／起不來=1）。
- 四個點都一樣：非 0 = 收工；唯一例外 `before_run` 退 10 = 跳過這圈（不算次數、不發 after_run、等 interval_ms 再問）（`loop_hooks.json:2,28`；`cpp/aos-loop/docs/03-元素等.md:43`）。
- `after_stop` 失敗：本來要退 0 才改用它的碼，否則碼不變、只一行 warning（`loop_hooks.json:18`）。
- aos-daemon 也繼承 on_start／on_stop，失敗同樣收工（`01-用法.md:55`，使用者 11-21「daemon 也停」）。
- 沿革：11-11 原本只 warning；11-20 使用者「四個點都跟著停」（`01-用法.md:54`）。

### 1.5 出廠 handler 誰用 after_start

| handler | 掛哪 | 做什麼 | 出處 |
|---|---|---|---|
| `screen_linger_start`（`py/tools/agent/screen_linger`） | after_start | 撤銷「延後關畫面」的待辦單（`cli_linger.cancel`）。after_stop 對應的 `screen_linger_stop` 排單（預設 600 秒，`cli.json screen_close_after_s`） | `templates/agents/eca-claude/hookeds.json`（screen_linger_start/stop）；`screen_linger/_entry`；`py/aos/agentlib/cli_linger.py` |
| 同上，eca-pi、eca-claude-alt、start-api/start-eca 的 ann | 同 | 同 | `grep` 命中 `templates/agents/eca-pi/hookeds.json`、`eca-claude-alt/hookeds.json`、`templates/starts/start-*/agents/ann/hookeds.json` |
| agent-fsm 範本 | **沒有**掛 after_start 的 handler（`hookeds.json` 只有 context_wrap、timer、brain_notify、mail_notify，全是 on_clock／brain_failed）；描述文字列出 after_start 但沒條目 | `templates/agents/agent-fsm/hookeds.json` |

screen_linger 為了「失敗會讓 loop 收工」而**一律吞錯、退 0**，只印 warning（`screen_linger/_entry` 末段註解：「掛在 after_start／after_stop：失敗會讓 loop 收工（11-21 沒有 on_error 了），所以只提醒」）。這是一個明確的 handler 寫法教訓。

### 1.6 「重起 vs 第一次」目前在 proto8 怎麼分

- loop 層：**不分**。after_start 事件無旗標；handler 想知道，只能自己查檔（例如 `history.jsonl` 非空、`notified.json` 有沒有）。
- 實際例子：mail_notify 用「有沒有 notified.json 與非空 history.jsonl」判斷「全新起」或「等同 wake」（`templates/agents/agent-fsm/hookeds.json` description：「on a fresh start (no notified.json and no non-empty history.jsonl yet) waiting letters are only marked as known; a stack that already ran … is treated like waking up」）。
- on_clock 事件有 `first`（true = 起來／wake／重起後第一次）、`last_cycle`、`missed`（`py/aos/apps/agent_fsm/hooks.json` on_clock input 鍵：`clock, cycle, interval_ms, first, last_cycle, missed, config`；`self_hook.md` 「The on_clock hook」：「runs once right after you start, wake up or restart (field first: true …)」）。**這是目前唯一的「剛起來」指示**，但它也不分首次與重起。
- `on_clock` 睡眠期間不跑，睡醒補一次，不告訴睡多久（`self_hook.md` 同節）。

---

## 二、agent-fsm 的 9 個點與「改欄位」的規矩

規矩寫在程式裡（`py/aos/agentlib/hooks.py`），宣告 `apps/agent_fsm/hooks.json` 只是參考（`hooks.json` description；`hooks.py:3-11`）。11-21 使用者選「第四層」：引擎只跑 handler，「發事件的程式自己決定」意思（`hook_run.py:3-5`；`thinking/2026-11/21/aos-hook-簡化-1121/07-使用者已答.md:17`「庫也極簡」）。

### 2.1 通則（`hooks.py:fire`，146-174 行）

| 情況 | 結果 |
|---|---|
| exit 10 且該點 `block: true` | 攔：`blocked=True`，記下 hook 名與 stdout，**立刻回**（後面的 handler 不再跑）（`hooks.py:157-159`） |
| exit 10 但該點不能攔 | 當 0（`hooks.py:160` 只拒 0/10 以外）→ 再看 stdout |
| exit 0（或不能攔點的 10）＋stdout 空白 | 沒改（`_changes` 127-130：`not out.strip()` 回 `{}`） |
| exit 0 ＋ stdout 一個 JSON 物件，且該點有 `change` 鍵 | 只取白名單內的鍵；其他鍵**靜默忽略**（`hooks.py:138-142` 只迭代 `point["change"]`） |
| 該點 `change` 為空（after_queue、brain_failed、tool_added、on_clock） | stdout 完全不讀（`hooks.py:129`） |
| stdout 不是 JSON／不是物件／值型別不合 | `ValueError` → 算 hook 失敗 |
| 其他退出碼、逾時、起不來 | 算 hook 失敗 |
| 失敗 ＋ 該點能攔（before_queue、before_tool） | `HookFailed`：整格停、agent 退 1（`hooks.py:165-166`；`agent_hooks.py:76-77` 轉成 `fail("HookFailed")`） |
| 失敗 ＋ 不能攔的點 | 一行 warning「…; going on without it」，下一個 hook 照跑（`hooks.py:167-169`） |
| 多個 handler | 照名字排序**逐個跑**；**後者看到前者改後的 data**（`hooks.py:153` 傳 `result["data"]`；162-173 累積；docstring「each sees what the earlier ones changed」）。同鍵後者覆蓋前者；`changed` 列出被改的鍵 |
| `condition` 過濾 | `matches()` 用的是**原始 data**（`hooks.py:151`，傳 `data` 不是 `result["data"]`），before_tool／after_tool 比 `name`，brain_failed／tool_added 比 `name` |

細節注意：
- **改了 `name` 也沒用**：before_tool 的 `change` 只有 `arguments`（`hooks.py:48`），`name` 不在白名單，回 `{"name": "x"}` 會被靜默丟掉。所以不可能靠 hook 換成別的工具。
- **未知鍵靜默忽略，不報錯**（上面）。
- **before_tool 的 arguments 驗證只有「任何 JSON 值」**（`lambda v: True`，`hooks.py:48`）：型別、結構對不對工具不管，交給工具自己報錯。
- before_queue 的 content 必須非空字串（`hooks.py:45`）。after_tool 的 content 必須是字串（`hooks.py:49`）。

### 2.2 各點可改的鍵（`hooks.py:44-53` 與 `compact.py` 的 HOOK_POINTS）

| 點 | 能攔 | 可改鍵 | 備註 |
|---|---|---|---|
| before_queue | 是 | `content`（非空字串） | idle 發；agent-fsm 的 `/compact` 信不經過這裡；eca 的每封（含 slash）都經過 |
| after_queue | 否 | 無 | |
| before_tool | 是 | `arguments`（任何 JSON） | 輸入欄：`name, id, arguments`；condition 比 `name` |
| after_tool | 否 | `content`（字串） | 輸入欄：`name, id, arguments, content, code, timed_out`；攔下的工具不發 |
| brain_failed | 否 | 無 | |
| tool_added | 否 | 無 | |
| on_clock | 否 | 無 | |
| before_compact | 是 | `instructions`（字串）、`clear`（布林）、`summary`（非空字串）、`restore`（字串或 null） | 規矩在 `compact.py` 自己，不走 `hooks.fire` |
| after_compact | 否 | `summary`、`restore` | 同上 |

compact 兩點的鏈：同樣依名字排序、後者看到前者的改（`apps/agent_fsm/hooks.json` before_compact 描述；`compact.py:141-174`）；失敗**兩點都只警告**（連 before_compact 能攔也一樣，因為它的失敗規則跟 before_queue 不同，`compact.py:5-6,170-171`）；回傳 `setters` 記每個鍵最後是哪個 hook 設的（`compact.py:143,173`）；`summary` 會 `.strip()`（`compact.py:172`）。

### 2.3 before_tool 改 arguments 的完整路徑（agent-fsm）

`py/aos/apps/agent_fsm/act.py`（行號以 `sed` 讀到的位置為準）：
1. 工具名要在登記表內，否則 `ToolUnknown` 一則 tool 訊息、不發 hook。
2. `arguments` 要是字串且能 `json.loads`，否則 `ArgumentsBad` 訊息、不發 hook。→ **hook 看到的永遠是解析好的 JSON 值**。
3. `H.guard_tool(name, cid, parsed)` → `agent_hooks.py:115-120`：發 `before_tool` `{"name","id","arguments"}`；blocked → 回 `("blocked", 文字)`，文字 = hook stdout，空白就 `[aos] hook: tool NAME blocked by hook HOOK.`（`aos_flags.aos_note("hook", …)`）；否則回 `("run", 新 arguments 或原物件)`（`"arguments" in r["changed"]` 才用新的）。
4. 攔下：寫一則 `role: tool` 訊息（內容 = 上述文字）；**不跑工具、不記 observed、不發 after_tool**；不算錯誤（self_hook.md：「A blocked call is not marked as an error: the result looks like a normal answer」）。
5. 改過：`if given is not parsed: parsed = given; arguments = json.dumps(parsed, ensure_ascii=False)` ——**只把新參數餵給工具 stdin**。註解：「改過的只交給工具，history 裡的 tool_calls 不動」。
6. 工具跑完後 `after_tool` 的輸入 `arguments` 是**改後**的 `parsed`；`content` 可再被改，最後寫進 history。

**腦有沒有被告知參數被改？沒有。** 檢查 act.py 與 agent_hooks.py：沒有任何「[aos] arguments rewritten」之類的附註；history 裡 assistant 的 `tool_calls` 仍是腦原本送出的參數；tool 訊息只有工具輸出。`observed` 紀錄的 `in_bytes` 是**改後**長度（`len(arguments.encode())`），但沒有存原參數或「被改過」的標記。→ **改寫不留痕**：事後只能靠 hook 自己的 stdout／檔案留紀錄，history 看不出來。（我只在 agent-fsm 與 aos-mcp 兩處讀；其他點若要留痕得新做。）

### 2.4 before_queue 改 content

`idle.py`：`content = H.take_letter(box, sig, content)`；回 None = 被攔（記 `letters.json` dropped「blocked」、`aos-post done`、`mailbox_warning.txt` 寫 `letter SIG dropped by hook NAME`，`agent_hooks.py:93-113`）；否則用回的 content 組 `{"role":"user","content": content}` 寫進 history，信也依新內容算「已收」。history 只有**改後**的內容，原文不留（`letters_take` 只記 sig）。`after_queue` 收到的 `content` 也是改後。

### 2.5 其他家（eca / mcp / kernel）

- aos-mcp：`mcp/main.py:276` 同樣 `H.guard_tool(name, cid, args)`；攔下回 `isError: False` 的文字；改後的 args 直接給工具，並寫進它自己的 `record`（`"arguments": args`）。hook 失敗在 mcp 是「那一次呼叫回錯誤結果」不是停整個 agent（`self_hook.md` before_tool 說明；`main.py:268-269` 的 `HookStop`）。
- eca：`eca/hooks.json` 的 before_queue 有 `output` 且 `block: true`；before_tool／after_tool 只對經 aos-mcp 叫的 aos 工具。before_compact 來自 Claude Code 自己的 PreCompact，只能改 `instructions`、`restore`，不能寫 summary（`self_hook.md` before_compact 段）。
- kernel（`py/tools/aos/kernel/hooks.py:15-17`）：3 點全可攔：`before_verdict`（可改 `body`）、`after_verdict`（可改 `verdict, error, next`；condition 比 `verdict`）、`before_reply`（可改 `body`）；失敗 = 這輪停（`HookFailed`）。
- 外部程式用 `aos-hook fire`：改不改完全自己定；README 範例用 jq 取「最後一個 code==0 的 stdout 的 .file」（`py/aos/apps/hook/README.md` 範例）——**此時 handler 之間不串連**（每個 handler 拿同一份事件），與 agent 家的「串連」不同（`self_hook.md`：「on the four loop events and an eca's compact events each gets the same event」）。

---

## 三、出廠 handler 有沒有用「改欄位」

| handler | 事件 | 用到改欄位嗎 |
|---|---|---|
| `mail_notify`、`context_wrap`、`timer`（hook_noop） | on_clock | 否（on_clock 的 stdout 不讀；它們自己 `aos-post send` 寄信） |
| `brain_notify` | brain_failed | 否（stdout 不讀，寄 BLOCKED 信） |
| `screen_linger` | after_start／after_stop | 否 |
| `guard`（`py/tools/agent/guard/`） | before_tool | **只攔**（退 10＋`[aos] guard: blocked: …`），不改 |
| `user_zone_guard` | before_tool | **只攔**（退 10＋一句原因），不改 |
| `gdb_trigger`（aos-gdb 斷點 handler） | before_tool／before_queue | 暫停等人（`stdout=DEVNULL`），不改 |
| `compact_hook`（eca 範本） | before_compact | 給 `instructions`/`restore`（改欄位，但這是 compact 專用） |

**結論：我在 `py/tools/agent/*`、`templates/agents/*` 找過，沒有任何出廠 handler 靠 before_tool 改 `arguments`、也沒有 handler 靠 before_queue 改 `content`。** 改寫只在測試裡出現：`py/tests/test_agent_hooks.py:103`（`echo '{"arguments": {"path": "b"}}'` 掛 before_tool 驗證 `changed`）；`py/tests/test_hook_points_match.py` 比對宣告與程式規則是否一致。

為什麼加改寫：`knowledge/aos/me/self_hook.md`「Hook events」寫「Can change `arguments`, can block the call」，`cli/hook.md` 與 `thinking/2026-11/10/self-family/hook`（act.py 註解引的圖紙）是起源；11-21「簡化第四層」保留了「stdout 一個 JSON 物件改 content／arguments」（`hooks.py:5-7`：「Kept as before: exit 10 blocks before_queue / before_tool; a JSON object on stdout changes content / arguments」）。使用者當時選「都開」（compact 的「2.都開：adjust, add back, replace」，`compact.py:2-3`）。我沒找到專門檢討「改寫帶來問題」的文件。

---

## 四、hook 輸入共同欄位與登記方式

- 共同欄位：`event`、`hook`（handler 名）、`stack`（被勾的程式的 stack）。每個 handler 收到的是資料加這三鍵，存成 `STACK/hookeds/NAME/event.json` 從 stdin 給（`hook_run.py:12-14`；`py/aos/apps/hook/README.md` 規矩段）。
- handler 的 `AOS_STACK` = `STACK/hookeds/NAME/`（自己一個行程群組；`hook_run.py:12-15`）；stderr 原樣透出；`timeout_ms` 預設 60000，0=不限，到了整群 TERM、2 秒後 KILL。
- 登記：`interfaces.json` 最外層 `"hookeds"` 指向被勾清單；條目 `{"event","handler"(路徑或 $env 指示詞),"condition":[…],"every_ms"/"every_cycles","clock","config","timeout_ms"}`；定義夾一份、stack 副本同名覆蓋、`null` 關掉（`knowledge/aos/cli/hook.md` 第一段；1.7 摘要表）。`"hooks"` 鍵是宣告（只參考）。
- 缺 `hookeds` 鍵 → `HooksMissing`（`cli/hook.md`）。
- 增刪：`aos-agent hook add --event … [--condition …] [--timeout-ms] [--replace] [--path-json] [--every-*] [--config]`、`rm`、`reset`、`self_hook` 工具、直接改 `hookeds.json`。`--event` **不對照宣告檢查**（`cli/hook.md`「not checked against any declaration」）。
- handler 名 `NameBad`：空、有 `/`、`.` 開頭、`description`（`cli/hook.md`）。
- 每次 fire 都重讀清單（新加的下一個事件就算）（`agent_hooks.py` 檔頭）。
- 被拿掉的舊鍵：`intercept`、`async`、`on_error`（有也忽略，`hooks.py:7-9`）。
- hooks 沒有迴圈檢測：hook 寄信給自己會再觸發 queue hook（`self_hook.md`）。
- 舊 `kernel.json` 的 `hooks` 鍵被忽略並印一行 warning（`kernel/hooks.py` 的 `old_key`）。

---

## 五、「首次 vs 重起」的指示（agent 層）

| 概念 | proto8 現況 | 出處 |
|---|---|---|
| auto_restart | 由 aos-daemon/loop 重起，loop 是新行程，after_start 與 on_clock(first) 都會再發 | `cpp/aos-loop/docs/01-用法.md:84` |
| sleep／wake | sleep = loop 收工（after_stop 的 CAUSE=`sleep`，handler 看得到）；wake = 新起的 loop，after_start 照發。after_start 沒有「這是 wake」旗標 | `loop_hooks.json:16`；`self_hook.md` after_start 段（「also after a restart or a wake」） |
| after_stop 的原因 | `AOS_LOOP_CAUSE` 分 stop／sleep／remove／shutdown／stuck／signal／max／body_exit／error | `loop_hooks.json:16` |
| on_clock | `first: true` 表示「start、wake 或 restart 後的第一次」，不分三者 | `hooks.json` on_clock input；`self_hook.md` |
| 判斷是否全新 | 靠檔案：history.jsonl 是否非空、notified.json、`hook_tools_seen.json`（tool_added 第一次只記不觸發，`hooks.py:tools_added` 與 hooks.json 描述） | agent-fsm `hookeds.json` description；`hooks.py:177-203` |
| 被 daemon adopt | on_start 不再跑；因此 after_start 不能保證「每次 daemon 重起都發」 | `01-用法.md:84` |

→ hook 拿不到「這是第一次／重起／wake」的指示，要的人自己讀檔。若新的 `started` 要提供，需新增欄位或環境變數。

---

## 六、已記載的教訓與地雷

1. **after_start 失敗 = loop 起不來**（使用者 11-20「四個點都跟著停」、11-21「daemon 也停」；原本只 warning）。所以出廠 handler 要自己吞錯（screen_linger）。`knowledge/aos/me/self_hook.md` 也提醒「Let it exit 0」。
2. **after_start 沒有 `AOS_LOOP_*`**；那三個只在 on_stop 才設，外層帶來的也會被 `unsetenv`（`01-用法.md:30`）。
3. **handler 的 `AOS_STACK` 不是 agent 的 stack**；要用事件的 `stack`（screen_linger HELP、`guard.py:605` 註解「written by the hook runner, not by the agent's arguments」）。
4. **hook 是一個行程一次**：每發一次起一支 Python（沒人掛約 36 ms）；before_run 每圈一支，「to do something on a timer use on_clock」（`README.md「成本」`；`self_hook.md` before_run）。
5. **stdin 一定被讀到底**：從別的程式起 aos-hook 時要給 JSON 或 `/dev/null`，否則永遠等（`README.md` 規矩）。
6. **eca 的 before_tool 看不到 CLI 自己的 Bash／Write**，只看得到經 aos-mcp 的 aos 工具；要擋 CLI 自己的要用 CLI 自己的 PreToolUse hook（`knowledge/aos/troubleshooting.md:22`）。
7. **kernel.json 的 `hooks` 鍵被忽略**，要寫進 `hookeds` 指的檔（`troubleshooting.md:32`）。
8. **before_tool 攔下不算錯誤**：回給腦的是普通結果，所以 handler 要把「被攔」寫清楚（`self_hook.md`）。
9. **改寫的鏈**：agent 家的 data 串連，loop 家與 eca 的 compact 事件每個 handler 拿同一份（`self_hook.md` 最後一條）；`aos-hook fire` 的呼叫者自己決定。
10. **擋不擋、改不改的規矩只寫在程式裡**：宣告 `hooks.json` 只是參考，`test_hook_points_match.py` 比對兩者；若 proto9 新增鍵，程式與宣告要同步改。
11. **`--event` 不查宣告**：打錯事件名 `aos-hook fire` 回 `"hooks": []`、`aos-agent hook add` 也不報（`README.md` 範例 `before_sav` → 空；`cli/hook.md`）。
12. **compact 的失敗只警告**：連能攔的 before_compact 也是，因為失敗的 hook 不該卡住 /compact（`compact.py:5-6`）。

---

## 要注意（給新設計：`started` 事件與 `-r` 改參數旗標）

1. **`started` 取代 loop 的 after_start 時，語意要講死**：proto8 的 after_start = 「loop 行程新起」，含首次、auto_restart、wake，不含 daemon adopt。若 proto9 用「started」，要決定 adopt 後是否發、重起／wake 是否算新的 started，並建議在事件裡帶一個 `reason`/`restart`/`first` 之類欄位——proto8 沒有，handler 現在只能靠讀 history 判斷。
2. **失敗政策要先定**：proto8 after_start 失敗 = 整個 loop 起不來。若 `started` 改成通知性質，應明說「失敗只警告、不擋」；否則出廠 handler 要像 screen_linger 一樣自己吞錯。使用者 11-20／11-21 的決定是「停」，改了要明確推翻。
3. **after_start 沒有環境變數、事件只有 event/hook/stack**；`AOS_LOOP_*` 只在 on_stop。`started` 若要給更多資訊（呼叫者、為何起）得新增，並注意 handler 的 `AOS_STACK` 與事件的 `stack` 是兩回事。
4. **`-r` 旗標若是「這個 hook 的輸出可以改參數」**，proto8 的做法是「點本身是否可改」由發事件的程式決定，白名單固定（before_tool: `arguments`；before_queue: `content`；after_tool: `content`；compact 幾個鍵），**不是 hook 條目上的旗標**。proto9 把它挪到 hook 條目（`-r`）等於改成「每個 hook 自己宣告我要改」——要想清楚：沒掛 `-r` 的 hook 退 0＋JSON 該被忽略、還是當失敗？proto8 是「點允許就收」、「未知鍵靜默忽略」。
5. **串連行為**：proto8 agent 家 name 順序串連、後者見前者的改；loop 家與 aos-hook 外部呼叫不串連。`-r` 要不要串、順序是 name 字串排序（不是登記順序），要寫清楚。
6. **只能改 `arguments`，不能改工具 `name`**：proto8 靜默丟掉非白名單鍵；若新設計想允許改名要另外處理（condition 比的是原始 data 的 name，改完不會重新比對）。
7. **改寫不留痕、腦不知道**：proto8 history 的 `tool_calls` 保持原樣，tool 訊息只有工具輸出；`observed` 只記改後長度。若新設計想讓腦或審計看得到「參數被 hook X 改過」，要新增（前置註記、或 observed 加欄位）。這是明確的缺口。
8. **改寫後的值驗證很弱**：`arguments` 只檢查「是 JSON」；`content` 要非空字串。若 `-r` 改別的欄位，要各自定義檢查，並決定不合時是失敗（proto8：能攔的點 = 整格停；其他 = 警告繼續）。
9. **沒有出廠 handler 用到改寫**：proto8 的改寫功能其實只有測試在用，沒有實戰樣本；設計 `-r` 時沒有現成慣例可照搬，也沒有已知實際問題記錄可借鏡（我沒找到相關檢討文件）。
10. **改過的參數只給工具、在 mcp 路徑會寫進 record**：agent-fsm 與 aos-mcp 兩處行為略有不同（mcp 的 `record` 存改後 args），統一時注意。
11. **事件名不驗證**：新增 `started`、`-r` 時，`aos-agent hook add --event started` 不會因為拼錯而報錯；若要加驗證要另做（proto8 刻意不查宣告）。
12. **每次 fire 都重讀清單**、新加的 hook 下個事件就生效；started 若在 loop 起來那一刻發，剛 `add` 的 hook 要到下次起才輪到（proto8 loop 事件由 aos-hook 每次重讀，不是常駐，所以沒有這個問題，但要驗）。
