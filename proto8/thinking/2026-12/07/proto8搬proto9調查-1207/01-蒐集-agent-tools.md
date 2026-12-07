# 01 蒐集：proto8 的 agent／tools／hook／events／mailbox／stack

（只讀蒐集。路徑除特別標明，都在 `/home/guanyu/repo/aos/proto8/` 底下，下面省略 `proto8/` 前綴。）

## 結論
1. 這一塊分四層：**agent 定義夾**（interfaces.json 指路的一組檔）＋**stack 覆蓋層**（執行時狀態與自己改的那份）＋**tool 夾**（`_entry`／`_tooldef.json`／`_metainfo.json`，stdin 收 JSON、stdout 回字、錯誤一行 `名: error: Code 原因`）＋**一堆 `aos-*` 指令**（aos-agent 最大）。
2. 對外介面面最多的是 `aos-agent`（ctl／say／listen／ask／chat／open／tools／llm／history／hook／system／goal 共 12 個子命令），其次是 hook 點（agent-fsm 9 點、loop 4 點、eca／mcp 另有），再來是信箱格式（`aos-post` 的 letter.json）。
3. 工具共 80 多支：base 32、agent 38（含 hook handler 與不給腦的內部程式）、aos 21；用 18 份 pack（`py/packs/*.json`）按需疊進 `tools.json` 的 `$override`。
4. 有一批看起來是旁支或實驗：claude／codex 工具、guard、board_*／comm、kernel_gate、reviewer 與 review_round／promote／rollback／watch／measure 一整串、eca-claude-alt、aos-grow、aos-gdb 與 gdb_*（詳見第 3 節）。
5. 要搬到 proto9 最要先決定的：對外指令的輸出格式（proto8 錯誤格式是 stderr＋stdout 各一行 `名: error: Code 原因`、退 1，與 12-07 新規範的差別我沒讀 proto9，不比）、hook 規矩（退 10＝攔）、stack 檔案佈局、tool 定義格式。

## 1. 功能清單

### 1.1 agent 模板與規格
| 名稱｜做什麼｜誰用｜對外介面｜出處 |
|---|
| agent-fsm｜aos 自己的 agent：四格狀態機 idle／think／wait／act，問腦＝寄信給 llm kernel｜`aos-agent ctl add` 掛｜定義夾：`_entry`、`body.json`(`["aos-loop","loop.json"]`)、`loop.json`、`fsm.json`、`interfaces.json`、`tools.json`、`llm.json`、`system.txt`、`hookeds.json`、`subagents.json`、`_metainfo.json`｜`templates/agents/agent-fsm/`；格程式在 `py/aos/apps/agent_fsm/{idle,brain,wait,act}.py`（裝成 `$AOS_HOME/lib/aos/apps/agent_fsm/`，fsm.json 用 `{"$env":"AOS_HOME","$path":…}` 動態連結） |
| eca-claude｜外部 coding agent：每批 queue 交給 claude CLI 一輪，回答接進 history｜同上｜多 `cli.json`（kind、flags、`tools_sub`、`settings`、`mcp_servers`、`timeout_ms`）、`screen/`、`compact_hook`、`tools_sub.json`；`loop.json` 每格跑 `aos-eca-turn`｜`templates/agents/eca-claude/`、`py/aos/apps/eca/` |
| eca-claude-alt｜同 eca-claude 但用第二個 Claude 帳號 `~/.claude-alt`｜使用者｜同上｜`templates/agents/eca-claude-alt/`、`templates/README.md` |
| eca-pi｜eca 的 pi 身，每批一個 `pi --mode rpc`，回答途中收信（steer）｜同上｜`cli.json` `{"kind":"pi",...}`，有 screen｜`templates/agents/eca-pi/`、`templates/docs/03-eca-pi.md` |
| agent-python｜用一支 `agent.py` 宣告 agent，`python3 agent.py --compile` 編出定義夾（像 .c→.o，編完不再依賴原檔）｜寫定義的人｜`defs.Agent(desc, system=, tools=[std.pack(..)], llm=, fsm=std.fsm(), hooks=)`；`defs.main(agent)`；旗標 `--compile`、`--dry-run`｜`templates/agents/agent-python/`、`py/aos/agent_spec*.py`（agent_spec／_agent／_hooks／_lib／_load／_parts）、`py/aos/spec_base.py`、`spec_unit.py` |
| fn（@fn.tool／@fn.hook）｜一個 Python 函數寫成工具或 hook，docstring＋型別編出 `_tooldef`／`_metainfo`｜寫工具的人、agent.py｜`@fn.tool` ＋ `fn.main(f)`；`--compile [位置]`、`--dry-run`、`--tooldef`、`--metainfo`；錯誤 `fn.fail("Code","原因")`｜`py/aos/fn_mark.py`、`fn_run.py`、`fn_spec.py`、`py/aos/py/fn.py`、`knowledge/aos/tools_def.md#/fn` |
| defs.load 繼承／defs.lib 命名空間｜agent.py 衍生自另一支、引外部工具庫（工具名帶 `庫名_`）｜agent.py 作者｜`defs.load(路徑)`、`defs.lib("名", 根)`｜`py/aos/agent_spec_load.py`、`agent_spec_lib.py` |
| reviewer 範本｜重用 agent-fsm 的格，讓 review_round 試降級模型、留專精／退休建議｜review_round 工具｜`ladder.json`（ladder、repeat、min_score、watch、promote_by…）｜`templates/agents/reviewer/` |
| kits（gather／review）｜配給包：拼好的 system.txt＋tools.json，蓋在 agent-fsm 定義上｜`aos-agent ctl add/set-def --kit 夾`｜`kits.json`（role、dir、system、tools、tiers、shell）；system 分層 general.A.txt→site→role→task｜`templates/agents/kits/`、`knowledge/aos/kits.md` |
| agent_def 工具｜從範本複製出新定義、檢查、改定義的 tools／llm／system｜腦（def 包，無出廠範本掛它）｜`{"op":"new|check|tools|llm|system",...}`，`check` 回 `{"problems":[]}`｜`py/tools/agent/agent_def`、`knowledge/aos/agents.md#/New definitions` |
| 定義規格說明｜說明定義夾每個檔做什麼、stack 哪些檔是覆蓋層｜腦、人｜只是文件｜`knowledge/aos/definition.md`、`body.md` |

