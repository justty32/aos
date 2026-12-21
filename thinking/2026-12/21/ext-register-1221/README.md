ext-register-1221：擴充自己登記的後幾批照 12-21 的 HEAD 重排成提案、審過；4a 交成 ae91ff102；第 2 批（呼叫與 help 照 PLUG）、第 3 批（一輪、停、存、clear）、第 5 批（mail_gate 與 compact 照 PLUG）交了；4b 交了（ext 開關照 PLUG）；第 6 批（文件跟上 PLUG、Agent.DOMS，impl/main.md 補 plug 一句）也交了，sol2、sol3 寫，整條線做完。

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
- 4a 的驗見交件訊息（ae91ff102）：兩套暫存樹全測、`load_source` 整份 dict 比、一次性路徑 56 行一樣。
- 交 4a 時 `agent.py` 還掛著 image-gen-1221 的 stale 認領，窗口 release 後交成 ae91ff102（交前核過 40a239700 等新 commit 沒碰這四支、也沒新的 `load_source` 呼叫者）。
- 原本 compact-fix-1221 認領了 `agentcalls`、`agentround`、`agentcompact`、`agentwca`、`agent_state`、`agentctl`、`agenttools`，第 2、3、4b、5 批都撞；它 12:27 交成 40a239700、放掉認領，這幾批可以開工。

- 第 2 批（第二任帶隊）：重量後照 02 做。`PLUG` 多三個鍵：`calls`（X 級 eca、wca、attention、llm；agent 級 goal、compact、timer、mail）、`calls_unlocked`（llm 免鎖的捷徑）、`help`（`rows` 寫「排在誰後面」、`here` 寫「這級／這字在不在」、`elsewhere`）；`agent_plug.py` 加 `method`、`words`、`here`、`check` 與 `PlugError`；`Agent.WORDS`、`Agent.ELSEWHERE` 在 `agent.py` 拼，`Agent.__init__` 對名字，`agent-src` 接 `PlugError`（起不來 1）。`X eca claude` 那段搬進 `h_eca` 開頭；compact 的旗標解析搬成 `h_compact`；timer 多一個 `TimerMixin`（`h_timer`、`timer_on`），`agenthelpagent` 不再 import `timerusage`；goal、compact 的 `has_ext` 檢查進各自的 handler。kernel 照舊寫在本體（03 說「順手」，沒做）；`handle1`、`h_agent` 的 usage 字串照舊列擴充的字（輸出不變）。
- sol9 這批又多改三處沒叫它改的（一處會壞），已照 HEAD 改回；四個新函式的 docstring 帶隊補上。
- 第 2 批的驗見交件訊息（1531960ab）。

## 第 3 批

換版前中途停（第三任把 sol9 的 patch 存起、工作樹改回），換版後套回、逐行審（sol9 多改四處，照 HEAD 改回）、暫存樹比過後交。驗法見交件訊息。

## 第 5 批（第四任）

- 前半：`mail_gate` 不再經 `mailgatefree` import `ecalib`（`screen_open` 由入口傳下去，掛點 `screen_open`）；後半：`agentcompact` 不再叫 eca、claude 的東西（掛點 `compact_by_cli`、`compact_cli_start`、`compact_cli_end`，新檔 `eca_claude_compact.py`）。細節見交件訊息。
- sol8 寫前半，多改五處沒叫它改的（兩處會壞），照 HEAD 改回；sol6 寫後半，沒有多改。
- 驗見交件訊息（3851a53b2）。

## 4b（第五任）

- `PLUG` 多 `'ext'`：`names`（`{級: (排在誰後面, 名字)}`，None＝排第一）、`switch`（`{(級, 名字): {add, rm, rm_locked, note, load, open, serve}}`）、`defaults`；`agent_plug` 加 `ext_names`、`switch`、`defaults`。`Agent.TOP`、`DOMS` 由 `agentext.EXT` 加各 `PLUG` 拼，跟原本一樣。`agentext` 不再 import `ecalib`、`agentclaude`、不寫擴充的名字；掛點 `llm_argv`、`llm_selfless`、`ext_loaded`。新檔 `eca/eca_ext.py`；`ClaudeLineMixin` 改列進 eca 的 mixins。
- 跟計畫不同兩處：同一名字有幾個提示時取最後一個不空的（llm-self 原本 wca 先講；比表抓到，sol6 也問了）；`X/eca/` 改在寫登記後放（只在寫檔出錯時有差）。`ext_missing` 的 `CALLS` 沒動。
- sol6 寫主體八支，沒多改；sol8 寫小的九支，多改 `agentsrc.tool_words` 一處（tuple 會變），照 HEAD 改回。帶隊改 `agent_plug` 檔頭行序（任務書寫錯）、提示取最後一個，補 eca 的 README 與 docs 一行。
- 驗：`b4b/ext_cmp.py`（有無根 × 各級清單 × 6 種 llm 行：known、開關、提示、預設、`llm_run_argv`、`llm_selfless`；三種起來的 `ext_load` 加 11 個 add／rm），10176 行只差 lib 路徑；`b3/tables.py` 方法表只多新方法與 `EXT`、`TOP`、`DOMS`，少 `note_llm_self`。暫存樹兩套（`--commit HEAD`、只 `--overlay` b4b/files.txt 那 19 支）起了，第一次 16:13 登入逾時中斷；16:20 重起只跑改後那套：2888 過 13 不過，全是第 5 批 base 也掛的 fit 逾時，hw.sh 只差 pid，交了。

## 第 6 批（第六任）

- `lib/agent/README.md`：`agent.py` 改寫成頂層（列擴充、拼 Agent），補 `agent_plug.py`、`agent_state.py`，`agentext.py` 寫明名字在 `EXT` 與各 `PLUG` 的 `ext`，四支 agenthelp 併一列，`agentfollow` 的細節搬進 docs，`agentext.DOMS`→`Agent.DOMS`。檔貼著 4 KB（4092）。
- `docs/design.md`：「子領域在一處列」照 HEAD 改寫（`Agent.DOMS` 由 `agentext.EXT` 加各 `PLUG` 拼，`read_levels` 由 `load_source` 帶進去），加「擴充自己登記」（`PLUG` 的鍵、19 個掛點、照 `PLUGGED` 的順序、`PlugError` 起不來）。`docs/modules.md` 加 `agent_plug`、`agentfollow`，`agenttools` 的 `llm_selfless` 改成問擴充。
- `spec/impl/main.md`「Dependencies point one way」補 12-17 04 定的那句 plug。中文頁不在 repo，不產。
- `cli_compacts`、`cli_compact_check`、`eca_ext.py`、`ClaudeLineMixin` 的說法已在 eca 那邊的 README、docs（第 5 批、4b 交時補的），agent 這夾不重寫。
- sol2 寫 agent 的三份（用 `agent goal set` 加 `agent ask`，沒多改，但 README 壓字時把末行的連結與字樣也壓掉）；sol3 寫 main.md 一句，沒多改。帶隊照 HEAD 核過每句說法，補回末行連結與 `agentext.py` 的職責，再壓字到 4 KB 內。
- 驗：`end-check` 這幾檔 ok；逐句對 HEAD 的 `agent.py`、`agent_plug.py`、`agentext.py`、`agentsrc.py`、`agent-src`（`PlugError` 退 1）與各 `PLUG` 的 `at`（`grep` 掛點）；`grep` proto9 的 md 已無 `agentext.DOMS`。
