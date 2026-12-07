本檔蒐集 proto8 今天「外面叫 agent 的工具」（aos-tools call、aos-mcp、eca 接線）怎麼做，只列事實，供 proto9 `tools call` 條文參考。

路徑縮寫：`A`＝/home/guanyu/repo/aos/proto8/lib/aos/apps，`L`＝/home/guanyu/repo/aos/proto8/lib/aos，`T`＝/home/guanyu/repo/aos/proto8/templates。已對照程式碼核實，不只靠前一輪蒐集。

## 0. 最重要的一句

proto8 **沒有「經 agent 行程叫工具」這件事**。`aos-tools call` 與 aos-mcp 都是直接讀登記檔、直接起工具行程；agent 行程（loop／fsm）不在路徑上。proto9 要的 `X agent tools call` 在 proto8 沒有對應物，只有三條各自為政的叫法（見 §1、§2、§3 三處對照）。另外 proto8 全程沒有 inputSchema 驗證、也沒有 `AOS_AGENT_SELF`（`grep AOS_AGENT_SELF` 在 lib、py 都 0 筆）。

## 1. `aos-tools call`

- 位置：`A/tools/main.py`（`cmd_call` 370-418、`counted_call` 421-441）。bin 是 `proto8/bin/aos-tools`。
- argv：`aos-tools [--file F] call NAME [ARGS_JSON]`（main.py:13 說明、373 檢查 NAME 加選填 ARGS_JSON，其他＝ArgumentsBad）。`--file` 子命令前後都收（tools/README.md「命令列小修」）；沒給 `--file` 且 `./tools.json` 不在＝stderr 一行 warning、當沒工具（README 同段）。
- 參數：ARGS_JSON 給了就**原樣、不驗**寫進暫存檔接到 fd 0（main.py:358-367 `stdin_from`；README「call NAME ARGS_JSON … 原樣（不驗）」）；沒給＝沿用呼叫者的 stdin。所以 **aos-tools call 不做 JSON 語法檢查，更不驗 schema**。
- 找工具：只看登記檔（疊完 `$override`，`tools_of(reg)`）；名字不在＝`ToolMissing … (available: …)`（main.py:376-378）；名字不合 `[A-Za-z0-9_-]{1,64}`＝RegistryBad（379-381）；登記了但壞（路徑不在、tooldef 壞）＝報原錯、帶工具名（382-386，README「一支壞掉不擋 ls」）。
- **不經 agent 行程、不跑 hook、不做權限／白名單檢查**：cmd_call 裡沒有任何 hook 或 agent 狀態的讀取；最後 `os.execve(aos-exec …)`（main.py:411-412）把自己換成 aos-exec。能叫哪些工具＝登記檔有哪些，沒有別的閘。
- 三種工具（資料夾、JSON#指標、可執行檔）都由 aos-exec 起，arguments 從 stdin 進（README「三種工具都經 aos-exec」）。
- 環境（main.py:387-405，README「call 時後面的贏」）：優先序「工具自己的 .env ＜ 呼叫者環境 ＜ `env_file` ＜ 登記格 `env` ＜ `AOS_STACK` 小格」。`env_file` 每次 call 才讀，不在＝PathMissing 不跑。
  - `AOS_STACK`：父有設才改成 `<父 stack>/tools/<名>/`（結尾 `/`）並交 `aos-exec --stack-lazy`（小格不先建）；父沒設就拿掉，交 aos-exec 給預設（main.py:394-401）。
  - `AOS_STACK_IN_CALLER=tools/<名>`：父有 stack 才給，每次重設，登記 env 蓋不掉（main.py:398-399）。
  - `AOS_WS` 等其他 AOS_*：`aos-tools call` **自己不設**，全靠繼承呼叫者的環境（`env = dict(os.environ)`，main.py:387）。aos-exec README 只說「沿用 $AOS_WS」（cpp/aos-exec/README.md:14）。cwd：cmd_call 沒有 chdir；JSON 指標型工具的 cwd 是 JSON 檔所在資料夾（README「也收 檔.json#/指標」），其餘我在程式裡沒查到明文規定（未證實）。