### 1.2 agent 執行狀態／生命週期（aos-agent 與周邊）
| 名稱｜做什麼｜誰用｜介面｜出處 |
|---|
| `aos-agent ctl add/rm/set-def`｜掛上、拔掉（stack 留）、換定義｜人、subagent／agents_ctl 工具｜`ctl add [-n 名 -w ws -s stack --limits JSON --envs K=V --parent --notify-box --auto-restart --kit --timeout-s --on-queued fail\|ok] XXX`；印 stack｜`py/aos/apps/agent/ctl/{add,rm,set_def,kit}.py`、`apps/agent/README.md` |
| `ctl start/stop/sleep/wake/pause/resume`｜啟停、睡醒、暫停（pause 不打斷當前步）｜人、self_ctl、agents_ctl｜`ctl stop\|sleep [--no-wait]`；phase：running／stopped／sleeping／stopping／stuck／paused(表上仍 running)｜`ctl/phase.py`、`knowledge/aos/status.md` |
| `ctl ls/state/where/who/retry`｜列 daemon 表、十一類狀態、找 stack／ws、由 stack 認名字、清冷卻重試｜人、self_state、agents_ctl｜`ctl ls [-l --json --deep]`、`ctl state [-j] [類別…]`、`ctl who --json`＝`{name,stack,ws,def,daemon,parent,notify_box}`、`ctl retry` 刪 `cooldown.json`｜`ctl/{ls,state,where,who,retry}.py` |
| `aos-agent say/listen/ask/chat`｜對 agent queue 丟話、等回答、一次做完、對話｜人、subagent 工具｜`say [-t 名 --from 誰] 話` 印信名；`ask` 預設不限時；`listen [--last N --follow --timeout-s]`｜`apps/agent/{say,listen,ask,chat}.py` |
| `aos-agent open/close/watch`｜開／關／看畫面（宣告了 `screen` 的才有）｜人｜`interfaces.json` `aos-agent.screen`｜`apps/agent/screen.py`、`templates/agents/eca-claude/screen/` |
| `aos-agent tools/llm/system/history/hook/goal`｜改這隻 stack 裡自己那份覆蓋層（不動定義）｜人、self_* 與 subagent 工具包它們｜見 1.4、1.7｜`apps/agent/{tools,llm,system,history,hook,goal}.py` |
| 目標解析｜`--target` ＞ `$AOS_AGENT` ＞ cwd `./.stack` ＞ `./`；daemon：`--daemon` ＞ `$AOS_DAEMON` ＞ 由 stack 往上兩層｜所有 aos-agent 子命令｜環境變數／旗標｜`apps/agent/README.md`、`knowledge/aos/cli/agent.md` |
| 冷卻與失敗重試｜外部服務失敗後 agent 照 `cooldown.json` 等 30 秒～30 分鐘｜agent-fsm（BrainFailed／SendFailed／BudgetMissing）、eca（CliFailed／ReplyMissing）｜stack 檔 `cooldown.json`、`retry.json`、`quiet.json`｜`py/aos/agentlib/cooldown.py`、`quiet.py`、`knowledge/aos/status.md` |
| slash 信｜剛好是 `/clear`、`/compact`、`/status`、`/usage`、`/exit` 的信由 aos 自己處理、不叫腦｜人、hook(context_wrap 寄 /compact)｜信內容字串，回 `[aos] slash: …`｜`py/aos/apps/agent_fsm/slash.py`、`compact.py`、`apps/eca/slash.py`、`knowledge/aos/me/compact.md` |
| context_wrap｜用量過門檻（預設 35%）先寄收尾信、再寄 /compact｜on_clock hook｜hookeds 條目 `config {"percent":35,"wrap":false}`｜`py/tools/agent/context_wrap`、`py/aos/agentlib/context_use.py` |
| aos-loop／aos-fsm／aos-idle／aos-exec｜(C++) 重複跑 body／一步狀態表／等待／起工具｜agent 定義的 `_entry`、loop.json、fsm.json｜loop 退出碼：0 再跑、10 停、其他停並回碼；fsm `next` 依退出碼查表；current state 在 `$AOS_STACK/stage.txt`｜`cpp/aos-loop`、`cpp/aos-fsm`、`knowledge/aos/cli/parts/{loop,fsm}.md`（底層歸別人，這裡只列介面） |

