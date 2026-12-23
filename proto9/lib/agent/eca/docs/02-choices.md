lib/agent/eca 這夾自己的做法：規範留給實作、我們選的那些。

← [入口](../README.md)｜涵蓋：這夾自己的做法｜上一份 [01-modules](01-modules.md)

## 這夾自己的做法

- **對話 id**：存在 `X/eca/session.json`，一行 `{"cli", "session"}`，先寫 `.session.json.tmp` 再改名；記的是別的 CLI 的就當沒有。claude、pi 的 id 由我們取（uuid），codex 的從它的 `thread.started` 事件讀回來。
- **擋下的字**：畫面開著而 `eca-llm` 這條路不答、eca-a2a 投不進去、或畫面在 CLI 答完前關了，印的英文都含 `ecalib.SCREEN_MARK`（`the eca screen`）；agent 看停下那輪的原因有沒有這幾個字，來決定畫面不在時要不要重跑（`agentscreen.py`）。
- **接 aos-mcp**：claude 寫 `X/eca/mcp.json`，加 `--mcp-config <它> --allowedTools mcp__aos`，不加 `--strict-mcp-config`，人自己的 MCP 伺服器照留；codex 用 `-c mcp_servers.aos.*`。
- **不改歷史**：對話在 CLI 那邊，eca 上的 `agent history rm|set|summarize` 由 `../agenthist.py` 一進門就拒（退 2），四種 CLI 同一條；壓縮（`agent compact`）與 `agent ctl cancel` 照舊。
- `eca-llm` 把每次 CLI 回的 usage 記在 `X/eca/usage.jsonl`（過 1 MiB 先挪成 `usage.jsonl.1`）。
- **中途插話**（規範：主線「Joining a running turn」與 impl/main.md 同名節）：只有 claude 與 agy、只有帶 `AOS_AGENT_SELF` 的畫面外一輪、提示不是 `/` 開頭。兩邊經 `X/eca/interject/` 碰頭，檔案都先寫 `.<名>.tmp` 再改名：
  - `<id>.json`（agent 寫，`{"text", "from"}`）：要交給 CLI 的一句，id 是 agent 的訊息 id。
  - `<id>.taken`（keeper 寫，agy 是 eca-llm；空的）：CLI 收進去了（它的 replay 或 `command_lifecycle` `started`）；agent 這時才把那句搬進這一輪、存檔。
  - `background`（keeper 寫）：話都答完、只剩背景工作在跑，或 CLI 自己在跑一輪（`turn` 是 true）時才有（`{"since", "tasks", "turn"}`，照 `background_tasks_changed` 的清單）；agent 看到就在 `agent status` 多一行 `background:`（規範 impl/background.md），字可用 `AOS_ECA_BACKGROUND_TEXT` 換。
  - `closed`（keeper 寫，agy 是 eca-llm）：這一通寫進去的都答了，要回覆了；之後不再交，下一通被收走時拿掉。
  - `shut`（keeper 寫，拿著鎖）：CLI 的 stdin 要關了，不再收新的一通；等在那裡沒被收走的 `call` 由它的 `eca-llm` 另起 CLI。agent 看到夾不在或有 `closed` 就不再寫 `.json`。
  - claude 的 CLI 由 keeper（`ecallmkeep.py`）持有：它建夾、寫紀錄 `cli`（keeper、CLI、agent 的 pid 與起始時間）、讀 `call`（先改名 `call.in`）、寫 `reply`，結束時拿掉自己的檔；夾裡還有 `.json`／`.taken` 就留夾。agent 在問之前與之後各清一次自己的 `.json`／`.taken`，keeper 不在的夾整個清掉（還活著的 CLI 一起收）。寫 `call`、寫 `shut` 與拿掉夾用 `X/eca/interject.lock` 一把鎖；`reply` 要帶這一通的 id 才算。每 0.2 秒看一次。agent 另在 `X/eca/agent-proc.json` 寫自己的行程與 llm 時限（起的時候與每通之前寫，一直留著；行程不在了就不算數），eca-llm 每通把時限交給 keeper。只交沒 `--queue`、沒圖、不是 `/` 開頭的；`ctl retry` 重跑的一輪不交；`ctl pause` 還掛著時新說的話不交（暫停前已交的照舊等 `.taken`）。沒被標記的話留在收件匣，下一輪照常收。
  - 每則寫進 CLI 的訊息帶自己的 uuid4、不帶 `priority`；一支 CLI 可能回好幾個 result，回覆是它們的本文用空行接起來。
  - agy（`ecaagyjoin.py`，12-22）：每句在同一個 session 送一個新的 `session/prompt`；agy 1.6.0 會當場以 `end_turn` 回掉前一個 prompt、同一趟接著把兩句一起答（實測見 thinking/2026-12/22/agy-interject-1222）。前一個回了（或它自己的回應先到）就寫 `.taken`；同時只留一句送出未收進的；全部回了才寫 `closed`、再看一次。回覆是整趟的文字（不加空行），usage 每個回應記一行、回給 agent 的是加總；任一個回錯先送 `session/cancel`，整通失敗。
  - 交出去的收不回來：agent 先在鎖下記成已交（`interject_offered`，一次 call 一份，call 結束清空）再寫 `.json`，寫失敗才拿掉；`ask -t` 時間到時那句還在收件匣但已交，就不撤回、答 3（`agentask.py` 的 `ask_offered_text`），話留在原地：CLI 收進去就併進這一輪，沒收就跟下一輪走。`ctl cancel <id>` 不改，照舊拒絕收件匣裡的話。
