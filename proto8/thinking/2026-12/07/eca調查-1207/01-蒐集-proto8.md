# eca 補完（I5）蒐集一：proto8 怎麼做 eca

只讀不改，沒跑任何 CLI 或模型。路徑都相對 `/home/guanyu/repo/aos/proto8`。`lib/aos/…` 是 `py/aos/…` 安裝後的逐字副本（行號同），下面一律引 `py/`。
一句話：proto8 的 eca ＝ 「定義資料夾（cli.json）＋ 一個 loop 每圈叫 `aos-eca-turn` ＋ 一個 `aos-eca-screen`」。畫面沒開走 `claude -p`（子行程、stream-json）；畫面開著走 tmux 裡的互動 claude。

## 0. 檔案地圖

| 角色 | 檔 |
|---|---|
| 一輪（信→CLI→history） | `py/aos/apps/eca/main_turn.py`（長說明 1–130 行）、`turn.py`、`handoff.py`、`batch.py`、`midturn.py`、`reseed.py`、`retry.py`、`history.py`、`slash.py`、`screen_slash.py` |
| 畫面 | `py/aos/apps/eca/main_screen.py`（open/close/watch/peek；`bin/aos-eca-screen`） |
| CLI 接線（三身 claude/codex/pi 共用） | `py/aos/agentlib/cli_session.py`（檔頭 1–110 行是總說明，hook／guard 入口）、`cli_cfg.py`、`cli_mcp.py`、`cli_print.py`、`cli_stream.py`、`cli_ask.py`、`cli_screen.py`、`cli_hook.py`、`cli_a2a.py`、`cli_cell.py`、`cli_fault.py`、`cli_pi.py`、`cli_pi_rpc.py`、`pi_aos_screen.mjs` |
| MCP 伺服 | `py/aos/apps/mcp/main.py`、`serve.py`（`bin/aos-mcp`）；外部 MCP：`py/aos/mcp_server_file.py`、`bin/aos-mcp-launch` |
| 範本 | `templates/agents/eca-claude`、`eca-claude-alt`（只差 `.env`＋README，第二帳號）、`eca-pi`、`templates/starts/start-eca`、`templates/docs/01-eca-claude.md`、`03-eca-pi.md` |
| 知識／文件 | `knowledge/aos/cli/eca.md`、`knowledge/aos/cli/mcp.md`、`knowledge/aos/eca_reading.md` |
| 測試 | `py/tests/apps/eca/*`（含 fake_claude、fake_claude_stream、fake_claude_api、fake_codex、fake_pi） |

## 1. 定義資料夾與命令列怎麼組

eca-claude 資料夾（`templates/agents/eca-claude/`）：`_entry`（`["aos-loop","loop.json"]`）、`loop.json`、`cli.json`、`llm.json`、`system.txt`、`tools.json`、`tools_sub.json`、`hookeds.json`、`interfaces.json`、`compact_hook`（python，Claude Code 的 PreCompact/PostCompact/SessionStart hook）、`screen/`（`_entry`＝`["aos-eca-screen","--eca",".."]`）、`_metainfo.json`、README。

- `cli.json`（`templates/agents/eca-claude/cli.json`）：`kind`（claude｜codex｜pi，`py/aos/agentlib/cli_cfg.py:55`）、`flags`、`print_flags`（只非互動）、`tools_flags`、`claude_mcp`、`tools`／`tools_sub`、`mcp_servers`、`settings`（物件或 JSON 檔路徑，只 claude）、`timeout_ms`（0＝不限時）、`live_mail`、`live_mail_cap`、`screen_close_after_s`（預設 600）、`reseed_bytes`（預設 48000）、`a2a`（false 關收件口）。沒認的鍵（例 `prompt`）直接不看（`cli_session.py` 檔頭「開場白不歸這層」）。
- 範本 claude 旗標：`--tools Read,Write,Edit,Glob,Grep,Bash,Agent,Skill --permission-mode dontAsk --allowedTools Read,Glob,Grep,Write,Edit,Bash --strict-mcp-config --no-chrome --setting-sources project,local`；`settings` 內放三個 compact hook、`skillOverrides`（關一堆 anthropic-skills）、`enabledPlugins`（全 false）、`"tui":"fullscreen"`。
- aos 自己加、flags 不准再寫（寫了＝`CfgBad`，在認領信之前就停，信留 queue）：claude＝`-p --print --output-format --session-id --resume -r --continue -c --settings`；codex＝`--skip-git-repo-check --json -o --output-last-message`；pi＝`--mode -p --print --session --session-id --session-dir --no-session --fork --continue -c --resume -r --approve -a --no-approve -na`（`cli_cfg.py:17-21`）。理由（`cli_cfg.py:11-16` 註解）：`--settings` 在命令列上只有最後一個算數（11-13 實測），所以定義的 settings 由 aos 併進它那一個（`cli_mcp.py:235 settings_argv`：hooks 每個事件的表接在一起、定義的在前）。
- 非互動命令列（`py/aos/agentlib/cli_print.py:148-190 print_claude`）：
  `claude -p --output-format stream-json --verbose` ＋ `flags` ＋ `print_flags` ＋〔live_mail 時 `--input-format stream-json --replay-user-messages`〕＋ `mcp_argv`（`--mcp-config <cell>/mcp.json --allowedTools mcp__aos,…`、`--agents`）＋ `system_argv` ＋ `--settings {…}` ＋ `--resume <sid>`（新對話 `--session-id <uuid4>`，id 是 aos 自己產、交出去那刻就寫 `session.txt`）。題目走 stdin，不是 argv。