### 1.3 stack（一隻 agent 的狀態夾 `$AOS_STACK`）
| 檔／夾｜是什麼｜誰寫｜出處 |
|---|
| `history.jsonl`｜對話，每行一則 JSON 訊息（eca 只存 queue 信與最終答，不存工具呼叫）；改動前舊的搬 `history_removed.jsonl`｜body 追加；self_history／`aos-agent history` 改｜`knowledge/aos/me.md#/What is in your stack`、`body.md` |
| `queue/`（`new/` 待收）｜外面丟進來的信｜say／aos-post／clock／hook(mail_notify)｜同上 |
| `letters.json`｜`pending` 與 `dropped`(最近 50 封不回的：bad／blocked／failed)｜body；ask／listen 讀｜同上 |
| `tools.json`／`llm.json`／`system.txt`／`hookeds.json`／`subagents.json`｜覆蓋層：只存與定義的差異，`null`＝拿掉｜self_tools／self_llm／self_system／self_hook｜`knowledge/aos/definition.md#/Your own copy` |
| `mailbox/`（含 `archive/`）｜寄給這隻的信（與 queue 分開，不自動進對話）｜aos-mailbox／mailbox_send｜`knowledge/aos/mailbox.md` |
| `observed.jsonl`｜每次問腦、每次工具呼叫一行（kind think／compact／tool，含 usage、elapsed_ms）｜body｜`py/aos/observed.py` |
| `goal.json`、todo、`handoff.md`、`board.json`、`cooldown.json`、`retry.json`、`quiet.json`、`stage.txt`、`ctl.json`／`state.json`／`state_flux.json`(loop.json 宣告)、`think/pending.txt`／`brain_wait.json`｜各功能的小狀態｜各自｜散在上列各 README；`board.json` 見 `py/aos/comm/board.py` |
| `tools/<名>/`、`hookeds/<名>/`｜每支工具／hook 的小格（`AOS_STACK` 在 hook 內換成這格）｜body 起工具時建｜`py/aos/apps/hook/README.md` |
| `.stack` 搬家範本｜image 進 git 的 gitignore／gitattributes｜人｜`py/aos/apps/agent/stack.gitignore`、`docs/04-搬家.md` |

### 1.4 tools（逐類，每支一句）
共同契約：每支是一個夾，`_entry`(或 `_entry.json`)＋`_tooldef.json`(給腦看)＋`_metainfo.json`(自述)；stdin 一個 JSON 物件（旗標也可映射），stdout 印結果；錯誤兩路各一行 `名: error: Code 原因`、退 1。路徑相對 `$AOS_WS`。例 `py/tools/base/read/*`；契約的共用實作 `py/aos/tool_io.py`（622 行）。

