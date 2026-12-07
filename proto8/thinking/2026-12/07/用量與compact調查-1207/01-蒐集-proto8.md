# 用量與 compact：proto8 舊作蒐集（12-07）

範圍：proto8 怎麼知道 agent 用了多少 token、怎麼把過長的對話壓縮。只蒐集，不下結論（結論在最後一節，是建議）。
路徑都相對 `proto8/`；「py/」指 `proto8/py/`。

## 1. context_wrap：用量過門檻就自動收尾、再 compact

- 它是一支 on_clock 的 hook handler 工具：`py/tools/agent/context_wrap/_entry`（檔頭 1-16 行寫規格）。不是內建機制，是掛在 agent 上的 hook。
- 做什麼：每隔一段時間（出廠 5000 ms，見 `knowledge/aos/me/compact.md` 的 rules 段）讀 agent 現在的 context 用了幾成；到門檻就寄信給自己的 queue。
- 設定鍵（`_entry` HELP，約 18-40 行）：
  - `percent`：1～100，預設 35（`DEFAULT_PERCENT = 35`）。
  - `wrap`：布林。true（舊預設）＝先寄一封「整理收尾」信，等它答完且 queue 空了，再單獨寄一封只有 `/compact` 的信；false＝到門檻直接寄 `/compact`，不等 queue 空。
  - `window`：正整數，選填，覆蓋 context 視窗大小。
- 新 agent-fsm 的出廠值：`on_clock every 5000 ms，config {"percent":35,"wrap":false}`（`knowledge/aos/me/compact.md` rules 段）。理由：摘要本身就是交接，不必另外一輪收尾。
- 狀態機（`_entry` 檔頭 12-16 行，記在 hook 自己小格的 `state.json`）：idle → wrapping → compacting → compacted。壓完還高於門檻就留在 compacted，不重複寄；要讀到「別的一輪」且低於門檻才回 idle 再武裝。
- 讀不到用量＝什麼都不做、不報錯。
- 幾個限制（compact.md）：長時間的工具只在這一步結束後才檢查；單一個超大的工具輸出，這個 hook 救不了。
- `context_wrap --reading <stack> [--window N]` 只印讀數或讀不到的原因，不寫狀態。
- 使用者原話（`_entry` 檔頭 3-5 行，11-15）：「最好弄個hook，當context到達一定程度的時候跟agent說整理收尾，然後跑compact。」裁定「我們做通用的aos判斷，eca的話可以在這個基礎上接上claude hook」、「門檻用35%」、「不要耦合太深」。
- 測試：`py/tests/test_context_wrap.py`（讀數、各身的讀法、`test_round` 整輪、`test_no_wrap_sends_only_compact_with_busy_queue`、`test_invalid_wrap_and_window`）；`py/tests/apps/eca/test_compact_wrap.py`（`test_over_the_limit_wraps_then_compacts_once`、`test_still_over_after_compact_does_not_repeat`、`test_compact_waits_for_an_empty_queue`、`test_no_reading_does_nothing`、`test_limit_comes_from_the_hook_config`）。

### 1.1 用量讀數（context_use）：從哪讀 token

檔案 `py/aos/agentlib/context_use.py`，檔頭 1-33 行是規格。`read(stack, window=None)` 回 `{used, window, percent, turn, source}` 或 None。`PROVIDERS` 照順序試，第一個非 None 算數：

1. 通用檔 `<stack>/context_usage.json`：任何腦自己每輪寫 `{used, window, turn}`。
2. claude 身：`<stack>/claude/live.jsonl` 的 stream-json；取最後一個主對話 assistant 事件的 `message.usage`，`input_tokens + cache_read_input_tokens + cache_creation_input_tokens` 當「那一刻的 context 大小」（和 statusline 同算法）；視窗取 result 事件的 `modelUsage.<model>.contextWindow`。遇到 `compact_boundary` 就丟掉它前面的數字。
2a. claude 的 transcript（畫面開著時只有這份）：視窗沒寫在 transcript 裡，要靠 hook 的 `config.window` 或舊 result 記的值。找得到 transcript 就以它為準，讀不到也不退回 live（免得壓完又讀到壓之前的數字而重複觸發）。
2b. pi 身：`<stack>/pi/live.jsonl` 的 `message_end` usage；視窗只能靠 `config.window`。
3. fsm 腦（agent-fsm）：`observed.jsonl` 最後 256 KiB 裡最後一則有 usage 的 think；視窗取 `window` 參數，或 kernel 公開的 `endpoints.json`（`think/brain_wait.json` 指到）。算法：`usage.prompt_tokens`／視窗；沒有 prompt_tokens 就用 input＋cache_read＋cache_creation；不算 completion tokens；compact 那一列不算讀數。
- codex 身沒有讀法，回 None。
- 重點：用量一律是「供應商回應裡報的 usage」，proto8 沒有自己估 token（沒有 tokenizer、沒有字數估算）。
- `explain(stack)` 回一行英文說讀數或讀不到的原因。