- 模型／思考：`llm.json`（定義）疊 `$AOS_STACK/llm.json`（副本，`aos-agent llm set` 寫）：`model`→flags 的 `--model`（有就換值、沒有加尾，`cli_cfg.py:146 put_flag`）；`reasoning_effort`→claude `--effort`（low/medium/high/xhigh/max）、pi `--thinking`（off…max），不認得的值＝`CfgBad`，不做名字對照，codex 寫了＝`CfgBad`（`cli_cfg.py:164-185`，理由：兩支 CLI 遇到不認得的值只印一行 warning 照預設跑，所以由 aos 先擋）。每圈（每題）重讀＝下一題生效；開著的畫面要關掉重開。範本 llm.json＝`{"model":"opus","reasoning_effort":"high"}`。
- system prompt：`interfaces.json` 宣告 `system`＝stack 那份優先、否則定義那份（`system.txt`）；claude 用 `--append-system-prompt-file` ＋ **一律 `--system-prompt-snapshot off`**（claude 預設把第一輪 system 記下 --resume 時照舊送，off 才每輪重讀，代價：claude 動態段落變了快取失效；`cli_cfg.py:202-222`）。codex＝`-c developer_instructions=<TOML 字串>`，pi＝`--append-system-prompt FILE`。是「附加」不是取代。
- 範本 system.txt 只有 4 行：告訴它被 aos 餵信、對話存 history.jsonl、去 `$AOS_HOME/knowledge` 查規矩、沒開畫面且 live_mail 關時「不要結束一輪來等東西，同一輪用前景指令等」。
- 對話接續／session id：小格 `session.txt`＋`.session_home`（記 session、ws、帳號資料夾、machine）。非這台（換機、搬位置、換帳號、claude 再比 ws）＝刪兩檔、開新對話、題目前接 reseed 紀錄（`cli_session.py` 檔頭「換台」段、`apps/eca/reseed.py`）。
- history 被外部改過（sha256 ≠ `.history_sum`）＝下一輪開新對話並帶改過的紀錄（`main_turn.py` ⑩、`history.py`）。因 CLI 對話在 claude 那邊 aos 改不到。

## 2. 啟動與接上

- 只用 tmux（screen 一詞是 aos 的「畫面」介面，不是 GNU screen）。需 tmux ≥ 3.2（`knowledge/aos/cli/eca.md` 最末段）。`Cell.tmux()` 一律 `tmux -S <socket> …`（`cli_cell.py:124-128`）。
- 一個 agent 一個「小格」`$AOS_STACK/<kind>/`（claude／codex／pi）。tmux session 名固定 `cli`（`cli_base.py:8 TMUX_SESSION`）。socket 不在小格（/mnt/c 上 AF_UNIX bind 不了）：`${XDG_RUNTIME_DIR:-/tmp}/aos-tty-<uid>/<小格 realpath sha256 前 16 hex>.sock`，資料夾 0700、非自己的不連（`cli_cell.py:23-84 tty_socket`）。小格搬了＝雜湊變＝當作畫面沒開。
- 開畫面（`cli_screen.py:49 _start`）：先暫時換上 loop 記在 `env.json` 的 AOS_CLOCK／AOS_KERNEL… 環境（人開的殼可能不一致；`cli_mcp.py:214 screen_env`）→ 寫 `tmux.conf`（`set -g prefix None`、`C-]`／`C-\` detach、`escape-time 0`、狀態列提示；pi 另加 `extended-keys on`）→ `tmux -f tmux.conf new-session -d -s cli -x 160 -y 45 -c <ws> -- <claude …>` → 等畫面穩定：capture-pane 有字、連續 3 秒不變、不含「Resuming session」，上限 30 秒（`cli_screen.py:107-115`；10-24 實測 codex 的 Resuming 會停 2 秒以上，故門檻 3 秒）。
- 畫面的 claude 命令列：`claude <flags> <mcp_argv> <system_argv> --settings {hooks: SessionStart/UserPromptSubmit/Stop → "python3 cli_session.py hook claude <cell> a2a"、crossSessionInbound:accept、guard PreToolUse} [--resume sid]`；沒有 `-p`，所以 `print_flags` 不帶。有金鑰／憑證要給外部 MCP 時前面接 `mcp_server_file.py --exec <spec> --`，值只進 CLI 行程。
- 掛上／關：`aos-agent open [--detach]`、`close`、`watch`、`peek` ＝ `aos-eca-screen --eca <def> <動作>`（`main_screen.py`）；open 沒開就開、有 session.txt 就 `--resume` 叫回；Ctrl-]／Ctrl-\ 離開、畫面留著；`/exit` 在畫面內結束。`close`＝`tmux kill-server`＋刪殘留 socket，對話留著；答題中 close＝`SessionBad`（`cli_cell.py:155`）。
- 延遲關畫面：hookeds 的 `screen_linger_start`（after_start）／`screen_linger_stop`（after_stop）；stop 後排程於 `screen_close_after_s`（預設 600）才關，start 取消；令存 `<stack>/<kind>/screen_close.json`；SIGKILL 沒有 after_stop＝無後備（`knowledge/aos/cli/eca.md`「Delayed screen closure」）。
- 未信任資料夾：claude 停在「Is this a project you trust?」選單時貼字會選到預設 `No, exit` 而離開；aos 先 capture-pane 看最後 30 行有 trust 且有 `no, exit`／`yes … trust` 選項＝`TrustMissing`，不貼不投（`cli_ask.py:14-33`）。
- watch：`aos-eca-screen watch` 跟 `live.jsonl` 直到一個回答結束或 daemon 表上那隻不再 running（`main_screen.py`；`test_kernel_watch.py`＝經 kernel 重問表檔、缺欄容錯、空表退出、五秒節流）。

## 3. 輸入：訊息怎麼進 CLI

三條路（`cli_ask.py:143 ask` 挑）：

1. 畫面沒開：stdin 一次給整批（批內各信用 `"\n\n"` 接成一段，`batch.py SEP`）給 `claude -p`。live_mail 開＝stdin 用 stream-json 先不關，等回答時又來的信一封一行 `{"type":"user","message":{…}}` 寫進去（`cli_stream.py`，CAP 預設最多 5 封／起行程後 300 秒內；附 `LIVE_HINT` 叫它長指令丟背景）。
2. 畫面開著、claude：**不貼字**，往 Claude Code 的「跨 session 收件口」Unix socket 寫（`cli_a2a.py`）：socket 路徑由 SessionStart hook 從環境變數 `CLAUDE_CODE_MESSAGING_SOCKET` 抄進小格 `a2a.json`；一封信一行 JSON，內容是信封
   `<cross-session-message from="aos-<12hex>" from-name="<寄件人或 aos通知中心>">\n內文\n(delivered by aos, not by a Claude session: answer in your normal reply, do not use SendMessage for it)\n</cross-session-message>`（`cli_a2a.py:48-63`）。`--settings` 併進 `crossSessionInbound: accept`。信封是 Claude Code 沒寫進文件的內部字樣；socket 不回話（連上、寫完、對方不回，2.1.323 實測）。回執靠 UserPromptSubmit hook 看到 `from="aos-<id>"` 就記一行到 `a2a_acks.jsonl`。投不出去＝warning＋退回貼字；投了、CLI 閒著 30 秒沒回執（`ACK_GRACE_S`）＝記 `a2a.json {"off":…}`，這個畫面之後都貼字。不看 on_busy，有人接著或正在跑都照投。寄件人 name 驗：非空、一行、≤64 字、沒有 `"<>&` 與控制字元，不合＝`aos通知中心`；內文裡的結尾標籤拆開。pi 版：不包信封，寫 `<cell>/pi_inbox/*.json` 由 `pi_aos_screen.mjs` 每 0.5 秒收。