| 類｜工具｜一句話｜出處 |
|---|
| 看（look）｜read、ls、view、stat、grep、glob｜讀文字檔(2000 行／50KB)、列夾、漸進看(JSON 照指標)、屬性、正規式搜內容、樣式找檔｜`py/tools/base/*` |
| 改（change）｜write、edit、copy、move、mkdir｜整檔寫、逐處字面替換(每處剛好一次)、複製、搬／改名、建夾｜同上 |
| 刪（delete）｜trash、remove｜搬進 `.trash/<時間>/`(可救)、真刪(夾要 recursive)｜同上 |
| shell｜shell、run_python｜跑一行 bash／一段 Python，回輸出與 `[exit code N]`｜同上 |
| 小工具（gadgets）｜peek_clock、peek_now_time、math、do_task｜daemon 時鐘、UTC 時間、算式、在自己 history 做一段任務後折成摘要(agent-fsm 限定)｜`py/tools/base/`、`py/tools/agent/do_task` |
| json｜json_get/ls/search/len/set/add/del、json_multi_get/set｜`FILE#/POINTER` 一格一格讀改；add 不蓋；multi 不回滾｜`py/tools/base/json_*` |
| jsonx｜jsonx_get/ls/search/set/add/del、jsonx_multi_get/set｜同 json，另 `follow`／`resolve` 穿過 `$ref`／`$env`｜`py/tools/aos/jsonx_*` |
| index｜index_view｜透過 `_index.json`／`_metainfo` 看節點底下每樣東西｜`py/tools/base/index_view` |
| self_*｜self_tools、self_llm、self_system、self_state、self_ctl、self_history、self_hook｜都是 `aos-agent` 子命令對「叫我的那隻」的包裝（`ctl who` 認人）；agent-fsm／eca 範本只開 self_tools＋self_state，其他要 `self_tools add` 加｜`py/tools/agent/self_*`、`knowledge/aos/me/*.md` |
| subagent｜subagent｜生自己的子 agent(算 `max_subagents`，預設 4)，op add／ls／ask／say／listen／tools／llm／history／hook／system／state／stop／start／sleep／wake／pause／resume／rm｜`py/tools/agent/subagent`、`knowledge/aos/agents/subagent.md` |
| agents_ctl｜agents_ctl｜`aos-agent ctl` 完整包裝，管 daemon 表上任何一隻，不記帳不算配額｜`py/tools/agent/agents_ctl`、`knowledge/aos/agents.md` |
| fork｜fork｜把自己連對話複製一份給一個 goal，只拿回短結論(`max_chars` 預設 600；只限 agent-fsm，eca 回 `BodyUnsupported`)｜`py/tools/agent/fork`、`knowledge/aos/agents/fork.md` |
| goal／todo｜goal、todo｜goal：get／set／done／pause／resume，停下沒信時身體丟 `[aos] goal:` 提醒；todo：ls／set／add／mark，存 stack 不在 history｜`py/tools/agent/{goal,todo}`、`knowledge/aos/tools/{goal,todo}.md` |
| mailbox｜mailbox_peek、mailbox_read、mailbox_send｜看、讀(預設讀完刪，`keep` 可存)、寄(含 `in_reply_to`、`daemon`、`box`)｜`py/tools/agent/mailbox_*` |
| comm（板）｜board_set、board_clear、board_wait、board_read、board_ls｜公開布告欄：我在做什麼、等誰；kits 用，無出廠定義掛｜`py/tools/agent/board_*`、`py/aos/comm/`、`bin/aos-comm` |
| events｜clock_register、self_hook｜時鐘登記(每 N cycle／一次／某時刻／cron，寄固定文字到 queue)、掛自己的 hook｜`py/tools/agent/{clock_register,self_hook}` |
| def｜agent_def、tools_def｜造 agent 定義／造新工具(new／check／add_entry／add_metainfo／add_tooldef)｜`py/tools/agent/{agent_def,tools_def}` |
| user zone｜user_send、user_verify（及 hook user_zone_guard）｜送信到使用者專區、驗回信真來自專區；專區細節別人在蒐集｜`py/tools/agent/user_*` |
| 外部 CLI 當工具｜claude、codex｜把一件事交給唯讀的 Claude Code／Codex CLI，同段對話續談；不在任何 pack｜`py/tools/agent/{claude,codex}`、`py/aos/agentlib/agent_tool.py` |
| MCP｜mcp_tool、`aos-mcp`、`aos-mcp-import`、`aos-mcp-launch`｜呼叫外部 MCP server 的工具；aos-mcp 把 aos-tools 登記檔變 MCP server(stdio，eca 自動接)；mcp-import 把外部工具凍結進 server 檔，tools.json 疊它；名字 `<server>_<tool>`｜`py/tools/base/mcp_tool`、`py/aos/apps/mcp*`、`py/aos/mcp_*.py`、`knowledge/aos/cli/mcp*.md` |
| ws_write｜ws_write｜只准寫自己 ws 內的文字檔(create／append／replace，每次 262144 bytes)，擋 stack 與定義夾｜`py/tools/base/ws_write`、`py/packs/ws-write.json` |
| kernel_gate｜kernel_gate｜自己當 kernel 閘：別人的起／改 proc 請求先進你信箱，你 pass／refuse；無出廠定義掛｜`py/tools/agent/kernel_gate` |
| 工具層測驗／換版｜measure、review_round、promote、rollback、watch、metainfo_check、box_check、shell_report、defs、feedback(工具)｜重跑考題量成本、七步審視、換版與退版、換版後觀察、核對 metainfo 估值、關箱比對、彙整 shell 帳、搜尋定義、交使用意見｜`py/tools/aos/*` |
| 腦端點函數｜llm_http、llm_fake、llm_forward、kernel、kernel_llm｜不是給腦的工具：把請求送 OpenAI 相容端點／假腦／轉下一層；kernel 站｜`py/tools/base/llm_*`、`py/tools/aos/{kernel,kernel_llm,llm_forward}`（kernel 本體歸別人） |
| 不是給腦的 hook handler 程式｜mail_notify、brain_notify、context_wrap、hook_noop、screen_linger、guard、user_zone_guard、gdb_trigger、gdb_watch｜見 1.5｜`py/tools/agent/*` |

### 1.5 tool 定義格式（tools_def）
- 一個工具＝位置(夾或 `FILE.json#/POINTER`)的三塊：`_entry`(怎麼跑)、`_metainfo`(自述：summary、resource、side_effect、idempotent、deterministic、interrupt、parallel、cost.time_ms、timeout_ms)、`_tooldef`(給腦：`description`、`parameters` JSON schema、`errors`)。`_tooldef` 也可寫進 `_metainfo.tooldef`，兩邊都有時 `_tooldef` 同鍵優先。出處：`knowledge/aos/tools_def.md`、`py/aos/tool_spec.py`、例 `py/tools/base/read/`。
- `tools_def` 工具 op：new（複製骨架）、check（ok／bad／made／note／example／try，最後一行是 stage x of 3）、add_entry、add_metainfo、add_tooldef。錯誤 `ArgumentsBad OpUnknown PathExists PathMissing FileBad PointerMissing MkdirFailed WriteFailed ToolBad`。出處：同上。
- 骨架範本 `templates/tools/tool-python/`、裁判比對器 `templates/tools/judge-llm/`。
- `tools.json`（註冊檔）：`{"$override":[pack 路徑…], "tools":{"名":{"path":…}|null}}`；`$override` 疊上去、`null` 關掉單支；壞掉的 pack 只丟自己的工具並在 stderr 警告一行；`aos-tools --file F add/rm/ls/get/call`。出處：`py/aos/apps/tools/README.md`、`knowledge/aos/packs.md`。
- 指示詞：`{"$env":"AOS_HOME","$path":"/lib/..."}`、`$ref`，定義裡所有指到範本外的路徑都用它。出處：`templates/README.md`。

