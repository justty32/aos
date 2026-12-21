ext-register-1221：擴充自己登記的後幾批照 12-21 的 HEAD 重排成提案、審過；4a 交成 ae91ff102；第 2 批（呼叫與 help 照 PLUG）sol9 寫、暫存樹比過；第 3 批起換人接。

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

## 交接（第 3 批起）

第二任帶隊 context 近十萬，交第 2 批後換人。接手的照 [02](02-plan.md) 與 12-17 的 [03](../../17/ext-register-1217/03-推薦的做法.md) 掛點表做 3、4b、5、6：
- 第 3 批：掛點 `init`、`saved`、`status_lines`、`cwd_set`、`llm_begin／llm_end`、`reply`、`round_end`、`stopping_locked`、`stopping`、`clear`；`agentask` 的 `interject_offered` 照 02 那列。照第 2 批的寫法：`PLUG` 加鍵、`agent_plug` 加照掛點叫的函式、`check` 把新鍵的方法名也對上。
- sol 的任務寫到逐行（第 2 批的任務書在 `~/aos/scratch/ext-register-1221/b2-task.txt`，格式可照抄：每支檔列要改的行、搬的字逐字、最後寫「只改點名的行」）；收前逐行看 diff，它每批都會多改幾處。
- 驗：程序裡比表（help 表、方法表、`SAVED`）＋暫存樹兩套（`--commit HEAD` 與只 `--overlay` 點名的檔）跑 `proto9/test/run`、`~/aos/scratch/ext-register-b1/walk.sh`、`~/aos/scratch/ext-register-1221/hw.sh`（每個擴充那級的 help 與不認得的字，帶與不帶各走一次），diff 只准差時間、pid、暫存名。

## 交接（第 2 批起）

帶隊的 context 已過十萬，照規矩換人。接手的照 [02](02-plan.md) 做 2、3、4b、5、6，一批一個 commit：
- 開工先重量：40a239700（compact-fix）動了 `agentcalls`、`agentround`、`agentcompact`、`agentwca`、`agent_state`、`agentctl`、`agenttools`，01 的行號與 self 呼叫表要在新 HEAD 重掃一次。
- 第 2 批的起點：`agentcalls.handle1` 的 X 級（`eca`＋`eca claude`、`wca`、`attention`、`llm`；`handle` 開頭 `llm` 那條免鎖的捷徑也要照表）與 `h_agent` 的 agent 級（`goal`、`compact` 的旗標解析、`timer`、`mail`，`goal`／`compact` 的 `has_ext` 檢查）改成照 `PLUG['calls']`；`agenthelp*` 的列照 `PLUG['help']`（timer 的 `TIMER_ROW(S)` 由 timer 登記）；`agent_plug.py` 加照掛點叫的函式與 `Agent.__init__` 的名字檢查。
- sol 寫時任務要寫到逐行，並寫明「只改點名的行」；收之前逐行看 diff（4a 它多改了五處）。驗法照 02：只 `--overlay` 點名、`proto9/test/run` 兩邊比、加走到的路徑（第 2 批是每級 help 與不認得的字）。
