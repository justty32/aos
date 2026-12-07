這份檔是 proto8 在「擋 shell 指令」這件事上的前例蒐集（hook 點、shell 工具、guard、使用者原話），給 proto9 擬 `before_shell` 事件時參考；只讀不改。

路徑都相對 `/home/guanyu/repo/aos/proto8`。

## 1. proto8 有哪些 hook 點、哪些能擋、收到什麼

來源：`py/aos/apps/agent_fsm/hooks.json`（agent-fsm）、`py/aos/apps/mcp/hooks.json`、`py/aos/apps/eca/hooks.json`、`py/aos/apps/hook/loop_hooks.json`；規則在程式裡：`py/aos/agentlib/hooks.py:45-53`（POINTS 表）。

| 點 | 能擋 | payload 的 key | 備註 |
|---|---|---|---|
| before_queue | 是（退 10） | event hook stack letter content | 可改 content |
| after_queue | 否 | 同上 | |
| **before_tool** | 是（退 10） | event hook stack **name id arguments** | 可改 arguments；`agent_fsm/hooks.json:74` |
| after_tool | 否 | 加 content code timed_out | 可改 content；被擋的工具不會發 |
| brain_failed / tool_added / on_clock | 否 | 各自 | |
| before_compact | 是 | letters asked instructions … | 規則在 compact.py |
| before_run（loop） | 是（退 10＝跳過這次） | event hook stack | `loop_hooks.json`；只管 loop 本體，與 shell 無關 |

- 全部 proto8 的 hook 點裡，**沒有任何一個專門針對 shell / exec / 指令**。`grep before_shell|pre_exec|before_exec` 在 proto8 本體（排除 archive）零命中；只在 12-07 的 thinking 裡出現（見 §5）。
- 擋法（`py/aos/agentlib/hooks.py:1-20` 檔頭）：handler 退 10＝擋；stdout 一個 JSON 物件＝改欄位；其他非 0／逾時／起不來＝在「可擋的點」上整個事件停下（HookFailed），在其他點只是一行警告。條件過濾 `condition`＝只對這些 tool 名字叫（POINTS 裡 before_tool 的 `field: "name"`）。
- 擋下後（`py/aos/agentlib/agent_hooks.py:114-119` guard_tool）：回 `"blocked"`，理由＝hook 的 stdout，沒有 stdout 就一句預設 `tool X blocked by hook H`；理由當這次工具呼叫的結果回給腦。
- hook 引擎只負責「按名字順序起 handler、回退出碼與 stdout」，意義由發事件的程式定（`py/aos/hook_lists.py:3-6`、`hooks.py:3-6`，引自使用者 11-21「簡化到第四層」）。

## 2. proto8 的 agent 怎麼跑 shell 指令

- 工具 `shell`（改名自 bash；pack：`py/packs/shell.json`，含 `shell`、`run_python`）。本體 `py/tools/base/shell/_entry`：
  - 檔頭 3-4 行：cwd＝工作區（`$AOS_WS`）；「指令碰得到這台機器上這個使用者碰得到的一切（**不是沙盒**）」。
  - 參數只有 `command`、`timeout_s`；逾時預設 30 秒、上限 300，到時整個 process group 先 TERM、2 秒後 KILL（`_entry:48-49`）。
  - 輸出留最後 2000 行或 50KB；最後一行一律 `[exit code N]`；指令非 0 不算工具錯。
  - 本身**沒有 allowlist、沒有 deny pattern、沒有 cwd 圍欄**（`cd` 出去照樣行）。
- eca（外接 claude CLI）身：沒有 shell 工具，Bash 是 CLI 自己的；`templates/eca-claude/cli.json` 的 flags 是 `--permission-mode dontAsk --allowedTools Write,Edit,Bash`（見 `thinking/2026-11/13/ops-agent-six-suggestions/02-第1點-hook看不到CLI工具.md` 表格第 2 列）。
- kits（gather／review 配給包）裁掉 shell（`knowledge/aos/kits.md`；`thinking/2026-12/07/proto8搬proto9調查-1207/01-蒐集-agent-tools.md:100`）——proto8 限制 shell 的主要手段其實是「不給這個工具」，不是「給了再擋」。
- 真正的邊界是 `aos-sandbox`（bwrap）：`knowledge/aos/cli/sandbox.md`，設 `ro`/`rw`/`net`/`commands`/`mem_mb` 等；包整個程式，不是逐條指令判斷。