### 1.6 packs／kits
| 名稱｜內容｜出處 |
|---|
| pack 18 份（`py/packs/*.json`，裝成 `$AOS_HOME/lib/packs/`）｜look(6)、change(5)、delete(2)、shell(2)、gadgets(4)、todo(1)、self(6)、mailbox(3)、goal(1)、json(9)、index(1)；選配 events(2)、subagent(3)、def(2)、jsonx(8)、comm(5)、ws-write(1)、kernel_gate(1)｜`py/packs/README.md`、`knowledge/aos/packs.md`（有每包字元數表） |
| agent-fsm 預設｜11 包、36 支(self 包關掉 4 支)；eca-claude 5 包 18 支(沒 look／change／delete／shell／subagent／goal／todo，CLI 自己有)；eca 子 agent `tools_sub.json` 只有唯讀 9 支｜`templates/agents/agent-fsm/tools.json`、`eca-claude/tools.json`、`tools_sub.json` |
| kits｜gather 與 review 兩包，裁掉 shell／delete／events／subagent／def／jsonx／kernel_gate／自我管理工具，加 comm 的 board_read／board_wait；不強制(write／edit 仍能改自己的 tools.json)｜`knowledge/aos/kits.md` |

### 1.7 hook
| 名稱｜做什麼｜誰用｜介面｜出處 |
|---|
| hook 引擎與 `aos-hook fire`｜照名字依序起掛在事件上的 handler，事件 JSON 從 stdin 給，交回各自退出碼與 stdout；攔不攔、改不改由發事件的程式定｜任何子程式（C++、shell）｜`aos-hook fire [-q] [--stop-on-nonzero] [--list F]… [--def D] [--stack S] 事件`，stdout `{"event":…,"hooks":[{"hook","code","stdout","error"}]}`｜`py/aos/apps/hook/main.py`、`py/aos/hook_run.py`、`hook_lists.py`、`hook_point.py` |
| 宣告(hooks)與被勾清單(hookeds)｜`interfaces.json` 最外層：`"hooks"`＝宣告檔(只是參考，程式不讀)、`"hookeds"`＝被勾清單｜定義作者｜被勾條目 `{"event","handler"(路徑或$env),"condition":[…],"every_ms"/"every_cycles","clock","config","timeout_ms"}`，stack 副本同名覆蓋、`null` 關閉｜`py/aos/apps/agent_fsm/hooks.json`、`templates/agents/agent-fsm/hookeds.json`、`py/aos/apps/hook/docs/*` |
| agent-fsm 的 9 點｜before_queue(可攔／改 content)、after_queue、before_tool(可攔／改 arguments)、after_tool(可改 content)、brain_failed、tool_added、on_clock、before_compact(可攔／改 instructions·clear·summary·restore)、after_compact(可改 summary·restore)｜agent-fsm 各格｜**規矩：handler 退 10＝攔(只限標 block 的點)；退 0＋stdout 一個 JSON 物件＝替換那幾鍵；其他失敗＝攔(block 點)或只警告**；輸入共同欄 event、hook、stack(`AOS_STACK` 在 handler 內是 `STACK/hookeds/NAME/`)｜`py/aos/apps/agent_fsm/hooks.json`、`py/aos/agentlib/hooks.py`、`agent_hooks.py` |
| loop 的 4 點｜after_start、after_stop(環境變數 `AOS_LOOP_CODE`、`AOS_LOOP_SIGNAL`、`AOS_LOOP_CAUSE`)、before_run、after_run｜aos-loop，由 loop.json 的 on_start／on_stop(／on_before_run／on_after_run) 起 `aos-hook fire`｜`py/aos/apps/hook/loop_hooks.json`、agent-fsm `loop.json` |
| eca 縮水版｜aos-eca-turn 發 before_queue／after_queue／brain_failed／tool_added／on_clock；before_tool／after_tool 只對經 aos-mcp 叫的 aos 工具；before_compact／after_compact 來自 Claude Code 自己的 PreCompact／PostCompact hook(`compact_hook`)。看不到 CLI 自己的 Bash／Write，要擋用 CLI 自己的 PreToolUse hook｜eca 範本｜`py/aos/apps/eca/hooks.json`、`py/aos/apps/mcp/hooks.json`、`templates/agents/eca-claude/README.md` |
| 出廠 handler｜mail_notify(on_clock 每 60 秒，有新信往 queue 寄 `[aos] new_mail: N new letters from A, B. …`，記 `hookeds/mail_notify/notified.json`)、brain_notify(brain_failed 條件 BudgetMissing，往 `AOS_NOTIFY_BOX` 寄 BLOCKED 信)、context_wrap、timer＋hook_noop(每 5 分鐘什麼都不做，掛點占位)、screen_linger(eca 停後延遲關畫面，預設 600 秒)｜範本｜`py/tools/agent/{mail_notify,brain_notify,context_wrap,hook_noop,screen_linger}` |
| 掛 hook 的指令／工具｜`aos-agent hook [ls|get|add --event … --condition … --every-ms … --config JSON|rm|reset]`、`self_hook`、直接改 hookeds.json、編譯時 `hooks=`｜人、腦｜`apps/agent/hook.py`、`knowledge/aos/cli/hook.md`、`me/self_hook.md` |
| 其他家的 hook｜kernel 有自己 3 點（`py/tools/aos/kernel/hooks.py`）；aos-gdb 的 before_tool／before_queue 斷點 handler `gdb_trigger`｜｜`py/aos/apps/hook/README.md` |