## 2. /compact 與自動 compact（agent-fsm 身）

主檔 `py/aos/apps/agent_fsm/compact.py`（470 行）；呼叫點 `idle.py`（idle 時）、`brain.py` 139-170（一輪做到一半時）、`wait.py`（摘要回來時 fold）；規則說明 `knowledge/aos/me/compact.md`。

### 2.1 觸發

- 手動：一封內容以 `/compact` 開頭的信（後面可帶空白＋額外指令，`is_compact`）。送進自己的 `<stack>/queue`，人或 hook 都能送；不走 before_queue／after_queue。
- 自動：就是上面的 context_wrap hook 寄 `/compact`。agent-fsm 本身沒有內建門檻，只認信。
- 不是看 token 或則數觸發，但有「夠不夠摺」的檢查：可摺訊息少於 `MIN_ROWS = 4` 就不壓（`compact.py` 約 27 行、`foldable`）。不算在內：必須保留的訊息、先前「compact not needed」的回答（所以連送兩次 /compact 不會自己填滿門檻）。
- 時機：idle 時直接處理；一輪做到一半時，必須等所有工具結果都回來（`turn_open`）才能插入（`brain.py` 139-140）。已在要摘要期間（phase asked）idle 不收新信。`/compact` 自成一批（單獨處理）。

### 2.2 誰寫摘要、什麼 prompt

- 就是 agent 自己的腦（同一個 model／endpoint），不另挑便宜模型。做法：往 history 末尾加一則 user 要求 `[aos] compact: ...`（`ASK`，`compact.py` 約 20-28 行），這一輪不給工具（brain.py 的 `compacting`），腦的純文字回答就是摘要。
- 要求內容：寫出繼續做需要的一切——誰要什麼（信名與回信處）、已做、做到一半與下一步、未解決、重要檔案路徑、必須續守的規則與決定、todo 與 goal；do_task 的起點標記會被折掉屬正常。
- 有額外指令就附在後面（`Extra instructions from the sender`）。
- 摘要有效性：空字串或帶 tool_calls＝不能用，走失敗路徑（2.6）。

### 2.3 留什麼、換成什麼

- 要求前先「清舊工具輸出」（`clear_old_tools`＋`py/aos/agentlib/tool_clear.py`）：role=tool 的 content 換成一行佔位 `[aos] tool output cleared (N chars from TOOL); the original is in history_removed.jsonl`。不清：最後 3 則工具輸出、最後一組工具呼叫的結果、短於 300 字的、已是佔位的；工具呼叫的 arguments 不動。目的是讓摘要請求本身變小。
- 摘要完成後（`fold`）history 變成：
  1. 一則 user `[aos] summary: lines 1-K, N messages. <摘要> (Compacted by aos at ...; originals in .../history_removed.jsonl; copy in .../handoff.md ...)`
  2. 可選：`[aos] restored after compact: ...`（hook 給的 restore）
  3. 一則 assistant `compact done: N messages replaced ...`（`aos.compact=true`，只回答 /compact 那幾封信）
  4. 保留的 user 訊息：還沒答的信原樣保留（`keep_indices`）、尾端連續的 user 訊息（不含舊的 summary）
  5. 要求之後新出現的訊息（tail）
  6. 若是做到一半被打斷：再加 `[aos] compact: done. Go on with the work in progress...`（`CONTINUE`）