## 3. guard：proto8 唯一做過的「逐條指令判斷」

`py/tools/agent/guard/`（`_entry`、`guard.py`、`scope.py`、`README.md`），來自 fsm-guard（commit 313ce20ec；README:11 "Derived from fsm-guard"）。掛法：before_tool、一定要有 `condition`（README:53）。

- **README 第 3 行自己寫：「Status: under review. Do not mount this hook to restrict agents yet.」沒接進任何出廠定義或 kit**（也見 `01-蒐集-agent-tools.md:175`）。
- 對 `shell`／`run_python` 的做法（README:13、34、119-121、136-146；`guard.py:515` check_shell）：
  - 設定檔 `shell_deny`＝一串正則，`re.search` 對整行指令；**沒寫 `shell_deny` 鍵＝shell 與 run_python 整個擋掉**（空陣列 `[]`＝什麼都不擋，算一條規則）。
  - 「放鬆檢查」：只有「純唯讀」指令能跳過 shell_deny。純唯讀＝逐字元追蹤引號；只准 `;` `|` `&&` `||` 換行；重導向只准 `2>/dev/null` `>/dev/null` `2>&1`；每個簡單指令的第一個字在固定清單內（cat head tail wc grep rg ls pwd cd echo printf stat jq sort sed … 約 40 個）；rg／sed／sort／printf／uniq 還有各自的參數限制（rg 禁 `--pre`；sed 只准 `sed -n Np` 等）；glob 開頭不能是 `-`。
  - 環境不可信就一律走嚴格檢查：有 `BASH_ENV`、`ENV`、`RIPGREP_CONFIG_PATH`、`BASH_FUNC_*`，或 PATH 有相對／空項。
  - 擋下訊息：stdout 一行 `[aos] guard: blocked: ...`，退 10；設定壞／事件壞＝stderr `guard: error: CODE reason`、退 1（before_tool 的 hook 失敗也停下）。
  - 不認識的工具名一律擋（`guard.KNOWN_TOOLS`）。
- 自己承認的限制（README:155-164）：
  - a「不是安全邊界。沙箱才是寫入邊界；guard 只擋失手」。
  - b「正則看不懂 shell」：引號、大括號展開、變數、行尾續行、`git` 的全域選項、`xargs` 之類借別人跑——檢查文字抓不到；測試只保證這些「不算純唯讀」，不保證「被擋」。「給 `shell` 的 kit 需要沙箱當寫入邊界」。
  - f 如果 shell 工具將來加 `cwd`、`env` 之類參數，guard 要跟著看（只看 `command`）。
  - i 另一支 before_tool hook 在 guard 之後改了 arguments，guard 沒檢查到。
  - 疊層：agent 有 `self_hook` 就能在自己的 stack 副本把 guard 關掉（`null`）；有 `self_tools` 就能加工具繞過（README「Stack overlay」）。
- 歷史：guard 在 review 中被找到繞過方式（README:3 "found ways around some checks"）；`thinking/2026-11/07/tool-evolve/README.md:14`：「te-4（謹慎期能用 Python 繞過指令白名單，現在要補嗎？）：選 A『不補』。」

## 4. 其他相關的擋法

- `py/tools/agent/user_zone_guard/_entry`（測試 `py/tests/test_user_zone_guard.py`）：before_tool handler，看 aos 工具參數裡的**路徑**（遞迴掃所有字串；去 `#/…`、展開 `~`、相對接 `$AOS_WS`、realpath；符號連結也算），落在使用者專區 `~/.aos/user` 且不在 `mailbox/`、工具名不是唯讀（`*_get *_ls … peek_*`）＝退 10 並印一句理由。檔頭自述：「只是紀律加一道，不是保證」，並註明「eca 的 before_tool 只看得到 aos 工具，CLI 自己的 Bash／Write 看不到」。它**不看 shell 指令**。
- `py/tools/agent/kernel_gate/triage`：對 kernel 操作分級（與 shell 無關，略）。
- `py/tools/agent/hook_noop`：空 handler 範例。

## 5. 使用者原話與過去決定

**before_shell 的出處（proto9 這邊，檔在 proto8/thinking）**
- `thinking/2026-12/07/agent介面-1207.md:534-538`（第 38 段；問題是能執行任意指令的工具：甲不限／乙〔推薦〕不限、要擋掛 before_tool 的 -b hook／丙規範禁止）：
  > 乙。之後可以開新版本，做before_shell這種
