← [入口](SKILL.md)｜涵蓋：起樹、停樹 ／ 常見錯誤怎麼看、怎麼救（proto8） ／ 選用：權限站（proto8） ／ 出處

## 起樹、停樹

proto9 起停用 `aos-boot`／`aos-shutdown`，見 dev-env「proto9」。

**注意（WSL）：起樹的 tmux 要帶穩定的 `WSL_INTEROP`。**

- 症狀：在 tmux 裡起根 daemon，之後開那個 tmux 的終端機關掉，底下 agent 繼承的 `/run/WSL/<pid>_interop` 就失效。叫任何 `.exe`（ssh.exe、git.exe、cmd.exe）會卡約 10 秒，然後報 `UtilAcceptVsock:273: accept4 failed 110`。
- 解法：殼設定檔固定 `export WSL_INTEROP=/run/WSL/1_interop`（使用者已加進 `~/.zshrc`）。
- 值寫進 daemon 的 `.env` 沒用：殼裡已 export 的值會蓋過它。
- 臨時救單一隻 agent：`subagent add` 時用 `envs` 傳。

## 常見錯誤怎麼看、怎麼救（proto8）

| 看到什麼 | 多半是 | 怎麼救 |
|---|---|---|
| `command not found: aos-exec` | `env.sh` 沒 source 到；或 `install.py` 還沒跑 | 換成範例那段；`python3 ~/repo/aos/proto8/install.py` |
| 每一隻收信寄信都 `KernelFailed` | 殼裡打開了 `AOS_KERNEL`，權限站卻沒在跑 | 註解掉那行、清掉 `AOS_KERNEL` 再起；或把站起來 |
| 暫存樹裡的 agent 下的指令打到真的 `.stack` | export 寫在 `[[ -z $AOS_STACK ]]` 外面；或清掉 `AOS_*` 之後站在別的夾不帶 `-d` 下指令（會找 `./.stack`） | 移進判斷裡；暫存樹的指令一律帶 `-d <暫存樹的 stack>`，或先 cd 到暫存夾 |

表上沒有的，查知識庫：
- 症狀查 `proto8/knowledge/aos/troubleshooting.md`：WSL_INTEROP 那條；WSL 下本機模型服務沒開時，`EndpointFailed` 要等 `connect_timeout_s`（預設 10 秒）才出現。
- llm kernel 的 `reserved`（從 `slots` 裡留給 high 的位子）：`aos/cli/parts/llm_kernel.md`。
- `rm` 掉的 agent 留下的 stack：`aos-daemon-ctl -d <那棵的 stack> leftovers` 只列不刪（`aos/agents/subagent.md`）。
- 一次看整棵樹的表與板子：`aos-agent -d <根的 stack> ctl ls --deep`、`aos-comm -d <根的 stack> board ls --deep`（`aos/cli/agent.md`）。

## 選用：權限站（proto8）

兩台現在都沒有，這段等要開時再看。

- 放 repo 外，例如 `~/aos/scratch/perm/`。抄 `proto8/templates/kernels/daemon-kernel/`，當成一台獨立的 daemon 起。
- `kernel.json` 一定要寫 `next`（＝`<要管的那棵的 stack>/procs_requests`，那棵的收件夾）與 `count_daemon`（＝`<要管的那棵的 stack>`）。不寫的話，它會把放行的請求轉給它自己那台，agent 就被起在權限站那邊，數量上限也數錯表。
- 範本 `allowed` 名單裡的是測試用的名字，照實改。
- 站起來之後，把 `AOS_KERNEL=<它的 stack>/requests` 加進要管的那棵的環境值；llm kernel 不該經站。

## 出處

- proto8 那一代 `~/aos-home` 那套樹的使用者原話（那套已不用，現在兩台跑 proto9 的活樹）：11-23「應該說，我預期會有兩棵樹，一棵是這台的，在~/aos-home，底下掛著llm kernel。另一棵是repo aos的，啟動的時候會是CLAUDE_CONFIG_DIR=alt AOS_LLM_KERNEL=...」「家機那塊確實也要變成~/aos-home一套，底下是llm_kernel，不過repo aos這個樹會變成~/aos-home底下的一個proc。這台WSL也可以這樣嗎？」「這台的llm kernel放~/aos-home/llm」「喔不過~/aos-home的這個root daemon仍然是用普通設定檔」；拿掉 repo 那棵的 `_clock` 列：「可以拿，不用馬上重啟」；換機工具：「換機工具那幾個檔、幾份 .bak-1123* 備份。 <- 都刪掉。」；11-24「shell設定範例的AOS_DAEMON指向~/aos-home/.stack」「家機...要。」
- `env.sh` 清 `AOS_*`：`proto8/env.sh`；`.env` 不蓋殼裡已有的值：`proto8/cpp/aos-exec/src/env/dotenv.cpp`；權限站的 `next`、`count_daemon`：`proto8/knowledge/aos/kernel.md`、`proto8/templates/kernels/README.md`。