- 逾時：**`aos-tools call` 自己沒有逾時**；逾時由呼叫者做（aos-mcp 的 `call`、agent_fsm/act.py 各自 `communicate(timeout=…)` 加 TERM 整群、2 秒後 KILL）。
- 輸出與結束碼：stdout 原樣＝工具的 stdout；結束碼＝工具的（工具被訊號殺＝128+N）（main.py:73-74 說明、`counted_call` 441）。自己的錯：stderr 一行 `aos-tools: error: 代號 原因`、退 1；判別規則「stderr 有 `aos-tools: error:` 這行＝這支錯，沒有＝工具的碼」（main.py:73-74）。
- `--uses N`（11-24）：登記格帶 uses 時 call 改當子行程跑，成功才倒數、到 0 把那格從登記檔拿掉（main.py:408-414、421-441）。proto9 無對應。
- 列表類：`ls` 短版一行「名 TAB 說明第一句」、`ls -l`、`ls --json`（完整 tooldef＋metainfo，aos-mcp 與 agent_fsm 都吃它）、`get 名`（README「命令列小修」）。一支壞的 `ls` 只 warning 跳過、退 0、`--json` 不列（README「一支壞掉不擋 ls」）。tooldef 快取在 `$AOS_STACK/tooldef_cache.json`（README「可執行檔的定義快取」）。

## 2. 腦（agent-fsm）怎麼叫工具——最接近「過 agent 的檢查與 hook」的路

`A/agent_fsm/act.py`（本格是 fsm 的一格，不是 `aos-tools call` 的一部分）：

1. 工具清單＝`aos-tools [--file F] ls --json`，並讀每支 `_metainfo.timeout_ms`（act.py:141-155；沒寫＝不設上限，與 aos-mcp 的預設 60 秒不同）。
2. 名字只認登記過的，否則 history 寫 `act: error: ToolUnknown …`（act.py:161-164）；arguments 不是 JSON 字串／解不開＝`ArgumentsBad`（166-172）。**沒有 schema 驗證**（`grep jsonschema|validate` 在 act.py、mcp/main.py 都無）。
3. `H.guard_tool(name, cid, parsed)` 跑 **before_tool**（act.py:173；`L/agentlib/agent_hooks.py:115-120`）：hook 退 10＝攔，tool 訊息＝hook stdout（空＝`[aos] hook: tool NAME blocked by hook HOOK.`），不記 observed、不觸發 after_tool；退 0＋JSON 的 `arguments` 鍵＝改參數（改過的只交給工具，history 的 tool_calls 不動）。
4. `Popen(["aos-tools","--file",F,"call",name], start_new_session=True)`，arguments 走 stdin，繼承 agent 自己的環境；逾時整群 TERM、2 秒 KILL（act.py:187-206）。
5. 記 `observed.jsonl`：`{kind:"tool", name, def, stack:"tools/名", code, elapsed_ms, in_bytes, out_bytes, child}`（act.py:207-216；`stack/tools/<名>` 的 child 記號是子 agent 帳）。
6. 失敗／逾時：往 content 附 `[aos] tool: NAME exit code N.` 與 stderr 最後 2048 bytes（act.py:217-228）；**回給腦、不停**。
7. **after_tool**（act.py:230）：事件帶 name、id、arguments、content、code（逾時＝null）、timed_out；hook 可換 `content`。再 append `{role:tool, tool_call_id, content}` 進 history。
- 事件 JSON 共同欄：`event`、`hook`、`stack`（handler 內 `AOS_STACK` 是 `STACK/hookeds/NAME/`）（`A/mcp/hooks.json`）。

→ 這條路的檢查（登記名、JSON 解析、before_tool、逾時、after_tool、observed 記帳）才是 proto9 `tools call` 想「照樣過」的內容，但 proto8 只有模型叫得到。

## 3. aos-mcp