- 同檔 `:1042`（第 39 段）：
  > before_shell 事件、llm kernel 規範、檢查時准做哪些呼叫、複合領域盟約、比佈局常用詞、依格式自動配檢查程式 <- 逐一派正規流程去擬，擬好一個就弄一個html
- 現行 proto9 條文（同檔 `:123`，v0.1.x）：「能執行任意指令的工具（像run、把kernel exec包成工具），規範不限；要擋就在before_tool掛-b的hook，由它決定放行哪些。」`:118`：「加-b（--blockable）：等它跑完；返回碼非0就不做那件事，hook自己當掉或逾時也算擋。只能掛在before_開頭的事件上。逾時預設60秒，用 -t S 改。」`:124`：擋下時 hook 的 stdout 當理由。

**proto8 時期對「擋 shell」的態度**
- `thinking/2026-11/05/feat-proto/01-self-tools.md:12`：「不加白名單：腦要加 `lib/base/bash` 給自己就加（10-15『濫用：先信任』；真要擋用 Linux 權限或 sandbox，C-64）。」
- `thinking/2026-11/13/gpt-fsm-team/06-試驗紀錄.md:12`（T4）：「檔案工具不擋工作區外；shell 不是沙箱、沒有指令黑白名單 … 擋 `git commit` 沒有現成機制」，列甲乙丙三案（乙＝出廠一支 before_tool「路徑守門」hook；這就是 fsm-guard／guard 的由來）。
- `thinking/2026-11/13/ops-agent-six-suggestions.md:56`（要不要做「橋」，把 CLI 自己的 Bash 接進 aos 的 before_tool；丙案）：後果列了「一隊一天到一天半 … 只對 claude 身有效（codex 沒有對應的接點）、要替 aos 的 hook 新增『問人』這種回答、現有沒設條件的 hook 會變成每次 Bash／讀檔都被叫到；而且跟『eca 的內建工具歸 CLI 自己管』（P-43）方向相反。」`:60`：**裁定：乙**，使用者逐字：「都按照建議」（建議＝甲現在補文件、乙排進施工、丙不做）。
- 同一調查（`02-第1點-hook看不到CLI工具.md`）實測 claude 的 PreToolUse：hook 回 deny＝指令沒跑、模型收到理由；回 **ask**＝畫面開著會跳確認框等人，非互動（`claude -p`）等於拒絕；人自己用 `!` 打的指令 hook 不會被叫；`permissions.ask` 規則在 dontAsk 模式只會直接拒絕。
- `knowledge/aos/rules.md:31`：「aos's limits promise: they guard against mistakes, not against intent … under one Linux user, an agent that can change its own stack, send letters or start subagents can get out. So keep the rules even where nothing stops you.」
- user_zone：`thinking/2026-11/13/user-zone-plan/04-施工與驗收.md` 段 2「守門 hook（eca 身）…只是紀律加一道，不是保證」；使用者 11-13 晚「專區第二階段可以開始了」（引自 `user_zone_guard/_entry:2`）。
- 11-21 hook 簡化：使用者「簡化到第四層」（`py/aos/hook_lists.py:4`、`agentlib/hooks.py:3`）——引擎不定義意義，發事件的程式自己決定；"intercept, async, on_error" 因此拿掉，before_tool 失敗＝整格停下。

## 可以借的做法

