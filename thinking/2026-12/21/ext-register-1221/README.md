ext-register-1221：擴充自己登記的後幾批照 12-21 的 HEAD 重排成提案、審過；4a 交成 ae91ff102；第 2 批（呼叫與 help 照 PLUG）、第 3 批（一輪、停、存、clear 照 PLUG）交了；第 5 批起換人接。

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

## 第 3 批（換版前中途停，換版後交）

換版後套回 patch、逐行審（sol9 又多改四處：`agentsave` 兩處含會壞的 `gd`→`g`、`agentgoal` 事件鍵 `goal`→`text`、`maildoor` 的 `now`→`0`，照 HEAD 改回），暫存樹比過後交。驗法見交件訊息。下面是換版前寫的：

### 換版前的交接

13:30 第三任接手；alt 14 點多要換活樹，叫停收手。
- 做完：第 3 批任務書 `~/aos/scratch/ext-register-1221/b3-task.txt`（逐行；掛點 init、status_lines、cwd_set、llm_begin／llm_end、llm_after（`screen_after`，02 沒列、照「agentround 不再叫擴充方法」補）、reply（`wca_warnings`）、reply_failed（`wca_over`）、round_end、stopping_locked、stopping、clear；`saved` 拼 `Agent.SAVED`）。sol9 寫完 14 支，diff 存成 `~/aos/scratch/ext-register-1221/b3/b3-sol9.patch`，**工作樹已照 HEAD 改回**（免得換版裝到沒審的碼），14 支的認領還在。
- 只驗了程序裡比表（`b3/tables.py`，HEAD 與套 patch 後）：`SAVED`、help 表、`ELSEWHERE`、欄位、status 的 compacting 行、ctl stop 的先後（畫面→timer、compact_ev）一樣，方法表只多十個掛點方法。**還沒逐行看 diff、沒跑暫存樹**。
- 定了沒寫進 02 的：`self.compacting` 是本體等待都看的 hold，留在本體（只搬 `compact_info`、`compact_ev`）；`agentask` 讀的 `interject_offered` 本來就是 `InterjectMixin` 的類別屬性，不動；`h_clear` 裡 eca 開畫面的那段（`screen_opening`、`screen_up`）留著。
- 下一步：`git apply` 那份 patch → 對 HEAD 逐行看 → 暫存樹兩套跑 `proto9/test/run`、walk.sh、hw.sh → 交。之後 4b 要等 small-fix 放 `agenttools`；第 5 批的 `mail_gate` 那半可先做（掛點 `screen_open` 由 eca 在 `agentscreen` 登記，沒人登記＝還在），compact 那半要讀 `agentcompact` 的 `fresh_of`、`cli_compacts`、`cli_compact_check`、`llm_begin` 的回傳值。

## 交接（第 5 批起）

第三任帶隊 context 近十萬，交第 3 批後換人。
- 第 5 批前半（`mail_gate` 不再 import `ecalib`）任務書已寫好：`~/aos/scratch/ext-register-1221/b5a-task.txt`（掛點 `screen_open`，eca 在 `agentscreen` 登記 `screen_open_at`；沒人登記＝還在，同原函式「問不到當還在」）。照它派 sol9、逐行看 diff（它每批都多改，連會壞的都有）、暫存樹比（`mail_gate` 沒專測，要自己做一次 `screen_busy` 帶兩種 `screen_open` 的比對）。
- 第 5 批後半（compact 與 claude）要先讀 `agentcompact` 的 `fresh_of`、`cli_compacts`、`cli_compact_check`、`compact_go` 的 `CLI_COMPACT`、`compact1` 裡 `llm_begin` 的回傳值與 `ecaclaudellm.compact_clear`，再定掛點 `compact_by_cli` 怎麼切、搬進 `eca/claude/eca_claude_compact.py`。
- 4b：small-fix-1221 已交 `agenttools`（7891e6443），動手前再看 claims；第 6 批等 4b、5 之後。
- 驗法照第 2、3 批：程序裡比表＋暫存樹兩套（`--commit HEAD` 與只 `--overlay` 點名的檔）跑 `proto9/test/run`、`~/aos/scratch/ext-register-b1/walk.sh`、`~/aos/scratch/ext-register-1221/hw.sh`。比表的腳本：`~/aos/scratch/ext-register-1221/b3/tables.py <lib>`（方法表、SAVED、WORDS、欄位、status、stop 的先後）。