3. 畫面開著、退回貼字（codex、a2a 關／失敗）：`tmux load-buffer -b aos -`（stdin 給 prompt）→ `paste-buffer -p -d -b aos`（`-p`＝程式要就包 bracketed paste，多行不會半路送出，免跳脫）→ `sleep 0.3` → `send-keys Enter`（`cli_ask.py:121-127`）。on_busy=yield 時：有人 attach（`list-clients` 非空）或 `busy.txt` 在＝`SessionBad` 退讓；answer＝等 busy.txt 消失再貼。
- 打字送 slash：`type_line`（`cli_ask.py:136`）＝`send-keys -l <文字>`（-l 字面，不解鍵名）→ `sleep 0.5`（11-12 實測 slash 選單要一下才跟上，太快 Enter 被吃）→ `Enter`。
- slash 指令分流（`py/aos/apps/eca/slash.py:240 slash_turn`；信的內容去頭尾空白後剛好是 `/clear /compact /status /usage /exit /context`，或以 `/goal` 開頭）：**slash 一定自己一批**（前面有好信先答前面，`turn.py` `is_alone`）。
  - `/status`：aos 自己答（kind、model、reasoning_effort、session id、畫面開關、history 則數、transcript 路徑、CLI 最後記的 goal；`slash.py:135`）。
  - `/usage`：claude＝另起 `claude -p --output-format json --no-session-persistence`，stdin 給 `/usage`，原樣回（`slash.py:146-171`）；codex／pi＝回一句沒有。
  - `/compact [指示]`：畫面開＝`type_line` 打進畫面，等 hook 換掉 history，上限 `SCREEN_WAIT=120` 秒（實測 4～25 秒）；沒畫面＝`claude -p --resume <同 id>` 交 `/compact`（claude -p 認得、result 空、num_turns 0），之後從 transcript 撈 `isCompactSummary` 換 history。codex exec 不認＝刪 session.txt 下輪開新 thread 帶紀錄；pi＝另起 `pi --mode rpc` 送 `compact`。
  - `/clear`：history 原文搬 `history_removed.jsonl`，刪 session.txt，下一輪開新對話；畫面開著＝打進畫面，靠 SessionStart(source=clear) hook 跟上。
  - `/context`：只准在 claude 畫面（`screen_slash.py:10 SCREEN_ONLY`），白名單、不把信文字或參數打進去；先確認 `#{pane_current_command}` 不是 shell、輸入框空（見 §6），打字後每 0.5 秒 capture-pane（`-p -J -S -300`）至多 8 秒，輸出穩定才抄，過濾金鑰（sk-、ghp_、Bearer、KEY=…、AWS、PRIVATE KEY 整段不抄）、截 3800 字。
  - `/goal …`：CLI 自己的 goal，與 aos 的 `goal.json` 互不同步；畫面開＝打進去；沒開 claude 照一般 `--resume` 交；codex 沒畫面請人開。codex 已有 goal 再 `/goal 新` 會跳 "Replace goal?" 選單，aos 打進後最多等 5 秒，認得游標在「1. Replace current goal」才按 Enter，否則不按（`slash.py:41-72`、`test_goal_replace.py` 用真畫面截取）。
  - `/exit`：畫面開著且沒人接著就關。
- 輸入框保護：claude 輸入框有人打字或看不出來＝不打、信留 `cur/` 下一輪再試，**絕不 C-u 清**（會吃人的字）；判法：capture-pane `-e` 後取最後兩條全寬 `─` 之間、第一行以 `❯` 開頭，只剩 dim（SGR 2）placeholder 算空（`screen_slash.py:30-90 input_state`，針對 2.1.325 畫面；已知限制：檢查到打字之間按下的鍵仍可能黏上去）。
- 人在畫面上自己打的話不進 aos history（沒經 queue）。

## 4. 輸出：怎麼讀回答、怎麼知道一輪結束

- **畫面沒開（claude -p）**：stdout 是 stream-json，逐行寫進小格 `live.jsonl`（只接不重寫，`aos-agent watch` 看它），回答＝**第一個** `type=result` 且 `cli_fault.turn_result` 認的事件的 `result` 字串（`cli_print.py:47-125, 148-200`）。
  - `turn_result` 跳過 `origin.kind=="task-notification"` 的 result（`--resume` 時 CLI 先吐的背景任務通知輪，12-04 bug：沒跳過會把空回答當答案），但**不**跳過 num_turns 0＋result "" 的（`/compact` 正常就是那樣）（`cli_fault.py:15-36`）。
  - 讀到第一個 result 就算答完、不等 EOF（claude -p 開了背景任務會等它做完才退、還多開一輪寫同一段對話，11-24 bgmail 實測）：result 後 `RESULT_GRACE_S=3` 秒內自己退了＝照常，還沒退＝`stop_group` 整群收（行程用 `start_new_session` 起、`PR_SET_PDEATHSIG=SIGTERM` 防孤兒，`cli_proc.py`），結束碼當 0。
  - live_mail 版：回答＝每個 result 加上「中途信被取走後、下次用工具之前」模型說的那句（不在 result 裡，`cli_stream.py answer_text`）；看過 result、無背景任務、stdout 30 秒沒動靜（`STALL`）才關 stdin。