1. **退 10＝擋、stdout＝理由、理由回給腦**（`agent_hooks.py:114-119`）：before_shell 直接沿用，理由當這次 shell 呼叫的結果。proto9 現行 -b 規則（非 0 就擋、hook 當掉／逾時也算擋）比 proto8 更保守，可以直接套。
2. **事件 payload 帶「整條指令字串」就夠**：proto8 的 before_tool 只給 `name/id/arguments`，要 handler 自己從 arguments 挖 `command`；專用事件可把 `command`、`cwd`、`timeout`（以及 proto9 打算帶的 agent 根基，第 37 段選甲）直接擺在頂層，handler 不用懂各工具的參數形狀。
3. **`condition` 過濾**：proto8 的 before_tool 有「只對這些工具名叫」；before_shell 若不是每次工具呼叫都起 hook，本身就是這種過濾（多一支 python 起一次 ≈ 幾十毫秒，丙案評估過）。
4. **「放鬆檢查／純唯讀」的分級想法**（guard.py）：先判斷指令是不是「純唯讀、單純」就放行，其他才走嚴格規則；以及「環境不可信（BASH_ENV、相對 PATH…）就一律嚴格」。這些是 review 多輪後留下的具體繞過清單，可當 handler 範例的測試材料。
5. **「沒有規則＝擋」的預設**（guard 沒設 `shell_deny` 就整個擋掉；不認識的工具名擋）：預設保守，要放行得明說。
6. **user_zone_guard 的路徑解析流程**（realpath、`~`、相對接工作區、遞迴掃字串）：若 before_shell 的 handler 要判斷指令碰到哪裡，可借；但對 shell 字串做這件事做不準（見下）。
7. **ask 回答**：claude 的 PreToolUse 實測證明「問人」只在畫面開著時有意義；proto8 丙案因為 aos hook 沒有「問人」這種回答而放棄新增。before_shell 如果也想要「問人」，這是現成的取捨資料（沒人在時 ask＝deny）。
8. **真正的邊界交給 sandbox / Linux 權限**：proto8 全程立場是「hook 只擋失手，不是牆」，before_shell 條文宜照寫這句話，避免被當成安全保證。

**出過什麼問題／被放棄**
- guard 的 shell 部分是 proto8 最費力、最不穩的一塊：正則對整行文字擋，繞過方式一直在出（引號、大括號展開、變數、xargs、`git -c`、經 python 繞過）；最後掛上「under review，不要拿來限制 agent」，沒進任何出廠定義；`te-4` 決定不補 Python 繞過。教訓：before_shell 只該提供「有個點可以擋、給整行字串」，不要在規範裡承諾 handler 能完整判斷 shell 語意。
- 疊層可被關：agent 自己有 `self_hook` 就能把 guard 設成 null；`self_tools` 能加新工具繞開 before_tool。before_shell 若要有意義，要在條文講清楚「誰能改 hook」（proto9 的 `-b` hook 由誰掛、agent 自己能不能掛／拆）。
- before_tool 只看得到「經 aos 叫的工具」，看不到外接 CLI 自己的 Bash（eca 身）；「橋」丙案因為 codex 沒對應接點、要新增 ask、改變既有 hook 涵蓋範圍而被使用者否決（乙）。before_shell 的涵蓋範圍要寫明：只管 agent 自己的 shell／run 類工具，不管外接 CLI 的內建 Bash，也不管人自己打的指令。
- guard 只看 `command`：shell 工具加 `cwd`／`env` 參數時 guard 沒跟上（限制 f）；before_shell 的 payload 若含這些，條文要寫全。
- 另一支 hook 在前面改了 arguments，後面的 guard 檢查到的不是最終內容（限制 i）；proto8 hook 按名字順序、後一支看到前一支改過的結果，before_shell 是否允許「改指令」（proto9 搬家調查 I12 已列 `-r` 改寫參數）會牽涉到這點。
- 指令黑白名單從未真的出廠：`gpt-fsm-team` T4 列了三案但 shell 一直是「不是沙箱、沒有黑白名單」，只靠 kit 不給工具與 aos-sandbox。

## 沒找到

- 沒有任何名為 before_shell／pre_exec／before_run（指 shell）的 hook 點；`before_run` 只在 loop 本體。
- 沒有出廠啟用的指令 allowlist／denylist／危險指令（`rm -rf`）名單；guard 的 `shell_deny` 只是「設定檔給什麼擋什麼」，沒有預設內容（`grep rm -rf` 在 tools/aos/packs 無預設規則）。
- 沒有 shell 工具的 cwd 圍欄（只是起在 `$AOS_WS`，可 `cd` 出去）。
- 使用者對 shell 逐指令黑白名單**沒有**明確拍板過；最接近的是 10-15「濫用：先信任」、te-4 選 A「不補」、與 11-13 對「橋」的「都按照建議」。
- `before_shell` 的 payload 欄位、阻擋語意使用者尚未講過；第 38、39 段只說「之後做 before_shell 這種」並指示「派正規流程去擬、擬好出 html」。
- proto8 的 `docs/`、`knowledge-zh-md` 沒有另外專講 shell 權限的概念頁（只有 `knowledge/aos/rules.md:31`、`cli/sandbox.md`、`kits.md` 與 `docs/tutorial/08-出事時與收尾.md` 零星提到，未逐一讀）。
