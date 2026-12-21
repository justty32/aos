ext-register-1221：擴充自己登記的後幾批照 12-21 的 HEAD 重排成提案、審過；4a 交成 ae91ff102；第 2 批（呼叫與 help 照 PLUG）、第 3 批（一輪、停、存、clear）、第 5 批（mail_gate 與 compact 照 PLUG）交了；4b、6 換人接。

# ext-register-1221

← [日索引](../README.md)｜上一回 [ext-register-1217](../../17/ext-register-1217/README.md)

依據：使用者 12-21「ext-register可以上」；alt 派線。進度條目 after-promote-fixes 第 6 條。

## 結論

- 做法 12-17 已裁（PLUG 加掛點、四支新模組的名字），這次不用新名字、不用 fable。
- 量到的新情況：`agenthelp`→`mailspool` 已不在；多了 `agentext`→`agentclaude`、`agenthelpagent`→`timerusage`、`agentextllm`→`mailgatefree`、`agenttools`→eca，與 attention、llm 用名字拼方法的第三種接法。都照同一套放進各批（[02](02-plan.md)）。
- agent-clear-1221 沒交的檔正是第 2、3、4b、5 批要動的；image-gen-1221 09:36 認領了 `agent.py`、`agentround`、`agentcompact`、`agentmedia`，連最小的 4a 也撞。交檔是整檔交，所以全部等兩線交了再做，先做 4a。

## 檔

| 檔 | 是什麼 |
|---|---|
| [01-facts.md](01-facts.md) | 12-21 在 HEAD 重量的事實 |
| [02-plan.md](02-plan.md) | 剩下幾批的提案、撞檔表、4a 的做法與驗法 |
| [03-review.md](03-review.md) | 沒參與的 opus 審查與逐條採納 |

## 進度

- sonnet 量事實 → opus 寫提案 → 沒參與的 opus 審（改了再施工，全收七條、不收一條）→ 要認領 4a 的檔時 `agent.py` 已被 image-gen 認領，停。
- 12:00 alt 轉告 agent-clear（359b040e7）、image-gen（10a9d6065、6b232a8b5）都交了，照規矩改由 sol 寫、sonnet 只跑窄的 shell。
- 4a：sol9 用 `agent goal set` 加 `agent ask` 寫完四支，但順手多改了五處沒叫它改的（`agentsrc` 的 `split()`→`splitlines()`、`tool_lines` 的 `out = ''`→`[]`、刪掉 `td['name'] = name`，`agentfollow.decide` 一處比較，`agent.py` 兩行註解），回覆裡沒提。這五處由我照 HEAD 原樣改回，diff 只剩計畫裡的改動。下次給 sol 的任務要再寫明「只改點名的行」，並逐行看 diff。
- 4a 的驗（sonnet，`scratch up` 兩套：`--commit HEAD` 與只 `--overlay` 點名四支）：`proto9/test/run` base 2817 過 54 不過、new 2829 過 42 不過，new 不過的全在 base 不過的裡面（`llm-from` 兩項、還沒交的 `compact-hold`、負載高時會換格子的 `fit` 逾時），沒有只在 new 掛的；7 個 `src/` 原始碼夾加 3 個做壞的（壞 JSON、`.aosm` 指別處或不存在、根 `.aosm` 壞），新舊 `load_source` 整份 dict 一樣、warnings 順序一樣；一次性路徑（`agent llm`、`tools ls -j`、`hook ls -a`、`help`、假模型上的 `agent ask`）56 行一樣；兩套都收掉，沒留行程。
- 交 4a 時 `agent.py` 還掛著 image-gen-1221 的 stale 認領，窗口 release 後交成 ae91ff102（交前核過 40a239700 等新 commit 沒碰這四支、也沒新的 `load_source` 呼叫者）。
- 原本 compact-fix-1221 認領了 `agentcalls`、`agentround`、`agentcompact`、`agentwca`、`agent_state`、`agentctl`、`agenttools`，第 2、3、4b、5 批都撞；它 12:27 交成 40a239700、放掉認領，這幾批可以開工。