- 沒有「保留最近 N 輪」這種設計：保留的是「未答的信」，其他全換成摘要。
- 原始訊息搬到 `<stack>/history_removed.jsonl`（每列 `{removed_at, op: compact|clear_tools|clear|compact_failed, line, message}`）；摘要另 append 到 `<stack>/handoff.md`（每次一節）。
- 寫入方式：讀、寫暫存檔、比對檔案指紋（size＋mtime）沒變才 `os.replace`；變了重試 3 次，仍變就失敗。
- `compact.json` 記 phase（asked／done／failed／blocked）、letters、replaced、kept、summary_chars、cleared、cleared_chars、`by`（brain 或給摘要的 hook 名）、restored_chars。
- `--history task` 模式（brain.py 51-58）：摘要請求仍看完整 history；摺完後，只要中間的 assistant 列都是 compact done，就把摘要也帶進 task 視圖。

### 2.4 hook：before_compact／after_compact

規矩寫在 `compact.py` 檔頭 2-9 行與 `HOOK_POINTS`；宣告在 `py/aos/apps/agent_fsm/hooks.json` 299-457。

- `before_compact`：夠摺時、清工具輸出與加要求之前發。輸入 `{letters, asked, instructions, mid_turn, foldable, clear, summary, restore}`。可以：退 10＝攔下；stdout JSON 改 `instructions`（額外指令）、`clear`（是否清舊工具輸出）、`summary`（自己給摘要，腦就不被問）、`restore`（摺完加回的文字）。
- `after_compact`：摘要備妥、改寫 history 之前發。輸入 `{letters, summary, by, mid_turn, cleared, restore}`。可改 `summary`、`restore`；不能攔。
- 多個 hook 依名字排序，後面的看得到前面改的結果；壞 hook（異常碼、逾時、起不來、stdout 不是 JSON 物件、鍵值型別錯）＝一行 warning、跳過它、繼續。
- 被攔：idle 時回一則 `compact blocked by hook H: ...; nothing was folded`（帶 `aos.blocked`）；做到一半時信留在 `cur/`、這輪做完 idle 再發一次 before_compact。
- 太短（<4 則）時兩個點都不發。
- 範例 handler（`templates/docs/compact-examples/`，沒有任何範本預設掛）：`restore_todo`、`restore_goal`、`handoff_summary`（用 handoff.md 最後一節當摘要，腦不被問）。
- eca-claude 身另有一版：Claude Code 自己的 PreCompact／PostCompact hook 經 `compact_hook` 轉成這兩個點（`py/aos/apps/eca/hooks.json` 207-270）；那邊 after_compact 只能通知，要加文字得用 before_compact 的 restore。

### 2.5 /clear（同檔）

內容剛好是 `/clear` 才算；整份 history 搬進 history_removed.jsonl（op clear），history 只剩該信與一則 `[aos] slash: /clear: N messages moved ...`；不叫腦、不跑 hook；goal／todo／handoff.md／compact.json 不動。

### 2.6 失敗處理與暫停

- `give_up`（`compact.py`）：摘要不可用、history 找不到要求列、要求後面緊接工具結果、history 含壞訊息、重試 3 次仍被改動——都把加進去的要求列移除（op compact_failed）、/compact 信丟成 failed（ask／listen 看到 LetterDropped）、記 `phase: failed`、一行 warning；原對話保留。
- 腦失敗照一般冷卻／停止規則；不要宣稱 compact 成功，除非看到 summary 與 compact done 兩列。
- 暫停：摘要要求期間 idle 不收新信（`asking`），/clear 也要等它做完；壓的當下沒有額外的「暫停」機制，靠 history 指紋比對防並發寫。

### 2.7 eca-claude 身的 /compact

claude 的 `/compact` 交給 claude 自己壓（`aos-agent say` 的 slash，`py/aos/apps/eca/README.md` 10 行）；畫面開著時打進 tmux，等畫面 hook 換掉 history（上限 120 秒）；畫面忙或輸入框有字就不打、信留著下一輪再試（`context_use.py` 2a 段）。history 換成 claude 壓縮後留下的對話，原文搬 history_removed.jsonl。

## 3. observed.jsonl：記帳本