### 1.8 events（時鐘）
| 名稱｜做什麼｜介面｜出處 |
|---|
| clock_register 工具／`aos-clock-register`｜每 N cycle、一次、指定時刻或 cron 寄固定文字到 queue；不給 `box`＝叫醒自己，給 `box`＝別人的 `STACK/queue`｜`{"op":"add","name","every","text","box"?}`、rm、ls；收到 `[aos] clock: cycle 30. 文字`｜`py/tools/agent/clock_register`、`py/aos/clock_register.py`、`clock_when.py`、`knowledge/aos/clock.md` |
| `aos-clock`／daemon 時鐘｜daemon 的 cycle 計數（`peek_clock`）｜`$AOS_CLOCK`｜`py/aos/apps/clock/`（底層歸別人） |
| on_clock hook｜每格開頭按自己的 every_ms／every_cycles 發，不進對話｜見 1.7｜`py/aos/agentlib/hook_clock.py` |

### 1.9 mailbox／comm／post
| 名稱｜做什麼｜介面｜出處 |
|---|
| `aos-post`(C++)｜信箱資料夾 `tmp/ new/ cur/ archive/`，一封信是一個含 `letter.json` 的夾｜`init`、`send [--reply-to R --in-reply-to N --ordered]`、`take`、`take-all`、`see`(`{"sender","sent_at","reply_to","body"}`)、`done [--keep] [--reply]`、`regret`｜`cpp/aos-post`、`knowledge/aos/cli/parts/post.md` |
| `aos-mailbox`｜人用的信箱指令，包 aos-post｜`where`、`peek`、`read [--all --keep --drop --keep-to F]`、`send --to bob [-d DAEMON] --status S --title T "what"`；預設 stack `~/.aos/stack`｜`py/aos/apps/mailbox/`、`knowledge/aos/cli/mailbox.md` |
| agent 信的欄位｜`status` 六選一：REQUEST／DONE／BLOCKED／NEEDS-USER／FAILED／PROGRESS(其他＝`StatusBad`)；`title`、`what`、`outputs`、`not_done`、`decide`、`in_reply_to`、`reply_to`；收了 REQUEST 就要用其一回；`keep` 檔每封一行 `{"kept":"received|sent",…}`、不含絕對路徑｜`knowledge/aos/mailbox.md#/Mailbox rules`、`py/tools/agent/mailbox_send` |
| queue 與 mailbox 分開｜queue＝進對話的訊息(`{"role":"user","content":…}`)，mailbox＝agent 間公文；mail_notify 把「有新信」轉成一則 queue 訊息｜`knowledge/aos/mailbox.md` |
| comm/1 布告欄｜`<stack>/board.json`，格式 `board/1`：mode(here／busy／dnd／away)、text、doing、waiting_on、back_at、expires_at(預設 updated_at+24h)、accept(low／normal／urgent／none)、allow_from…；鎖 `<root>/comm/board.lock`；四步算法(讀檔→時鐘校正→過期→併機器事實)｜`aos-comm board set/clear/wait/show/ls [--deep]`、`aos-comm check`｜`py/aos/comm/{board,check,root,times,walk}.py`、`bin/aos-comm` |
| `aos-llm`(C++)｜問腦＝寄信到 `$AOS_LLM_KERNEL/requests/`，信 `{"endpoint","reasoning_effort"?,"request":{messages,tools},"priority"}`｜`aos-llm ask`／`send`+`recv`／`ls [--json]`｜`knowledge/aos/brain.md`（kernel 歸別人） |

### 1.10 orgs／starts
| 名稱｜做什麼｜出處 |
|---|
| orgs/basic｜一份專案分工文件(誰負責什麼、交給誰)；不是 agent、不強制；`cp -r` 到 `<專案>/wf/org`，答 `CHOICES.md` 九題，每位子抄一張角色卡；`extras/system.seat.txt` 指向角色卡；檔：README、CHOICES、letters、places、lead/、seat/、extras/(gates、improvements、site.txt、helper)｜`templates/orgs/`、`knowledge/aos/orgs.md` |
| starts/start-api、start-eca｜起手包，`cp -r` 後 `source env.sh` 就起一棵樹：start-api＝根＋llm kernel＋perm＋一隻 agent-fsm(ann，假腦)；start-eca＝根＋一隻 eca-claude｜`templates/starts/*/README.md` |
| daemons／kernels 範本｜daemon-root／daemon-sub；llm-kernel、daemon-kernel、procs-kernel、llm-team、kernel-python（歸別人，這裡只列名）｜`templates/daemons/`、`templates/kernels/` |