- 是什麼：stdio JSON-RPC 的 MCP server，「包在 aos-tools 上的小包裝」（`A/mcp/main.py:1-4`）。只做 `initialize`、`ping`、`tools/list`、`tools/call`、`notifications/cancelled`（main.py:27、303-321、366-370）；protocol 預設 `2025-06-18`、serverInfo `aos-mcp 0.2`、capabilities `tools.listChanged: true`（main.py:46、306-308）。
- 命令列：`aos-mcp [--ws WS] [--stack DIR] [--timeout-s N] [--enable-logs [--logs-path FILE]] [--hooks DEF] [--own FILE] [REGISTRY...]`（main.py:47）。**綁的是登記檔，不是 agent**：它不認得 agent 名、不問 daemon、不問 agent 行程。`--ws`＞`$AOS_WS`（必有，否則 WsMissing，main.py:135-136）；`--stack`＞`$AOS_STACK`＞`WS/.stack`（143）；REGISTRY 不給＝`./tools.json`；多份合併、撞名＝ToolsBad（main.py:199-200）；`--own FILE` 在就只用它（main.py:174-177）。自己的錯 stderr 一行 `aos-mcp: error: 代號 原因` 退 1（main.py:30）。
- tools/list：每次都重跑 `aos-tools --file REG ls --json`（main.py:187-214）；`spec`＝`{name, description＝tooldef.description, inputSchema＝tooldef.parameters（沒寫給空物件 schema）, annotations}`；annotations 只搬 `side_effect→readOnlyHint(反)`、`idempotent→idempotentHint`、`resource 含 llm/net→openWorldHint`（main.py:149-160）。env 等工具側欄位不送給模型（tools/README.md 末句）。
- tools/call（main.py:259-296 `tools_call`／`run_tool`）：
  1. 名字不在清單＝JSON-RPC error `-32602 no such tool`（262-263）。
  2. `_metainfo.parallel:false` 的工具同名排隊（`SERVER.gate`，serve.py:61-66）；排隊中被取消＝`-32800`（265-266）。
  3. before_tool（`H.guard_tool(name, cid, args)`，`cid`＝JSON-RPC id 轉字串、無則空，274-276）：攔下＝回 `{content:[{text}], isError:false}`——**攔下不算 isError**（277-278）；hook 自己失敗（HookFailed／HooksBad）＝`isError:true`、文字是那行錯、櫃台不死（`HookStop`，268-269）。
  4. `Popen(aos-tools --file REG call NAME)`，`env = os.environ + AOS_WS + AOS_STACK`（`call()`，main.py:217-239；注意它給的 AOS_STACK 是 **agent 自己的 stack**，小格由 aos-tools 再算），`start_new_session=True`，stdin 寫 `json.dumps(args)`。
  5. 逾時＝工具 `_metainfo.timeout_ms` ＞ `--timeout-s`（預設 60，0＝不限），到了整群 TERM、2 秒 KILL（main.py:221、231-237）。
  6. 結果：退 0＝stdout 整段當 text；退非 0 且 stdout 空＝`aos-mcp: error: CommandFailed NAME exited N with empty stdout`；逾時＝`… timed out (N s); its process group was killed`（282-287）；退非 0 另附第二段 text＝`[aos] tool: NAME stderr (last 2048 bytes at most):` 加 stderr 尾（289-290）；`isError = code != 0`（296）。工具與 aos-tools 的 stderr 另原樣轉印到 aos-mcp 自己的 stderr（`tail_of`，main.py:90-98，即 MCP client 的 log）。
  7. after_tool（291-295）：事件帶 name、id、arguments、content（所有 text 以換行接起）、code、timed_out；hook 可換 content——**換了就整段變成一段 text**（附的 stderr 尾也被蓋掉）。after_tool hook 失敗＝只 stderr 一行 warning（`A/mcp/hooks.json` description）。
- 記錄：預設**不記**；`--enable-logs` 才在 `<stack>/aos-mcp-logs.jsonl`（或 `--logs-path`）每次呼叫寫一行 `{name, arguments, code, elapsed_ms, called_at}`（main.py:242-247、280-281；被 hook 攔下的不記）。只給 `--logs-path` 沒給 `--enable-logs`＝ArgumentsBad（121-122）。log 沒有任何程式會讀（`log規範調查-1207/01-蒐集-proto8.md:53`）。
- 併發（serve.py 全檔）：每個 tools/call 一條執行緒；回覆照 id 回；stdout 一次寫一則（拿鎖）；`notifications/cancelled`＝收掉那次行程群（TERM→2 秒→KILL）、不回覆；stdin 讀完等所有執行緒回完再走。hook 一次一個（`HOOK_TURN` 鎖，main.py:52、275、291；原因：同一 hook 小格 `<stack>/hookeds/<名>/event.json` 同時寫會撞，11-24 實測）。**沒有「等 agent 閒」或跟 agent 行程的任何鎖**。
- list_changed：每次 tools/call 做完重讀清單，簽名變了就緊跟在回覆後送 `notifications/tools/list_changed`（main.py:339-350、serve.py:73-82）——因為腦可用 self_tools 加減工具。proto9 若要保留，是 `tools ls` 要能被重讀。
- 另有 `aos-mcp-import`、`aos-mcp-launch`（外部 MCP server 的匯入／啟動，stdio 外部 server 經 aos-mcp-launch；agentlib/cli_session.py:82）：屬外部 MCP，與 `tools call` 無關。