- 位置：`<stack>/observed.jsonl`；`interfaces.json` 宣告 `{"aos-observed": {"file": "observed.jsonl"}}`（`py/aos/observed.py` 的 `prepare_strict`）。
- 第一列固定 `{"kind":"self","def":AOS_CD,"ws":AOS_WS,"started_at":...}`，有 `AOS_LLM_KERNEL` 再加 `llm_kernel`。
- 何時寫：
  - 每次問腦：`wait.py` 約 540-550 的 `observe(reply, kind)`，kind 為 `think`（一般）或 `compact`（摘要回覆）；欄位 `letter`、`endpoint`、`model`、`reasoning_effort`（實際送出的，沒設＝null；11-24 narr-amber 回報③）、`usage`（原樣取 kernel 回信的 usage，各家鍵名不同）、`elapsed_ms`。
  - 失敗（BrainFailed 暫時錯）也記一列；BudgetMissing 與冷卻重寄不記。
  - 每次工具呼叫：`observed.call(name, target, stdin)`（`observed.py`）經 aos-exec 跑工具格，記 `{kind:"tool", name, def, stack:"tools/<name>", code, elapsed_ms, in_bytes, out_bytes, child}`。
- 寫法：`append`（盡力，失敗只 warning）與 `append_strict`（失敗往上拋）。
- 子帳（`py/aos/observed_children.py`）：工具格（子 stack）自己也有 observed.jsonl 時，`copy_child` 只複製「`interfaces.json` 有宣告 aos-observed」的帳到 `<stack>/observed/<name>/`（保留相對路徑、只留 aos-observed 宣告、不洩漏子 stack 其他檔）；用 `.observed_child.json` 標記把位置交給呼叫方，`take_child` 取一次就清。呼叫方在 tool 列的 `child` 欄記該相對路徑。可多層巢狀（孫帳）。壞宣告或指到子 stack 外面＝一行 warning、跳過、不猜。
- 測試：`py/tests/test_observed.py`（self 只寫一次、宣告合併、兩層帳與原始位元組、相對 stack 轉絕對、strict／盡力的差別）；`py/tests/test_observed_children.py`（宣告的樹在來源刪除後仍在、壞宣告不猜）。
- 誰讀：`slash.py` 的 `/usage`、`context_use` 的 fsm 讀法（找最後一則 think 的 usage）、gdb 的 look／watcher 也讀（`py/aos/gdb/look.py`）。
- 與用量總計的關係：沒有另存「總計」檔；總計＝每次要用時把 observed.jsonl 裡 think＋compact 列的 usage 頂層整數欄加起來（現算）。子帳（工具裡的 sub-agent）proto8 沒有自動併進父的總計，只是留著讓人追。

## 4. 用量（/usage、eca peek usage）

### 4.1 agent-fsm 身的 /usage（`py/aos/apps/agent_fsm/slash.py` 104-135）

- 內容的字面格式：`/usage: N brain calls with usage in observed.jsonl: total <k v, ...>; last call (endpoint): <...>; context X% full (used of window tokens); no quota or rate limit to report: the llm kernel gives none (a pack's budget ... shows only as BudgetMissing when it is used up)`。
- 加總方式：observed.jsonl 裡 kind 為 think／compact 的列，`usage` 最上層的整數欄原樣相加、欄名不換算（`_numbers`）。
- 沒有額度／rate limit 資料（llm kernel 不給），只在額度用完時以 BudgetMissing 錯誤出現。
- 它是「slash 信」：idle 時自成一批，不叫腦、不跑 queue hook，history 接一問一答（`aos.slash`）。同批還有 `/status`（身體、model、reasoning_effort、history 則數、goal、compact phase、冷卻、等待信數）、`/exit`。設計紀錄 `thinking/2026-11/25/api-agent-slash-1125.md` 第 3、4 題：「只報手上有的，不發明介面」。

### 4.2 eca 與 peek usage