- **畫面開著**：互動 claude 不寫 live.jsonl。靠 Claude Code **Stop hook**：`hook_main`（`cli_hook.py:257`）收 stdin JSON，回答＝`last_assistant_message`，沒有則從 `transcript_path` 讀最後一則 assistant 的 text；追加一行 `{"answered_at","text"}` 到 `turns.jsonl`，刪 `busy.txt`。**busy/idle 偵測＝檔案旗標**：UserPromptSubmit hook 寫 `busy.txt`，Stop hook 刪它；不 scrape 畫面判斷忙閒。ask 端：貼字路徑＝數 `turns.jsonl` 行數多一行就是答了；a2a 路徑＝等所有回執 id 到齊，再收「第一個回執之後講完的各輪」用空行接（`cli_ask.py:37-84`，因 CLI 忙時信要等手上那步工具做完才讀到，回答是正在跑那輪的）。等不到＝`ReplyMissing`（"may be stuck on a permission or trust prompt; attach to look"）。
- hook 本身：任何問題吞掉、退 0（"hook 不准讓 CLI 出錯"）。
- **reply_match（回答配對）**：history 的 user 列帶 `"aos":{"letter":<信名>}`，最終回答列帶 `"aos":{"answer_to":[信名…]}`（含該輪中途加投的信）；`$AOS_STACK/letters.json` 記 `pending`（已交出未答）與 `dropped`（bad/blocked/failed）。寄件人 name 不進 history（`handoff.py`、`test_reply_match.py`、`test_letter_name.py`）。
- **長輪**：`timeout_ms` 預設不寫＝0＝不限時（11-15 改，之前 600 秒）；一輪 CLI 在跑、小格的 `live.jsonl/turns.jsonl/busy.txt/transcripts` 檔滿 10 分鐘沒變＝寫 `$AOS_STACK/quiet.json` 只做標記（黃燈），不殺不冷卻（`handoff.py ask`、`py/aos/agentlib/quiet.py`、`test_long_turn.py`）。
- **重試／失敗**（claude 才分暫時／永久；codex、pi 照舊一律永久，pi 退 0 但 stopReason error/aborted 也算 `CliFailed`）：
  - `cli_fault.classify_claude`（`cli_fault.py:77-109`）：timed_out、`error_max_turns`、`error_max_budget_usd`、4xx（除 408/409/429）、`api_error_type` 屬 invalid_request/authentication/permission/not_found/request_too_large/billing＝永久；429/408/409/5xx、`rate_limit_error overloaded_error api_error timeout_error`、`api_error=="connection_failed"`、stream 有 `system api_retry` ＝暫時；其餘 `error_*` 與認不出的一律永久。
  - 暫時錯：信記進 `retry.json`（欠帳）、冷卻後以 `[aos] retry …` 續做同一段對話；連 10 次（`retry.MAX_FAILURES`）當永久；`test_retry.py`、`test_retry_file.py`。
  - 冷卻 `cooldown.json`：`STEPS_S=(30,60,120,240,480,900,1800)` 秒，第 n 次失敗等第 n 格，之後固定最後一格；冷卻中那輪一封信都不認領（退 0），到期那輪「只拿最舊一封試」。成功一次＝歸零。永久錯＝退 1 停下（`py/aos/agentlib/cooldown.py:25-47`）。
  - 「交出去就算完成」：題目交給 CLI 的那一刻（`handed` 回呼）才把 user 接進 history、`aos-post done` 收信；之後 CLI 中途掛掉＝信已收、不自動重答（使用者 11-03「中途掛掉就是邊緣狀況」）。交出去之前的錯（CliMissing、ToolsMissing、TrustMissing…）＝信留 `cur/`，修好重跑。`--on-busy yield`（預設）遇到有人佔著畫面＝這輪退讓退 0，下圈再試。
  - 失敗訊息 `die` 帶 `info`（`cli_print.py:_fail`）給 `brain_failed` hook：`{name, reason, code, retry, attempt, dropped, wait_s, status, cause}`（`handoff.py:_claude_failed`）。

## 5. 工具：aos 工具怎麼給 CLI、CLI 自己的工具怎麼管

- aos 工具＝**aos-mcp**（`bin/aos-mcp` → `py/aos/apps/mcp/main.py`，380 行＋`serve.py` 100 行）：stdio JSON-RPC，只做 `initialize`（宣告 `tools.listChanged`）、`ping`、`tools/list`、`tools/call`、`notifications/cancelled`；沒有 progress／resources／prompts／HTTP（`main.py:27`）。
  - tools/list：每次重讀登記檔（`aos-tools` 的 tools.json，可 `$override` 疊接），每個工具 `{name, description, inputSchema=td.parameters}`（`main.py:202-203`）。
  - tools/call：跑 `aos-tools --file REGISTRY call NAME`，arguments 進 stdin、stdout 整段回；非 0 退出＝`isError:true`，另附工具 stderr 最後 2048 bytes（`[aos] tool: NAME stderr (last 2048 bytes at most):`）；退非 0 且 stdout 空＝`CommandFailed`；逾時＝工具 `_metainfo.timeout_ms`，否則 `--timeout-s`（預設 60，0＝不限）；逾時整個 process group 先 TERM、2 秒後 KILL。每個 call 一條執行緒，回覆照 id；`_metainfo "parallel":false` 的同名排隊；hook 一次一個；`notifications/cancelled` 殺該 call 的行程群。每次 call 後清單變了（`self_tools add`）就送 `notifications/tools/list_changed`，同一輪就叫得到新工具（11-10 tools-def）。（`knowledge/aos/cli/mcp.md`）
  - 帶參：`--ws <工作區> --stack <stack> [--hooks <定義>] [--own <stack 的 tools.json>] [tools_flags…] <登記檔>`（`cli_mcp.py:334 _aos_server_args`）。claude＝每次起前重寫小格 `mcp.json`（`{"mcpServers":{"aos":{command:"aos-mcp",args,…}}}`）＋`--mcp-config` ＋ `--allowedTools mcp__aos`（`cli_mcp.py:262 mcp_argv`）。codex＝`-c mcp_servers.aos.command/args/env`，並因 codex 不替 MCP server 帶環境，明寫 `MCP_ENV`（AOS_HOME、AOS_DAEMON、AOS_CLOCK…）與 `default_tools_approval_mode="approve"`（只 aos 這台免核准）。pi＝沒有旗標，每輪寫 `pi-aos-mcp.mjs` 一行 `pi.registerMcpServer("aos", …)` 用 `-e` 帶進去，工具名 `mcp__aos__NAME`。
  - 工具集：範本 tools.json 疊 packs gadgets/self/mailbox/json/index，去掉 do_task、self_llm、self_system、self_history、self_ctl。