### 1.11 eca 相關
| 名稱｜做什麼｜介面｜出處 |
|---|
| `aos-eca-turn`｜答一輪：從 queue 認領一批交給 CLI，回答進 history；畫面開著的 claude 改走收件口(信不貼字，以 `Message from @NAME` 顯示)；history 被改過→下一輪開新對話；暫時 API 錯(429、5xx…)續做不停 loop；死了 CLI 跟著收(PDEATHSIG)｜loop.json：`aos-eca-turn --on-empty idle --on-busy yield $AOS_CD`｜`py/aos/apps/eca/main_turn.py`、`turn.py`、`batch.py`、`retry.py`、`midturn.py`、`reseed.py`、`handoff.py`、`knowledge/aos/cli/eca.md` |
| `aos-eca-screen`｜終端畫面(tmux)，給 `aos-agent open/close/watch`｜`screen/_entry`、`screen/interfaces.json`｜`py/aos/apps/eca/main_screen.py`、`agentlib/cli_screen.py` |
| CLI 接線模組｜按 kind(claude／codex／pi)起 CLI、session、MCP、cell、cfg、fault、linger、stream、a2a、ask、print、pi rpc｜`cli.json`｜`py/aos/agentlib/cli_*.py`、`pi_aos_screen.mjs` |
| 子 agent 與 skill｜`--tools` 多 `Agent`、`Skill`；`tools_sub` 指子 agent 的 aos 工具表(只拿 `mcp__aos_sub__*`)｜`cli.json`｜`templates/agents/eca-claude/README.md` |
| 權限｜範本 `--permission-mode dontAsk --allowedTools Read,Glob,Grep,Write,Edit,Bash`＝Bash／Write／Edit 全開沒人確認；關掉外掛與 skill(`--setting-sources project,local`)｜`cli.json`｜同上 |
| 閱讀指南｜eca 該讀知識庫哪些頁｜`knowledge/aos/eca_reading.md` |

### 1.12 其他
| 名稱｜做什麼｜出處 |
|---|
| `aos-grow`｜函數成長：把 inline 的 exec 搬成獨立檔或資料夾(`up --to dir|file`／`down`，`--dry-run`)｜`py/aos/apps/grow/`、`knowledge/aos/cli/grow.md` |
| `aos-feedback`｜記下指令／函數難用處與 AI 舒適度分數，不改目標；存 `$AOS_FEEDBACK`｜`py/aos/apps/feedback/`、`knowledge/aos/cli/feedback.md` |
| `aos-gdb`／aos.py｜用 Python 掛一隻執行中的 agent：斷點(before_tool 等)、條件暫停、看 history／observed／queue｜`py/aos/apps/gdb/`、`py/aos/gdb/`、`py/aos/py/`、`knowledge/aos/cli/gdb.md` |
| `aos-json-view`、`aos-asuser`、`aos-sandbox`、`aos-share`、`aos-sweeper`、`aos-daemon-ctl`｜JSON 檢視、換使用者跑、限資源沙盒、設共享夾 ACL、daemon 清理一輪、daemon 表操作｜`py/entries.json`、`knowledge/aos/cli/*`（多半屬 daemon／部署，歸別人） |
| `aos-tools`｜管 tools.json 註冊檔：add／rm／ls／get／call｜`py/aos/apps/tools/`、`knowledge/aos/cli/tools.md` |
| 知識庫｜`knowledge/aos/` 給 agent 讀的英文頁，`_index.json` 一句話索引，`tools/` 每工具一頁(目前只 38 頁，comm 的五支與 subagent／agents_ctl／self_* 等沒有獨立頁)｜`knowledge/aos/_description.md`、`tools/_index.json` |

## 2. 這塊對外有哪些介面面
1. **agent 定義夾佈局**：`interfaces.json` 是唯一入口，宣告 `aos-agent.{entry|screen, tools, llm, llm_keys, history, system}`、`hooks`、`hookeds`、`aos-observed.file`，別的檔名可自訂。出處 `templates/agents/agent-fsm/interfaces.json`、`knowledge/aos/definition.md`。
2. **stack 佈局**：見 1.3，覆蓋層只存差異；位置由 interfaces.json 宣告，所以 `aos-agent` 不寫死檔名。出處 `py/aos/declared_files.py`。
3. **tool 夾格式與呼叫契約**：1.4／1.5。出處 `py/aos/tool_io.py`、`knowledge/aos/tools_def.md`。
4. **tools.json／pack 疊法**：`$override`＋`null` 關閉。出處 `knowledge/aos/packs.md`。
5. **hook**：被勾清單格式、各家點清單與輸入輸出欄、退 10＝攔、`aos-hook fire` 輸出 JSON，見 1.7。出處 `py/aos/apps/hook/docs/*`。
6. **mailbox 信件**：aos-post 夾結構＋agent 信欄位，見 1.9；queue 訊息是 `{"role":"user","content":…}`（`knowledge/aos/mailbox.md#/The mail_notify hook`）。
7. **agent 控制**：`aos-agent ctl …` 與對應工具 self_ctl／agents_ctl／subagent；`--no-wait` 供自己對自己下指令；有 `AOS_KERNEL` 時 stop／sleep／start／wake 先經 kernel，被拒是 `CtlRejected`。出處 `knowledge/aos/agents.md`。
8. **subagent 怎麼派**：先 `agent_def new` 或用現成定義夾，再 `subagent {"op":"add","def","name","ws"}`；啟動時以環境變數帶 `AOS_PARENT_STACK`、`AOS_NOTIFY_BOX`；之後 ask／say／listen；收掉用 rm(stack 留，`purge` 才刪)。差別：fork＝複製自己拿結論；agents_ctl＝管任何一隻不能對話。出處 `knowledge/aos/agents/subagent.md`、`fork.md`、`py/aos/agentlib/agents_cmd.py`。
9. **腦請求信**：`{"endpoint","reasoning_effort","request","priority"}`，見 1.9。出處 `knowledge/aos/brain.md`。
10. **環境變數契約**：`AOS_HOME`、`AOS_STACK`、`AOS_WS`、`AOS_DAEMON`、`AOS_KERNEL`、`AOS_LLM_KERNEL`、`AOS_AGENT`、`AOS_CD`、`AOS_CF`、`AOS_CLOCK`、`AOS_NOTIFY_BOX`、`AOS_PARENT_STACK`。出處散見上列文件（`knowledge/aos/cli/tool_env.md` 為工具環境，我沒細讀）。
11. **錯誤格式與代號**：一行 `程式: error: Code 原因`，代號表 `knowledge/aos/errors/common.md`、`cli/errors.md`（沒細讀）。
12. **機器可讀介面**：`ctl ls/state --json`、`tools ls --json`、`aos-hook fire` 的 JSON、`ctl who --json`；其他多是人讀文字。