- eca＝proto8 的 external-claude-agent 身：`py/aos/apps/eca/`，用外部 CLI（claude／codex／pi）當 agent 的腦，aos 只包一層（queue、history、畫面 tmux、slash）。
- `aos-eca-screen peek /status|/usage`（`py/aos/apps/eca/main_screen.py` 檔頭 7-10、104-118；slash 實作在 `py/aos/apps/eca/slash.py` 的 `slash_usage`／`slash_status`）：當場回、不排隊、不進 history、不拿格的 lock、不碰畫面；agent 正在答也能回。
- `/status` 讀 aos 自己的狀態；`/usage` 另起一次 `claude -p --no-session-persistence`（不 `--resume`），把 Claude Code 自己的 `/usage` 輸出原樣印出。所以 eca 的 `/usage` 是 Claude Code 的方案／額度用量（plan usage limits），不是 aos 數的 token；codex 沒有，回「codex has no usage report」。測試 `py/tests/apps/eca/test_peek.py`（`test_status_and_usage_touch_nothing`、`test_answers_while_the_cell_is_locked_and_busy`、`test_usage_failure_is_reported`、`test_codex_usage_says_why`）。
- 使用者 11-16：「全景頁的 /usage、/status 在 agent 忙的時候也直接回，不用排隊」。
- 結果：同名 `/usage` 在 proto8 有兩個意思——agent-fsm 的是「這隻 agent 的 token 加總＋context 百分比，沒額度」，eca 的是「Claude Code 的額度」。proto9 調查已記為 I7（`proto8/thinking/2026-12/07/proto8搬proto9調查-1207/04-細化.md` 78 行：同名不同義，建議改名如 `X agent tokens`）。
- proto9 已定的相關條文（`thinking/2026-12/07/agent介面-1207.md` 187-194）：eca 規範 v0.1.0 的 `peek <指令>` 只有 status、usage 可 peek；context 要問活著的畫面、compact／clear 會改對話，都不能 peek（返回碼非 0，說請改用 `X agent say /xxx`），peek context 留給以後。

## 5. 歷史、教訓、使用者原話

- 最早的土法 compact（`thinking/2026-10/24/compact/`）：agent-hal 範本，三步（便宜模型為每個工具呼叫寫一句 → 每 8KB 分段摘要並挑行留下並標 user_words／decision／number／open → 強模型最終整理）。觸發看 history 檔大小（32KB），不數 token。使用者原話（10-24）：「做一套土法compact吧。先把工具呼叫的東西讓便移AI總結出一句話他在幹嘛，結果簡單來說如何。然後是讓AI逐段，可能每幾kb讓AI產總結…」、「我現在沒空管這些小事，都按建議做」。
  - 該文件自列的已知限制（`02-結論.md`）：摘要失真（數字抄錯、否定句縮掉、「先不要修」講成「已修」）、失真隨壓縮再壓縮累積；一題就超門檻時沒東西可壓；壓完前綴整個換掉，供應商 prompt cache 從頭來；壓的期間有人寫 history 有極小的競態窗；與 P-41「history 只附加」、P-14「不為清理加機制」衝突（當時用輪替化解）；清單裡的選項「按 token 而不是 KB 觸發，用 usage.prompt_tokens」後來在 context_use 實作。
  - 後來這套被 11 月的「腦自己寫摘要」取代：單次摺、原文放 history_removed.jsonl、摘要放 handoff.md，不再用便宜模型分段。
- 11-15 使用者：「compact，我現在都在用aos-view這東西來管理了，啊我沒辦法compact，這太蠢了，而且我覺得最好弄個hook…」（context_wrap 的起因）。
- 11-20：太短的 /compact 要「當成正常做完」（所以有 compact not needed 的回答、不寫 mailbox_warning）。11-21：hook 點的做法回報「2.都開」（before／after_compact 的設計）。11-21 另有 compact 第 1 刀（先清工具輸出）的規劃與實測：`thinking/2026-11/21/compact-改進規劃-1121/02-先清工具輸出.md`、`compact-第1刀-1121.md`。
- 事件／bug：在 proto8 ops 與 knowledge 沒有找到專門的「compact 迴圈」或「token 估錯」事故紀錄（我沒有逐份翻 ops）。留下的是設計層的防護，可視為前人踩過或預想的洞：
  - 重複觸發防護：context_wrap 壓完要讀到「別的一輪」且低於門檻才再武裝；claude 用 transcript 時讀不到也不退回舊 live（`context_use.py` 2a 段）。
  - 自己填滿門檻防護：too-short 的回答不計入 foldable。
  - 壓縮完 do_task 起點標記不見，後來的 end 回 MarkerMissing，屬預期。
  - 單一超大工具輸出，context_wrap 救不了（要靠工具自己限制輸出）。
  - 摘要品質看模型；補救是原文保留（history_removed.jsonl、handoff.md）。