- **tools_sub**（`cli_cfg.py:sub_registry`、`cli_mcp.py:302 sub_agents`）：claude 的 Agent 工具叫出的子 agent 預設繼承主對話全部 MCP 工具。寫了 `tools_sub`＝加 `--agents` 蓋掉內建 `general-purpose`：`disallowedTools:["mcp__aos"]`、`mcpServers:[{"aos_sub":{command:"aos-mcp",args:[…tools_sub 登記檔]}}]`，只有它連得到；`--allowedTools` 加 `mcp__aos_sub`。範本 tools_sub＝唯讀六組（gadgets、json、index，去掉 do_task 與 json 寫入類），description／prompt 是寫死的英文（`SUB_DESCRIPTION`、`SUB_PROMPT`）。flags 自己寫 `--agents` 又寫 tools_sub＝`CfgBad`；codex 寫 tools_sub＝`CfgBad`。
- **Task/Agent 工具沒被封**：範本 `--tools` 含 `Agent,Skill`，是「重定向」不是「封鎖」：general-purpose 被換成唯讀集合。其他類型的子 agent（Explore、Plan、外掛、使用者自訂）仍看得到 `mcp__aos__*`，由 **guard PreToolUse hook**（`guard_hooks`，matcher `mcp__aos__.*`，指令 `python3 cli_session.py guard`；`guard_main` `cli_mcp.py:322`）擋：hook JSON 有 `agent_id`＝子 agent 叫的＝`permissionDecision:"deny"`（理由 `GUARD_REASON`）；輸入讀不懂也 deny（寧錯殺）。兩條路（-p 與畫面）都帶。需 `tools_sub` 與主 registry 同在才加。
- **CLI 自帶工具（Bash/Write/Edit）**：範本用 `--permission-mode dontAsk` ＋ `--allowedTools`＝沒人確認（`--setting-sources project,local` 排除 user 設定，所以 ~/.claude 的 hook 不跑，工作區 `.claude/settings.json` 照讀）。要擋 Bash：在 cli.json `settings` 掛 `PreToolUse` matcher `Bash`，`$AOS_CLI_DEF` 找定義裡的 gate 腳本；stdin JSON 的 `tool_input.command`；printed `permissionDecision` deny／ask：**ask 在畫面開著跳確認框，`-p` 時算 deny**；`permissions.ask` 沒框只拒（`knowledge/aos/cli/eca.md`「Guarding the CLI's own tools」）。範本**沒有**這種 hook。未涵蓋：人在畫面用 `!` 打的、codex。
- **before_tool／after_tool 只對 aos 工具**（經 aos-mcp 才發，`py/aos/apps/mcp/hooks.json`，定義 interfaces.json 宣告 hookeds 才帶 `--hooks`）：before_tool（可改 arguments、退 10 攔下＝工具不跑，結果文字＝hook stdout，空則 `[aos] hook: tool NAME blocked by hook HOOK.`，不算 isError）；after_tool（payload 加 content、code〔逾時 null〕、timed_out，可改 content；被攔的不發）；hook 本身失敗（HookFailed）＝這次 call 回 isError、櫃台不死。CLI 自帶工具完全不經過。
- **外部 MCP**：`cli.json mcp_servers:["mcp/site.json"]`（server 檔一檔一台，http：url、bearer_token_env、env_file、ca_file；stdio：command、args、env、env_file 經 `aos-mcp-launch`）；claude 的 token 走 `headersHelper`（`mcp_server_file.py --headers`）不進 CLI 環境（Bash 看不到）；codex 只進 codex 行程環境並自動補 `shell_environment_policy.exclude`；`ca_file`＝`NODE_EXTRA_CA_CERTS`／`SSL_CERT_FILE`／`CODEX_CA_CERTIFICATE`。壞的 server 檔、stdio 指令找不到（起 CLI 前 `stdio_ready` 先檢）＝warning 跳過，其餘照接；claude -p 讀 init 事件，列的 server 非 connected＝warning（`warn_unconnected`）。`only`／`except` 轉 allowedTools／disallowedTools。pi 寫 mcp_servers＝`CfgBad`。
- **claude_mcp**（11-24）：範本帶 `--strict-mcp-config`，所以使用者自己 `claude mcp add` 的 server 要由 aos 抄進小格 mcp.json：讀 `$CLAUDE_CONFIG_DIR|~/.claude.json`，`user`（最外層 mcpServers）、`local`（`projects[cwd]`，cwd 必須完全等於工作區）、`project`（ws 的 `.mcp.json`，且人已在 claude 核准過）；優先 local＞project＞user；名字 `aos`、`aos_sub` 或已被 mcp_servers 用的跳過；mcp.json 因可能帶金鑰 chmod 0600（`cli_mcp.py:59-119`）。
- **claude 的 aos 專屬 hooks**（互動畫面）：SessionStart／UserPromptSubmit／Stop＝都指同一個 `cli_session.py hook claude <cell> a2a`；SessionStart 還分 `source`：`startup`（等第一輪才記 id）、`clear`（清 history）、`compact`（換 history 為摘要）、其他（resume 等）跟 id。

## 6. peek（status／usage）

`aos-agent peek -t NAME /status|/usage` → `aos-eca-screen peek`（`main_screen.py:313 cmd_peek`）：不經 queue、不寫 history、不拿小格 lock、不打字進畫面，所以 agent 在答題時也能回（使用者 11-16「全景頁的 /usage、/status 在 agent 忙的時候也直接回」）。實作＝直接呼叫 `slash_status`（讀小格檔）與 `slash_usage`（**另起一個獨立的 `claude -p --no-session-persistence` 問 `/usage`**，不碰這隻對話；不是 scrape 畫面）。其他指令＝`ArgumentsBad`。`/context` 不在 peek：必須走 queue 打進畫面（`screen_slash.py`，見 §3），因為不能打進正在答題的畫面。
context 用量（給 `context_wrap` hook）：`py/aos/agentlib/context_use.py`——畫面開著時互動 claude 不寫 live.jsonl，所以讀 claude 自己的 transcript（`<cell>/transcripts/claude-<sid>.jsonl`＝symlink 到 `~/.claude/projects/*/<sid>.jsonl`）：最後一則主對話（isSidechain 非 true）、stop_reason 非 tool_use 的 assistant 的 `usage.input_tokens+cache_read+cache_creation`；視窗 transcript 沒有，取 hook 的 `config.window`，否則 live.jsonl 舊 result 的 `modelUsage.<model>.contextWindow`，都沒有＝None 不觸發；壓過（`compact_boundary`）前面的不算；剛壓完到下一個回答前沒讀數。pi：`message_end.usage`，視窗必設 config.window。codex 無讀法。