## 4. eca（Claude Code 當 agent 本體）怎麼用 aos-mcp

- cli.json（`T/agents/eca-claude/cli.json`）：`flags` 開 CLI 內建 `Read,Write,Edit,Glob,Grep,Bash,Agent,Skill`、`--permission-mode dontAsk`、`--allowedTools Read,Glob,Grep,Write,Edit,Bash`、`--strict-mcp-config`；`tools_sub: "tools_sub.json"`；`claude_mcp: [user,project,local]`；`settings.hooks` 只有 PreCompact／PostCompact／SessionStart 三個（compact_hook）。**範本不帶任何擋 Bash／Write 的 hook**（eca-claude/README.md:15）。
- 接法（`L/agentlib/cli_session.py:61-66`）：有登記檔時每次起 CLI 前接上 `aos-mcp --ws <工作區> --stack <stack> [tools_flags…] [--hooks <定義>] <登記檔絕對路徑>`；claude＝寫小格 `mcp.json`、加 `--mcp-config` 與 `--allowedTools mcp__aos`；codex＝`-c mcp_servers.aos.command／args` 加 env（`MCP_ENV` 那幾個 AOS_*，因為 codex 不替 MCP server 帶環境，cli_mcp.py:182）；pi＝每輪寫 `pi-aos-mcp.mjs`（cli_session.py:114）。定義裡 interfaces.json 宣告了 hooks 才加 `--hooks`（cli_session.py:61-62）。aos-mcp 要在 PATH 上，不在＝`CliMissing`（cli_mcp.py:293-294、A/eca/main_turn.py:119）。工具在 claude 裡叫 `mcp__aos__<登記名>`（eca-claude/README.md:7）。
- 「before_tool／after_tool 只對經 aos-mcp 叫的 aos 工具」出處：`A/eca/__init__.py:47`（`before_tool / after_tool run in aos-mcp`）、`A/mcp/hooks.json` description（`the CLI's own tools do not pass here`）、`A/hook/docs/07-限制與還沒做的.md:17`、`eca-claude/README.md:15`（「aos 的 hook 只看得到 aos 自己的工具，看不到 CLI 自己的」）。CLI 自己的 Bash／Write／Edit：**完全不經 aos 的 hook**，要擋只能用 Claude Code 自己的 PreToolUse（README 範例 host_gate；`.claude/settings.json` 或 cli.json `settings`）。
- 子 agent 兩台（cli_mcp.py:293-330、`sub_agents`、`guard_main`）：`tools_sub` 寫了＝蓋掉內建 general-purpose，`disallowedTools mcp__aos`、內嵌另一隻 aos-mcp 接 `tools_sub.json` 叫 `mcp__aos_sub__*`（不帶 `--own`）；其他子 agent 類型仍看得到 `mcp__aos__*`，由 PreToolUse hook（matcher `mcp__aos__.*`，輸入有 `agent_id`＝子 agent）deny。這兩台 aos-mcp 同 ws、同 stack。
- history：eca 的 `history.jsonl` 是 aos 自己對信件的紀錄；**CLI 內的工具呼叫（含 mcp__aos__*）不寫進它**（對話在 CLI 手上；eca turn 靠 CLI transcript 判斷「有沒有叫過工具」給 goal 計數，A/eca/__init__.py:54-55）。aos-mcp 沒有任何寫 history 的程式碼。

## 5. 外部呼叫有沒有記進 agent、有沒有等閒、有沒有鎖

- `aos-tools call`（直接叫）：不記 history；不寫 observed.jsonl；不發任何 hook。（只有登記格 `uses` 會改登記檔。）
- aos-mcp：不記 history／observed；只有可選的 `aos-mcp-logs.jsonl`；hook 照跑（只在有 `--hooks`）。
- agent-fsm 腦叫：記 `observed.jsonl`（act.py:207-216）、結果進 history（act.py:231）。
- 等 agent 閒：proto8 兩條外部路徑**都不等**，也沒有 pause 檢查。fsm 的 act 是 fsm 一格、本來就在 agent 自己的循環裡。
- 鎖：aos-mcp 內只有 `parallel:false` 同名工具排隊與 hook 一次一個；`aos-tools call` 無鎖（`--uses` 倒數走 `use_once` 寫登記檔，無跨行程鎖的說明，未證實）。

## 6. proto8 已知問題／待辦（thinking 與文件）

