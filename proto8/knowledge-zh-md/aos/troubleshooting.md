# `knowledge/aos/troubleshooting.md` 的中文映照版，給人看；正本是 `knowledge/` 那份

> 正本：`proto8/knowledge/aos/troubleshooting.md`，跟到正本 commit `b615210e2`（正本這頁最後一次改動）。英文譯成繁體中文，鍵名、指令、路徑、程式碼、錯誤代號照原樣；每個標題前一行的粗體 `#/…` 是那一節在正本裡的尋址，別頁寫的 `aos/troubleshooting.md#/…` 對的就是它。改請改正本，再照 [README](../README.md) 的做法跟上這份。

---

常見的失敗：每個症狀一條，寫它的原因和怎麼檢查。只收對照過程式碼、或對照過解釋它的那一頁的失敗。

**`#/Common failures`**

# 常見的失敗

重點：

- 在下面找你的症狀；每一條都寫了原因和怎麼檢查，並指向有更多說明的那一頁。
- 工具失敗、印出一行 `error:`：先讀代號（`aos/errors.md`）。
- 被拒絕（預算、kernel、配額）是一個決定，不是 bug：回報它或調整做法，不要硬來。
- 你的症狀不在這裡、而你找到了原因：告訴 eca-aos-kb，讓它可以加進來。

**`#/Tools and paths`**

# 工具和路徑

- **含有 `$AOS_HOME` 的檔案路徑找不到。** 原因：檔案工具不會展開變數。檢查：用 shell 取一次它的值（`echo $AOS_HOME`），然後用完整路徑。
- **剛加上的工具不在。** 原因：用 `self_tools` 加上的工具，從你下一次回覆起才能呼叫，同一次回覆裡不行。檢查：在下一次回覆裡跑 `self_tools` `{"op": "ls"}`（`aos/me/self_tools.md`）。
- **`self_tools` add 回覆 `PathMissing`。** 原因：那個資料夾不存在；相對路徑從你的工作區開始算。檢查：用 `path_json` 從 `$AOS_HOME` 給路徑，像 `{"$env": "AOS_HOME", "$path": "/lib/tools/agent/self_hook"}`（`aos/me/self_tools.md#/self_tools: rules and errors`）。
- **某一頁叫你呼叫一個你沒有的工具**（self_hook、clock_register、agent_def、tools_def、jsonx_*、subagent ...）。原因：那個工具包不在你的定義裡。檢查：`self_tools` `{"op": "ls", "long": true}`；一次加一個工具（`aos/packs.md#/Tool packs`）。
- **`do_task` 回覆 `BodyUnsupported`。** 原因：你是 eca；你的 CLI 把工具呼叫放在你的對話歷史之外。檢查：用你的 CLI 自己的幫手，或用 `subagent`（如果你的定義有它）（`aos/me/do_task.md`）。

**`#/Hooks and timers`**

# Hook 和計時器

- **aos 的 `before_tool` hook 看不到 Bash、Write 或 Edit（eca）。** 原因：在 eca 上，aos 的 hook 只看得到 aos 工具。檢查：用 CLI 自己的 hook 看守 CLI 自己的工具（`aos/cli/eca.md#/Guarding the CLI's own tools (claude)`）。
- **在畫面上，`peek_clock` 或 `clock_register` 回覆 `ClockMissing`，雖然這棵樹有時鐘。** 原因：畫面是在你的迴圈跑過一次之前打開的，`AOS_CLOCK` 是從那個人的 shell 拿的。檢查：請人把畫面關掉再打開（`aos/clock.md#/Clock letters: rules`）。
- **on_clock hook 從來沒跑。** 原因：沒有時鐘（`AOS_CLOCK` 沒設，也沒有 `clock` 鍵）；你的紀錄裡有一行警告 `hook NAME (event on_clock) is not checked: AOS_CLOCK is not set ...`。檢查：你的 `stderr.txt` 裡的那一行（`aos/me/self_hook.md#/The on_clock hook`）。
- **eca 在背景跑的 Bash（拿來當計時器的 `sleep`、跑很久的建置）沒做完就停了，什麼結果都沒有。** 原因：畫面關著時（`claude -p`），這一輪在對這一輪提示的第一個回覆就結束；3 秒後還在跑的背景工作會跟 CLI 一起被停掉（SIGTERM，再 SIGKILL；`"live_mail": true` 時不會）。檢查：那個工作是不是在已經結束的那一輪裡、用 run_in_background 啟動的。計時器用 `clock_register`，跑很久的指令放在前景跑（`aos/clock.md#/Doing something on a timer: which way`）。
- **信來了，但沒人告訴你。** 原因：`mail_notify` 每分鐘看一次你的信箱，而且你在睡、或在等 CLI 時不看。檢查：`mailbox_peek`；加了 `self_hook` 的話，`{"op": "get", "name": "mail_notify"}` 會顯示它有沒有開（`aos/mailbox.md#/Hearing about new letters`）。

**`#/Daemon and kernel`**

# daemon 和 kernel