- **eca kernel 的名額**（規範：spec/agent/eca 的 main「CLI adapter」、main-screen「The screen's slot」「peek」、as-eca，做法在 impl/main.md 同名節；K 那邊見 spec/agent/eca/kernel，程式在 [kernel/](../kernel/README.md)）：K 從 eca 自己的 llm 行來（`eca-llm <cli> --eca-kernel <K> …`，K 是 eca kernel 行程的根、絕對路徑；跟一般 agent 的行寫它的 llm kernel 一樣，沒有環境變數、不往樹上找），`eca-llm` 把它以 `--eca-kernel` 交給 `aos-eca-run`；行上沒寫 K 就不算（不問），跟以前一模一樣（argv、行程樹、窗格的指令、`peek status` 都不變）。
  - 畫面外：每一次起 CLI（一輪的 json 與 stream-json、compact 那一通、「No conversation found」的第二次、codex、pi、agy 的 `agy acp`）前面都套 `aos-eca-run <cli> --`，一次一個名額；stream-json 中途收進來的話、出好幾個 result，都是同一個行程同一個名額。在 K 排隊的時間算在 llm 時限裡；取消、時限到照舊殺整組，名額跟著連線還。
  - `aos-eca-run` 退 75 或 125、stderr 只有一行 `eca-run: …` 才算它自己拒絕（CLI 沒起來）：eca-llm 退 1、說 `no eca slot: <那行去掉 eca-run: >`（一次失敗的 llm call，不自動重試）；CLI 自己退 75、125 不會被當成它。
  - `eca open`：原本的拒絕之後、開 tmux 之前，agent 自己 `take <cli> --how screen --from X`（沒 `--wait` 就 `--nowait`；有就在 K 排隊，跟等「畫面外那一輪」共用同一個期限）。K 連不上當場拒絕，不在這裡重試 30 秒。拿到後窗格是 `env … aos-eca-run --eca-kernel <K> --adopt <號碼> <key> --how screen <cli> -- <CLI>`（K 用 `--eca-kernel` 交給窗格，不走環境）；agent 等 K 以 0 結束自己那條（最多 10 秒，`ADOPT_WAIT`），沒等到就關連線（還名額）、關畫面、退 1。拿到名額後才被拒（護欄、hooks.json 讀不了）或 tmux 起不來：名額當場還（帳本多一行）。
  - 交棒以後名額跟著窗格裡的 eca-run：`eca close`、agent 停、人退出 CLI、tmux 被關都會讓它結束，不用告訴 K。agent 被 `kill -9` 而畫面還在：名額佔到那個 tmux 伺服器結束。
  - 等 K 的時候畫面正在開（`screen_opening`），這隻 agent 新的一輪會在 `llm_begin` 等到開完或放棄（最多 `--wait` 那麼久）。
  - `peek status` 多一行：`slot: none`、`slot: waiting <秒> s (<cli>, <how>)`、`slot: held <號碼> <秒> s (<cli>, <how>)`；讀 `X/eca/slot`，寫它的 eca-run 不在了算 none。eca-run 一拿到名額就寫 held（在起 scope 之前）。