## 7. compact、history、goal、switch、pi、codex

- **compact_wrap**：aos 層通用的 `py/tools/agent/context_wrap`（hookeds `context_wrap`，`on_clock every_ms 5000`，`config.percent 35`）：超過門檻先寄一封「收尾」信給 agent，再寄**單獨一批**的 `/compact`（不重複寄；`test_compact_wrap.py`）。收到 `/compact 指示` 時 claude 原樣拿到指示、codex 忽略指示。
- **compact_hook**（`templates/agents/eca-claude/compact_hook`，Claude Code 自己的 hook）：`pre`＝PreCompact：發 aos 的 `before_compact`（欄位 trigger manual|auto、asked、instructions〔起始＝內建 PRE 摘要指示：留任務、待辦、檔案路徑、欠信〕、restore）；hook 可改 instructions、給 restore（壓完接回）、退 10 攔下＝本支退 2、Claude 不壓；stdout 就是摘要指示。`post`＝PostCompact：只發 `after_compact`（summary），告知用。`start`＝SessionStart(matcher compact)：印提醒「剛壓過，先重讀交接筆記」，附 `handoff.md`（最多 8000 字，只留尾）、`compact_restore.txt`（印完刪）、`notes_path` 指的路徑；subagent（`AOS_PARENT_STACK` 非空）另加一句。補回字放 before_compact 而非 after：實測 SessionStart(compact) 比 PostCompact 早跑。一律不擋 Claude（錯＝stderr warning、退 0）。自動壓縮（不經 aos）也會跑到它。
- **history 的意思**：`$AOS_STACK/history.jsonl`＝aos 這側紀錄：`{role:user,content}`（每封信）與 `{role:assistant,content}`（每輪最終回答），**不含**工具來回（那在 CLI 自己的 transcript，aos 的 history 看不到）。用途：reseed（開新對話時帶上，上限 `reseed_bytes` 48000、畫面路徑 min(它,8000)；單則超 6000 bytes 留頭 4000＋尾 2000）、`aos-agent history` 編輯。`/clear` 清它、`/compact` 把它換成一則 `[aos] summary: lines 1-N, N messages. <摘要>`；被換掉的原文先寫 `history_removed.jsonl`（`cli_hook.py:replace_history`，先寫 removed 再原子換，N-05）。`test_history_edit.py`：between turns 或 during a turn 改 history ＝下一輪開新對話帶改過的紀錄；一輪中途被改（腦叫 self_history）記 edited，下一輪照樣開新。codex 的 /compact 無摘要文字，history 變成它留下的 user/assistant（從 `replacement_history` 撈，略過 `<environment_context>` 之類 `<小寫標籤>` 開頭的）。
- **goal on eca**（`main_turn.py` ⑬、`goal_state.py`、`test_goal.py`）：queue 空、history 最後一則是 assistant（或 history 還空）、`goal.json` active＝這輪題目換成 `[aos] goal: …`（不走 queue、不觸發 before/after_queue）；交出去那刻計數加一，到上限＝limit 那則、改 paused；進展判斷：看 CLI 自己 transcript 新長出來的部分有沒有 goal 以外的 tool_use（claude）／function_call（codex）有＝歸零；找不到 transcript＝不歸零（程式註解標「未經真 CLI 驗證」）。與 CLI 自己的 `/goal` 完全分開。
- **switch**：`test_switch.py` 不是切模型，是「切機器」：換台／搬位置／換帳號資料夾＝開新對話＋reseed 紀錄、不掉信；以及失敗冷卻。切模型＝改 llm.json `model`，下一題 `--model` 換，**同一個 session id 續**（claude --resume 接得上；aos 沒特別處理）；畫面開著要關掉重開。`/clear`／`/resume` 在畫面打：CLI 為主、aos 跟上（`follow_session` 改記 session.txt；`/clear` 另清 history）。
- **pi 與 claude 的差**（`knowledge/aos/cli/eca.md` pi 段、`cli_pi.py`、`cli_pi_rpc.py`）：非互動＝`pi --mode rpc --no-approve --session-dir <cell>/pi-sessions --session-id <id>`，一則 `prompt` 指令，結束以 `agent_settled` 為準（`agent_end` 不是終點）；中途信一封一個 `steer`；答題中再送 prompt＝失敗；模型錯誤 pi 照樣退 0，最後 assistant 的 `stopReason` 是 `error`／`aborted`＝`CliFailed`；回答＝每則 user 到下一則 user 間最後一則 `stopReason stop` 的 assistant 文字，用空行接；`/compact` 另起 rpc 送 `compact`，stdin 要等 response 才關（先關＝取消）；畫面＝互動 `pi --tui-mode regular` ＋ aos 外掛 `pi_aos_screen.mjs`（session_start／agent_start／agent_settled／session_compact 事件叫 `cli_session.py hook pi`）；無信任權限模型（pi 不問、無沙盒，`--no-approve` 只擋工作區 `.pi/`）；`/goal`、`/usage` 回「沒有」；不支援 mcp_servers、claude_mcp、settings、tools_sub、`--agents`；`context_wrap` 預設不掛，需 `config.window`。pi 範本 cli.json 只有 `{"kind":"pi","flags":[],"timeout_ms":0}`，沒有 compact_hook、沒有 tools_sub／settings。
- **codex**：`codex exec [resume <id>] <flags> <mcp -c …> <ext> <system -c> --skip-git-repo-check --json -o <last.txt> -`，回答讀 `-o` 檔、thread id 由 `thread.started` 事件取、成敗都先寫 session.txt；畫面＝`codex … -c notify=<hook 指令>`，hook 吃 `agent-turn-complete`；slash `/clear` 偵測「新 thread 且只有 1 輪＝clear、舊輪數＝resume」；子 agent thread（rollout 第一行有 parent_thread_id）的 notify 不理；`exec` 不認 `/compact`、`/goal`、`/usage`；無 reasoning_effort；external MCP 只接 http（`-c mcp_servers.<名>.url`）與 stdio launcher。proto8 有 fake_codex；範本資料夾沒有 eca-codex（只有 eca-claude/pi）。