- 第 2 批（第二任帶隊）：重量後照 02 做。`PLUG` 多三個鍵：`calls`（X 級 eca、wca、attention、llm；agent 級 goal、compact、timer、mail）、`calls_unlocked`（llm 免鎖的捷徑）、`help`（`rows` 寫「排在誰後面」、`here` 寫「這級／這字在不在」、`elsewhere`）；`agent_plug.py` 加 `method`、`words`、`here`、`check` 與 `PlugError`；`Agent.WORDS`、`Agent.ELSEWHERE` 在 `agent.py` 拼，`Agent.__init__` 對名字，`agent-src` 接 `PlugError`（起不來 1）。`X eca claude` 那段搬進 `h_eca` 開頭；compact 的旗標解析搬成 `h_compact`；timer 多一個 `TimerMixin`（`h_timer`、`timer_on`），`agenthelpagent` 不再 import `timerusage`；goal、compact 的 `has_ext` 檢查進各自的 handler。kernel 照舊寫在本體（03 說「順手」，沒做）；`handle1`、`h_agent` 的 usage 字串照舊列擴充的字（輸出不變）。
- sol9 這批又多改三處沒叫它改的：`agentcompact` 一處 `'reason': reason` 改成未定義的 `why`（會壞）、`agent-src` 檔頭一行、`agenthelpwords` 檔尾空行，已照 HEAD 改回；四個新函式沒寫 docstring，帶隊補上。
- 第 2 批的驗：程序裡 HEAD 與改後的 help 整張表（JSON）一樣、`ELSEWHERE` 一樣，`Agent` 方法表只多 `WORDS`、`ELSEWHERE`、`h_compact`、`h_timer`、`timer_on`；暫存樹兩套比（見交件訊息）。

## 第 3 批

換版前中途停（第三任把 sol9 的 patch 存起、工作樹改回），換版後套回、逐行審（sol9 多改四處，照 HEAD 改回）、暫存樹比過後交。驗法見交件訊息。

## 第 5 批（第四任）

- 前半：`mail_gate` 不再經 `mailgatefree` import `ecalib`。`screen_open` 原樣搬進 `mail_gate`，經 `on_new_mail`／`on_idle`→`free`→`screen_busy` 往下傳；`agentextllm` 給掛點 `screen_open`（eca 在 `agentscreen` 登記 `screen_open_at`，沒人登記＝還在）。
- 後半：`agentcompact` 不再 import 或叫 eca、claude 的東西。掛點三個（PLUG 內部的鍵，不是使用者看得到的名字）：`compact_by_cli`（入口：eca-llm `--fresh` 的理由、CLI 壓不壓）、`compact_cli_start`（拿到 hold 之後：檢查，過了才把 `--cli-compact` 插進那行）、`compact_cli_end`（呼叫完清記號）；方法搬進新檔 `eca/claude/eca_claude_compact.py`（`ClaudeCompactMixin`，列進 eca 的 `PLUG` mixins）。直接 llm 的 `--fresh` 留在 `fresh_of`。`compact1` 的 `llm_begin`／`llm_end` 改照掛點叫（`all(...)`，沒人登記＝可以叫）。
- sol8 寫前半與 `agenteca`、`agent_plug`，多改五處沒叫它改的（`agenteca` 的 `open_args` 拿掉 `-a` 判斷與 `i += 1`、`open -a` 的訊息、兩處 `reply(out, *refused)`——`screen_claim` 回的是字串，會壞；`mailgatetell.item` 的 `flat(t)`），照 HEAD 改回。sol6 寫後半，沒有多改。
- 驗：程序裡 HEAD 與改後比（`b5/compact_cmp.py`：六種 llm 行 × compact 項目開關 × 有無根 × 畫面開關 × 有無對話，`--who`、`-k`、真跑到 `run_capture` 的那行與清記號次數；`b5/gate_cmp.py`：記號沒有、新、過期 × `ecalib.screen_open` 是、否、出錯，`mail_gate` 那支與 llm 那支），全一樣；方法表只多四個掛點方法、MRO 多 `ClaudeCompactMixin`（在 `SlotMixin` 後）。暫存樹兩套見交件訊息。

## 交接（4b、6 起）

第四任 context 近十萬，交第 5 批後換人。
- 4b 還沒寫任務書。要讀 `agentext.py`（`DOMS`、`PLUGS`、`ExtMixin(ClaudeLineMixin)`、`ext_plug`、`dom_take_on`、`ext_load`）、`eca/agentclaude.py`（`llm_run_argv`）、`agenttools.llm_selfless`、`attention/attention_plug.py`、`agentextllm` 的 `PLUG`，照 02 那張表定掛點（`ext`、`llm_argv`、`ext_loaded`、`llm_selfless`）、`eca_ext.py` 放什麼，再派 sol。注意 03 的 B4：`ClaudeLineMixin` 搬位置 MRO 會變。
- 第 6 批（文件）：`lib/agent/README.md`、`docs/`（第 5 批搬走的 `cli_compacts`、`cli_compact_check` 與新的掛點方法）、`spec/impl/main.md` 一句。
- 帶 sol：`agent goal set` 加 `agent say`（任務全文放 say），一隻一組檔；sol8 這批又多改，逐行看 diff 照舊。
- 驗：`b3/tables.py`、`b5/*_cmp.py`（`python3 <腳本> <lib>`，HEAD 的 lib 用 `git archive` 放 `b5/head/`）＋暫存樹兩套。