## 3. 看起來沒在用或歷史包袱（證據）
| 項目｜理由與證據 |
|---|
| `guard`｜README 自稱「under review，不要拿來限制 agent」，沒接進任何出廠定義或 kit（`py/tools/agent/guard/README.md`） |
| claude／codex 工具｜不在任何 pack，非 docs 檔只有 `py/docs/03-索引-agent等.md` 與 `templates/docs/01-eca-claude.md` 提到；最後改 11-22（`git log`）；eca 範本已用 CLI 自己的機制取代它的位置（我推論，無明文） |
| comm／board_*｜`knowledge/aos/packs.md` 寫「in no stock definition」，只有 kits 用；知識庫 `tools/` 沒有這五支的頁 |
| kernel_gate｜`packs.md` 寫 in no stock definition（kernel 範本有大量提及，與 kernel 線有關，歸別人判） |
| ws-write pack｜「in no stock definition」，`packs.md` |
| events／def／jsonx／subagent 四包｜`packs.md` 寫無出廠範本掛；eca 範本 11-22 拿掉 events／def／jsonx(`eca-claude/README.md`)；agent-fsm 也沒掛 subagent（`agent-fsm/tools.json` 只有 11 包） |
| eca-claude-alt｜與 eca-claude 只差帳號目錄，`templates/README.md` 一句帶過 |
| reviewer 範本與 py/tools/aos 的 review_round／promote／rollback／watch／measure／metainfo_check／box_check／shell_report／defs｜屬「模型降級試驗與換版」實驗線，不在 pack、不在範本 tools.json、`knowledge/aos/tools/` 沒有頁；`templates/tests/reviewer/` 有測試；沒查到近期有人在用 |
| `py/tools/aos/jsonx_*`｜放在 `tools/aos/` 層而非 base，和 pack 對不上位置，是歷史分層痕跡（猜測，無明文） |
| `agent-python` 與 aos.py／fn 編譯庫｜是活的（11-19、11-20 新做，有測試），但 proto8 有兩條寫定義路徑(手寫 JSON／agent.py 編譯)，搬 proto9 時要選一條 |
| 兩個 hook 寫法並存的痕跡｜`hooks.json` 宣告「只是參考」、`hookeds` 才有效；舊稱 `$override` 疊 hook 已改，`thinking/2026-11/21/hook-新格式施工-1121` 記沿革 |
| `archive/`（aos-home、langs、tree-swap）｜已封存，`archive/README.md`；非本塊 |
| 知識庫英文 `knowledge/` 與 `knowledge-zh-md/` 並存｜中文版是鏡像，是否同步我沒查 |
| `aos-grow`、`aos-feedback`、`aos-gdb`、`aos-share`｜都有知識庫頁與 README，但不在任何範本流程中被呼叫；是否仍在用，沒查到使用紀錄 |

## 4. 不確定、沒查清楚
- proto9 規範、原型不在我範圍，**沒比對**；上面「介面面」只是 proto8 現況。
- 38 支 agent 層工具逐支介面我只讀了 `_index.json` 描述與少數 `_entry` 檔頭，沒逐支驗證 stdin 欄位。
- `py/tools/agent`、`py/tools/aos` 的實際支數：我是從 `_index.json` 數的，base 32、agent 38、aos 21（含非給腦的 handler 與 kernel 站），沒執行驗證。
- `kernel` 相關(kernel_gate、`py/tools/aos/kernel*`、`templates/kernels/`)只列名，介面歸別人。
- stack 內 `goal.json`、todo、`board.json`、`handoff.md` 的 JSON 欄位細節沒逐檔讀(goal 欄位只見 `aos-agent goal get` 的描述：status、text、reminded N of LIMIT、reason、set_by、updated)。
- `wf/knowledge/code-map.json` 與 `code-map/proto8/*.json` 只確認存在(cpp、frontend、kernels、knowledge、proto8、py、templates 七份)，沒讀內容，所以沒拿它當證據。
- agent-fsm 的 `act`／`think` 內部如何組 tool 呼叫與冷卻表細節(間隔 30 秒起加倍到 30 分鐘等)只讀了 README 摘述，沒讀程式。
- 「誰在用」欄裡，工具是否被其他 workflow 呼叫，我只 `rg` 過 `proto8/` 內非 thinking／archive／docs 的檔，沒查 `wf/`、`proto9/`。