## 8. 狀態、失敗模式、已知問題與 sleep 數字

小格（`$AOS_STACK/<kind>/`）檔：`session.txt`、`.session_home`、`.history_sum`、`.compact_seen`、`tmux.conf`、`busy.txt`、`turns.jsonl`、`live.jsonl`、`a2a.json`、`a2a_acks.jsonl`、`mcp.json`、`env.json`、`transcripts/<kind>-<id>.jsonl`（symlink）、`lock`（一次一人：agent 呼叫或 open 畫面，flock）、`tool.txt／ws.txt／stack.txt`（相對路徑，整樹搬遷後 open 叫回）、pi：`pi-sessions/`、`pi_inbox/`、`pi-aos-mcp.mjs`、`pi-aos-screen.mjs`。stack 檔：`history.jsonl`、`history_removed.jsonl`、`letters.json`、`cooldown.json`、`retry.json`、`quiet.json`、`goal.json`、`mailbox_warning.txt`、`context_usage.json`（選）。

報給外界的狀態：`aos-agent ctl status`、`quiet.json`（黃燈）、`cooldown.json` 的 `retry` 欄（listen 據此判斷停了沒）、`letters.json`、`brain_failed` hook payload。錯誤代號：`CfgBad CfgMissing ToolsMissing CliMissing（含 aos-mcp 不在 PATH）CliFailed ReplyMissing SessionBad TrustMissing TmuxMissing CellBad WsMissing StackMissing PromptMissing HookFailed HooksBad ToolsBad ArgumentsBad`。

已知限制／補丁（程式註解中寫明的）：
1. 跨 session 信封是 Claude Code 未寫進文件的字樣；改版症狀＝無回執或名字不顯示，退回貼字（`cli_a2a.py` 檔頭）。
2. 輸入框空不空靠 2.1.325 畫面解析（`❯`、全寬 `─`、dim placeholder），畫面改版會誤判；判不出＝不打（保守）。
3. transcript 路徑規則「把 cwd 非英數字元換成 `-`」標「未經真機驗證」（`cli_cell.py:276`），真機另用 glob `projects/*/<id>.jsonl`。
4. 查檢到打字之間按下的鍵仍可能黏上（已知限制）。
5. `--system-prompt-snapshot off` 副作用：快取失效；live_mail 時若 snapshot 沒關，--resume 新加的 system 送不進（2.1.325 實測）。
6. `--settings` 重複只有最後一個算數；改 cli.json 的 settings 後開著的畫面是否跟上「未驗證」，要關掉重開。
7. 畫面開著時改 llm.json（model、effort）不跟，要重開；`--effort`／`--thinking` 的不認得值 CLI 只印 warning（故 aos 先擋）。
8. 畫面開著、SIGKILL 後沒有 after_stop＝無延遲關閉後備（`eca.md`「No sweeper fallback」）。
9. 12-04 bug：`--resume` 時 CLI 先吐的 task-notification result 被當成回答（空字串）→ `turn_result` 跳過它；只吐了這種 result 就退＝當暫時錯續做（`cause: no_turn_result`）。
10. `claude -p` 的 `/clear` 回新 id 但 `--resume` 的 aos 不記；實測中 `-p` 的 `/goal` 目標只活在那一次 claude -p 裡。
11. 子 agent：general-purpose 以外型別仍看得到主工具，靠 guard hook（hook 缺席或輸入無 agent_id 欄位＝放行；有 agent_id 才擋；讀不懂＝擋）。
12. 範本沒有擋 Bash 的 hook；`!` 打的命令不經 hook。
13. 外部 MCP 起不來 CLI 不說、只是工具不見；aos 僅能在起 CLI 前檢 stdio 指令、-p 時讀 init 事件。

時間數字（sleep／逾時）：貼字 Enter 前 0.3 s（`cli_ask.py:125`）；`type_line` Enter 前 0.5 s（`:139`）；開畫面等穩 3 s、上限 30 s、輪詢 0.25 s；ask 輪詢 0.2 s；`/clear`／`/compact` 等 hook 120 s、輪詢 0.5 s；`/context` 等 8 s（穩定後 ≥1.5 s）；codex goal 確認 ≤5 s；a2a 連線 3 s、等回執 30 s；claude -p 第一個 result 後 3 s 收；live_mail `STALL` 30 s、`CAP` 5 封／300 s；冷卻 30…1800 s；retry 上限 10；quiet 10 分；screen_close_after_s 600；`aos-mcp` 預設逾時 60 s、TERM 後 2 s KILL；hook 逾時（範本）：brain_notify 10 s、screen_linger 4 s、context_wrap 20 s、mail_notify 10 s、compact_hook 60 s；context_wrap 每 5 s。

## 9. proto9 建議：保留／丟／改（建議，供拍板，不是決定）