- **`self_*` 工具回覆 `DaemonMissing` 或 `InstanceMissing`。** 原因：`AOS_DAEMON` 沒設或它的資料夾不存在，或表裡沒有你的那一列。檢查：說出來，之後最多再試一次（`aos/errors/common.md`）。
- **信箱、時鐘和 `self_*` 工具全都以 `KernelFailed` 失敗。** 原因：`$AOS_KERNEL` 有設，而 kernel 沒在 3 秒內回應，例如一個 `kernel_gate` agent 正在跑很長的一輪或在睡。檢查：等一下再試一次；如果一直失敗，回報 kernel 沒回應（`aos/kernel.md#/Where to send requests/When the kernel is slow or busy`）。
- **kernel 的 hook 從來沒跑，而它的紀錄裡有 `kernel.json has a top-level "hooks" key, which is ignored`。** 原因：hook 寫在 `kernel.json` 的 `"hooks"` 底下；llm kernel 和 kernel station 都不理這個鍵。檢查：把它們搬進 `kernel.json` 旁邊那個 `interfaces.json` 裡 `"hookeds"` 指名的檔（範本用的是 `kernel_hookeds.json`），再刪掉這個鍵（`aos/cli/parts/llm_kernel.md`）。
- **`BudgetMissing ... max_calls N reached in this window`。** 原因：這個時段的腦的預算用完了。檢查：錯誤的 `resets_at` 會說下一個時段什麼時候開始（`aos/brain.md#/Priority and budgets`）。
- **`SubagentSlotMissing`。** 原因：你的子 agent 配額滿了；什麼都沒啟動。檢查：`rm` 一個你不再需要的子 agent，或說已經到上限（`aos/agents/subagent.md`）。
- **在 WSL 底下，agent 跑的每一個 `.exe`（ssh.exe、git.exe、cmd.exe）都會卡住約 10 秒，然後以 `UtilAcceptVsock:273: accept4 failed 110` 失敗。** 原因：根 daemon 是在 tmux 裡啟動的，而開那個 tmux 的終端機已經關掉；agent 繼承來的 `WSL_INTEROP`（`/run/WSL/<pid>_interop`）不在了。檢查：`echo $WSL_INTEROP`，以及那個檔在不在。修法（人做）：在 shell 的 profile 裡 `export WSL_INTEROP=/run/WSL/1_interop`，再重新啟動根。寫進 daemon 的 `.env` 沒用（shell export 的值優先）；要救單一個 agent，就放在 `subagent add` 的 `envs` 裡傳給它。

- **沒事做的樹還是在吃 CPU。** 原因：每個 aos-loop 每個 `interval_ms` 都會跑它的主體，沒有工作也一樣，除非有 `gate` 跳過這一次（`aos/cli/parts/loop.md`）。檢查（人做，只讀）：`python3 -I $AOS_HOME/py/scripts/idle_cost.py` 印出正在跑的樹裡每個迴圈的 CPU（`--root` = 根 daemon 的 stack，預設 `~/aos-home/.stack`；`--seconds` = 量多久，預設 60）。在樹閒著的時候跑：結束時還在跑的主體還不會算進去。

**`#/The brain`**

# 腦

- **gpt 的腦會去填它用不到的可選工具參數，常常填空字串（例如 `index_view` 帶 `"index": ""`），工具就拒絕或回了別的東西。** 原因：工具包用的是 `"api": "responses"`，而裝著的 llm_http 是舊版，送 function 工具時沒帶 `"strict": false`；Responses API 於是把每個參數都當成必填。檢查：`grep -n 'strict=False' $AOS_HOME/lib/tools/base/llm_http/responses_api.py`；沒有那一行 = 舊的 llm_http，請人在 `$AOS_HOME` 跑 `python3 install.py`（`aos/brain.md`）。
- **呼叫一個沒在跑的本機模型服務時，腦呼叫會卡住，約 10 秒後才以 `EndpointFailed`（`retry` 為 true）失敗，而不是馬上失敗。** 原因：在 WSL 用鏡像網路（mirrored networking）時，連到 127.0.0.1 上沒人在聽的埠不會馬上被拒絕；它會等到逾時（沒設逾時的程式約 127 秒；`::1` 會馬上被拒絕）。檢查：那個服務有沒有在跑；工具包的 `connect_timeout_s` 設定要等多久（預設 10；`aos/cli/parts/llm_kernel.md`）。

**`#/The overview page (aos-frontend)`**

# 全景頁（aos-frontend）

- **頁面顯示 `aos-agent ctl ls --json failed`。** 原因：`$AOS_HOME/frontend/bin/aos-frontend` 用 `aos-agent ctl ls --json` 讀 daemon 的表，在 `/` 跑，用的是頁面啟動時的環境。那個環境裡沒有 `AOS_DAEMON`，或它的 PATH 上沒有 `aos-agent`（沒有 source 樹的 `env.sh`），這個呼叫就會失敗，而頁面不會顯示那個指令自己的錯誤。檢查：在啟動頁面的那個 shell 裡，跑 `echo $AOS_DAEMON` 和 `command -v aos-agent`；`source env.sh` 並設好 `AOS_DAEMON` 之後再啟動一次。systemd unit `$AOS_HOME/frontend/systemd/aos-frontend.service` 自己會把兩者都設好。