- 「eca 看不到 CLI 自帶的工具」列為已知限制：`A/hook/docs/07-限制與還沒做的.md:17`。
- 11-24：aos-mcp 原本一次只處理一則，eca main 對下屬 `subagent listen`（600 秒）時，同時叫的別的工具全卡住；已改成每呼叫一執行緒（serve.py 頂部註解）。
- 11-24：hook 同一小格同時寫會撞，所以 hook 加全域鎖（main.py:52）。
- 11-24：`--own` 那份登記檔壞掉時，退回定義那份並 warning（main.py:167-184）。
- 已知不一致：逾時預設 aos-mcp＝60 秒、act.py＝不設上限（main.py:19／act.py:54）；`--enable-logs` 在 aos-mcp 是寫檔、在 daemon／loop 是印 stdout（log規範調查 01-蒐集-proto8.md:59）。
- after_tool 改 content 會連 stderr 尾一起蓋掉（main.py:294-295，僅觀察）。
- proto9 側已草擬（前一輪）：`proto8搬proto9調查-1207/03-fable方案.md:61-67` 的 I4（外面叫、驗 schema、跑 before_tool、帶 AOS_AGENT_SELF、不進 history）與 `04-細化.md:70-71、139-168`（`"id": null`＋`"via":"call"`、不算進 done 的 tools、成敗分不開的洞 58）。那是設計，不是 proto8 事實；proto8 沒有 schema 驗證與 AOS_AGENT_SELF，所以那些是「新增」而非「搬」。

## 7. proto9 `tools call` 要涵蓋（取代 proto8 的）

必留（eca／aos-mcp 搬過去要靠）：
1. 一個「從外面叫 agent 某支工具」的入口，參數 JSON 走 stdin、stdout 是結果、結束碼可判成敗（aos-mcp 的 `isError = code != 0` 靠它）；失敗原因要能拿到（proto8 靠 stderr 最後 2048 bytes 附給外部 agent）。
2. before_tool（可攔、可改 arguments；被攔**不算失敗**，文字＝hook stdout 或預設句）與 after_tool（可改 content；事件帶 code、timed_out）都要跑，且 hook 自己壞掉的處理要定（before＝這次呼叫回錯、不殺櫃台；after＝只 warning）。
3. 事件 JSON 帶 `name`、`id`（外部叫可為 null／字串）、`arguments`、`content`、`code`、`timed_out`。aos-mcp 要把 JSON-RPC id 傳進去（proto8 傳字串）。
4. 逾時與取消：以工具 metainfo `timeout_ms` 為準，到了整群 TERM、2 秒 KILL；aos-mcp 的 `notifications/cancelled` 要有辦法收掉進行中的那次（所以呼叫要可被中斷、要有行程群）。
5. 同時多個呼叫不能互相卡住（11-24 的教訓：listen 等很久不能擋別的）；`parallel:false` 的同名排隊也要有處放。
6. 工具環境：叫方的 `AOS_STACK` 換成 `tools/<名>/` 小格（lazy 不先建）、`AOS_STACK_IN_CALLER`、`AOS_WS`／工作區、登記 env／env_file 疊法。
7. 清單面：`tools ls --json`（description、parameters、metainfo 的 timeout_ms／parallel／side_effect／idempotent／resource）要能被重讀；清單變了 aos-mcp 要能知道（list_changed）。
8. 不經 agent 也能叫的「直接叫」與「過 agent 叫」要分清楚，並寫明外部呼叫進不進 history／observed、等不等閒、被 pause 時怎麼辦（proto8 全是「不進、不等、不管」）。
9. eca：before_tool／after_tool 只管經 aos-mcp 叫的 aos 工具、CLI 自己的 Bash／Write 管不到——這句要原樣寫進 eca 規範。

proto8 專屬、可不搬：
- `aos-tools call` 的 `ARGS_JSON` 第二個 argv 形式、`--uses` 次數倒數、登記檔的 `$override` 疊法、`tooldef_cache.json`、三種工具型別（資料夾／JSON#指標／可執行檔）、`--path-json` 指示詞、`aos-mcp-logs.jsonl`（沒人讀）、`aos-mcp-import／launch`、`--hooks DEF`／`--own FILE` 這種把 hook 定義與登記檔分別當旗標傳的做法（proto9 該改成「叫 agent，agent 自己知道自己的 hook 與 tools」）、`HOOK_TURN` 這個全域鎖（若 hook 小格改成每次獨立目錄就不需要）。