| proto8 功能 | 建議 | 理由 |
|---|---|---|
| tmux 為唯一畫面載體、固定 session 名、socket 放 XDG_RUNTIME_DIR 以路徑雜湊命名 | 保留；screen（GNU）不做 | 實測過 /mnt/c AF_UNIX 問題；一種載體少一半分支；tmux≥3.2 |
| 畫面沒開＝`claude -p stream-json` 子行程，畫面開＝互動 claude | 保留這兩模式 | 無畫面時最穩（結果 JSON、可 kill 行程群）；有畫面時使用者可介入。代價是兩條碼路徑，要共用 history／session 邏輯 |
| 回答來源：-p 讀 result；畫面讀 Stop hook ＋ transcript；busy＝`busy.txt` 旗標 | 保留 | 不 scrape 畫面判忙閒；hook 靠 CLI 官方事件。要記錄 hook 事件名（SessionStart source、UserPromptSubmit、Stop 的 `last_assistant_message`）當契約 |
| 畫面開著用跨 session socket 收信（無回執＝退回貼字，30 s 判定關閉） | 改（先評估） | 依賴 Claude Code 未文件的內部信封，已設計降級；proto9 可保留成「可選加速」，預設用貼字，並把 a2a 失效 fallback 與回執測試寫成規範 |
| 貼字＝load-buffer＋paste-buffer -p -d＋0.3 s＋Enter；slash＝send-keys -l＋0.5 s＋Enter | 保留 | 簡單、多行安全；sleep 值是實測值，要寫進規範的「已知時序」 |
| 輸入框空檢查（不清、不打斷人） | 保留原則、改實作為可替換 | 原則（不吃人的字）要留；畫面解析綁版本，應抽成 per-CLI 小模組並有「看不出＝不打」預設 |
| trust 選單偵測＝TrustMissing | 保留 | 否則貼字會選 `No, exit` 讓畫面關閉 |
| `--system-prompt-snapshot off` 附加 system | 保留 | 改 system 下輪生效；快取代價要寫明 |
| llm.json `model`/`reasoning_effort` → CLI 旗標，不認得值直接 CfgBad | 保留（對應 proto9 的 llm 規範） | CLI 靜默降級是坑；`--effort` 級別表要跟 CLI 版本走 |
| `AOS_FLAGS` 保留旗標表（寫了就 CfgBad） | 保留 | 避免 --settings 重複被靜默蓋；表隨 CLI 更新 |
| `settings` 鍵併進 `--settings`、`$AOS_CLI_DEF` | 保留 | 定義自帶 hook，不污染工作區；hooks 兩邊都跑 |
| aos-mcp（stdio、僅 tools/list、tools/call、listChanged、isError＋stderr 尾 2048、一 call 一執行緒、cancelled） | 保留、對應 proto9 工具呼叫規範（tools-call 草稿）；要核對 isError 語意與 before/after_tool 是否與 proto9 hook 點同名 | 這是 eca 取得 aos 工具的唯一通道；已打磨過併發與取消 |
| tools_sub＋`--agents` 蓋 general-purpose、`mcp__aos` disallowed、guard PreToolUse（agent_id） | 保留 | 唯一把「子 agent 只能用唯讀工具」做實的辦法；guard 是補其他子 agent 類型的洞 |
| before_tool／after_tool 只管 aos 工具；CLI 自帶工具要用 CLI hook | 改：加一個 proto9 的 `before_shell`（對應已立的 before_shell 草稿）接到 Claude 的 PreToolUse(Bash) | 避免使用者以為 aos hook 擋得到 Bash；用 cli.json `settings` 自動掛 gate 比現在「範本沒有」安全；`!` 與 codex 仍無法覆蓋，要明講 |
| external mcp_servers（http/stdio、headersHelper、env_file、claude_mcp 三範圍） | 保留 http/stdio；claude_mcp 評估 | claude_mcp 解的是 `--strict-mcp-config` 的副作用；若 proto9 不用 strict 可省 |
| `peek /status`、`peek /usage`（獨立 claude -p，不碰對話） | 保留 | 不打擾答題中的 agent；/usage 靠子行程是穩的做法，peek 與 queue 共用同一函式 |
| `/context` 只能打進畫面、白名單、金鑰過濾、截斷 | 保留 | 該指令只存在於互動畫面；過濾必要 |
| slash 單獨成批、`/compact 指示`、`/clear` 同步清 history、`/exit` | 保留 | 與 CLI 為主、aos 跟上的原則一致 |
| compact：`context_wrap`（門檻→收尾信→單獨 /compact）＋ `compact_hook` 三 hook＋`before_compact`/`after_compact` | 保留 | 已有 proto9 的 compact 草稿（usage-compact 線）；context 讀數走 transcript，window 要可設 |
| history.jsonl 只放 user/assistant 文字、改過就開新對話＋reseed、被換掉原文進 history_removed | 改（簡化） | 「改 history 就換對話」是縮水妥協（使用者 11-10 接受）；proto9 若有 session 規範，可改成明示的 reset 而非偵測 sha |
| 交出去就算完成、之後失敗不自動重答；claude 暫時錯才續做（retry.json＋冷卻階梯，上限 10） | 保留語意、簡化檔案 | 避免重複送信；分類表（`classify_claude`）可原樣搬，但 `no_turn_result` 這種 12-04 補丁要連測試一起帶 |
| 逾時預設 0（不限）＋quiet 黃燈 | 保留 | 長輪不該被當失敗 |
| live_mail（-p 的 stdin 保持開、中途信 stream-json 投入）＋ CAP＋LIVE_HINT | 保留成選項，預設關 | 範本預設關；開了有行為差異（背景任務提示） |
| 目標（aos goal.json）on eca | 保留 | 與 CLI 的 /goal 分開；進展判斷靠 transcript，需補真 CLI 驗證 |
| 回答配對（aos.letter / answer_to）＋ letters.json | 保留 | 配信與答覆的唯一依據 |
| screen_linger（stop 後 600 s 才關畫面） | 保留 | 人剛 stop 常想再看；無 SIGKILL 後備要寫明 |
| pi 身（rpc、steer、擴充 .mjs 登記 MCP、pi_aos_screen） | 保留為第二個 CLI 範本；提取「CLI adapter 介面」 | claude／pi／codex 的差異集中在：起指令、回答來源、slash 支援、用量讀法、MCP 註冊；proto9 宜把這五件事定成 adapter 介面 |
| codex 身 | 待定（使用者每日用 claude，pi 次之） | proto8 有碼無範本；若 proto9 不做，把 codex 專用段（notify、rollout、replacement_history）整段不搬 |
| eca-claude-alt（同範本、第二帳號 `.env`） | 改：用 `CLAUDE_CONFIG_DIR` 當參數而非複製範本 | 逐字複製維護成本高 |
| 範本裡的長 `skillOverrides`／`enabledPlugins` 關閉清單 | 改 | 這是使用者環境專屬，應放 `.env`／使用者層設定，不進通用範本 |

## 缺口（我沒查到或不確定）

- `--setting-sources project,local` 對 `--settings` 的 hooks 是否仍載入：從測試與範本推定是（compact_hook 三 hook 靠它），沒有直接證據。
- 版本綁定：本文的畫面解析與信封都以 claude 2.1.322–2.1.330、pi 1.5.2、codex 0.167.x 的實測為準（見各處註解的日期）；proto9 需決定支援版本表。
- 沒讀 `py/aos/agentlib/cli_pi_rpc.py`、`pi_aos_screen.mjs`、`batch.py`、`midturn.py`、`reseed.py` 的內文，只引其檔頭說明。