- 12-07 proto9 這邊：agent介面-1207.md 多處「我要compact」是使用者自己壓 Claude Code 對話，不是 aos 的 compact；與本題相關的條目只有上面 peek 兩行與 `proto8搬proto9調查-1207/02-匯總.md` 55、63-64、115 行（歸為 I7：agent 需要 llm 回 usage、用量指令另取名、事件 `llm`；compact 用 hook 拼，優先度 P1）。

## 6. 可以帶走的／不必帶走的

### 可以帶走（值得留的想法）

1. 用量只信供應商回應裡的 usage，不自己估 token；讀不到就當「不知道」、不觸發、不報錯。
2. context 大小的算法：這一輪最後一次呼叫的 `prompt_tokens`（或 input＋cache_read＋cache_creation），不含 completion；除以視窗。視窗來源可被覆蓋（`window`）。
3. 記帳只 append：每次 llm 呼叫一列（letter、endpoint、model、reasoning_effort 實際送出的、usage 原樣、elapsed_ms），總計現算。欄名照端點原樣，不換算。
4. 自動 compact 做成 hook（on_clock）而不是內建；門檻 `percent`、`window` 放 hook 的 config；壓完要「讀到別一輪且低於門檻」才再武裝，防迴圈。
5. compact 本身只是一串 history 操作：加要求列、拿腦的回答當摘要、把舊的搬到 history_removed、摘要另存 handoff.md、不丟原文。`before_compact`／`after_compact` 兩個 hook 點（可攔、可給摘要、可加回 restore）是 proto8 唯一真有用的「政策出口」。
6. 先清舊工具輸出（佔位一行）再叫腦摘要，讓摘要請求本身變小；原文入 history_removed。
7. 保留「還沒答的信」原樣，其他換成摘要；摺到一半被打斷要加一則「繼續」。
8. 太短不壓（至少 4 則）、不計入自己的「不需要」回答。
9. 失敗不破壞：移除要求列、對話原樣、信丟成 failed；改檔前比對檔案指紋、3 次重試。
10. 子帳只取「宣告公開」的部分（interfaces.json 的 aos-observed），不洩漏子 stack 的其他檔——若 proto9 要做 sub-agent 用量彙總，這是現成的規則。
11. `/usage` 只報手上有的、明說沒有額度介面（不發明）。

### 不必帶走（proto9 小規範不需要）

1. 內建的 slash 信機制（/compact、/clear、/status、/usage、/exit 當成特殊信）：proto9 用指令（X agent ...）與 hook，不必在信裡認特殊字串。
2. 狀態機形式的 context_wrap 三階段 wrapping／compacting／compacted 與先寄收尾信再 /compact 的 `wrap=true` 路徑（連出廠都改成 `wrap:false`）。
3. 五種身（claude live／claude transcript／pi／codex／fsm／通用檔）的用量讀法與視窗猜法：這些是為了外包 CLI 才有的；proto9 的 llm 回應若直接帶 usage 就只剩一條路。
4. eca 上 Claude Code 額度的 `peek usage`（另起 `claude -p`）：那是 Claude Code 的額度，和 aos 的 token 用量不同義；改名或放 eca 專屬領域，別佔 `usage` 這個通用名（I7）。
5. history 要不要「改寫」這件事的取捨（與 P-41／P-14 的衝突）：proto8 最後選了「改寫＋原文搬走」；proto9 若 history 本來就是可 summarize 的（v0.1.2 的 history summarize），就不用再造 fold 機制，只要提供「用某段摘要換掉某範圍」這一個原語。
6. 最早土法三步（工具呼叫逐個摘要、分段、保留行標記）：已被取代，失真風險大、成本高。
7. `--history task` 與摘要的交互、`mid_turn` 插入摘要的細節：隨 proto8 的 fsm 身而生；proto9 若 agent 是常駐 proc 自己管對話，需要時再說。
8. 工具子帳的 `.observed_child.json` 標記傳遞：實作細節；proto9 的 log 規範（另案）可能已涵蓋。

### 給 proto9 的粗略對應（建議，不是決定）

- usage：llm 回應原樣帶 usage → 每次呼叫一列記入 log／事件；用量指令另取名（暫稱 tokens）。
- compact：不要內建；提供「summarize 範圍」的 history 操作＋ before_compact／after_compact（或 before_llm 類）hook；自動觸發由 on_clock／事件 hook 讀用量決定，門檻放 hook config。
