這份是 AI 擬的計劃（不是決定）：`~/aos-home` 整個刪掉、proto9 從頭裝一份真的，要做哪些事、照什麼順序、刪了會壞什麼、哪幾題要使用者裁；只擬，沒有動手。

← [2026-12-09](README.md)｜底稿：[模仿proto8要做到哪-1208](../08/模仿proto8要做到哪-1208.md)｜方向：`proto9/spec/aos-原話/README.md` 第 225、226、238、242 段

**12-09 早照第 242 段改版：不交接、打掉重來。** 第一版（`ace7a9946`）的四題他答（逐字）：「計畫四題：全都不帶，~/aos-home全部刪掉。這不算交接，而是整個打掉重來。」所以舊對話、19 隻舊 eca、它們的設定全都不帶，第一版裡盤點、接舊對話、打包留底、叫舊 eca 寫交接那幾塊都拿掉了（舊字看 git 歷史）。同一早第 243 段又補（逐字）：「然後關於遷移計畫這塊，我預期就直接沒有aos-home了。我會自己動手刪。」所以**整份以「`~/aos-home` 隨時會不見、可能今天就沒了」為前提**：刪由他自己打，agent 不碰；proto9 怎麼裝、裝在哪，沒有一步靠 `~/aos-home` 還在。線 takeover-plan-1209。`~/aos-home` 只用 `ls`、讀檔看過，金鑰與環境變數的值一律沒印。

## 總結（半頁）

**兩件事分開看：他刪 `~/aos-home`，跟裝好 proto9。兩件不互等。**

- **`~/aos-home` 他隨時可以自己刪，刪之前不用先抄任何東西。** 裡面沒有金鑰（LiteLLM 的金鑰是從環境變數 `LITELLM_KEY` 讀的，不在檔裡），也沒有別的東西指著它（殼設定那段除外，刪了只是指到不存在的夾、開新視窗不會報錯）。`commit-request` 和它的排隊、這個 repo 的 `.claude/settings.json` hook 都不靠它，刪了照常交件。`~/.claude*/` 裡沒有 hook 或 MCP 指到它。**這台今天 08:03 開機之後 proto8 的樹沒起**（08:24 看：沒有任何 `aos-*` 行程、沒有 tmux），所以現在刪也不會打斷誰。他要做的只有第二節開頭那四步（看沒有行程、刪、拿掉殼設定那段）。
- **刪了少掉的就是他那批 eca 和 proto8 的 llm kernel**，那批他已經說不帶；llm kernel 只有 agent-fsm 那種 agent 在用（試用期不要）。在 proto9 裝好之前（最快 12-11 早），他手上能用的就是直接開 Claude Code（像調度者現在這個 session），交件照常 `commit-request`；沒有「eca 收到信自己醒來」這種事。

**proto9 準備好可以用＝下面 11 項（第一節）。** 第十四輪、工具包、aos mcp、eca 出廠原始碼夾、短文件、起停指令、直接關機隔天接得上、兩個 Claude 帳號、兩隻 eca 互寄信、壓縮重讀接上、試用一天一夜。

**步驟（③④⑤ 可以同時做；② 不可逆）**
1. 使用者看這份、答一題、點頭（閘一：開新工作、在 `~/aos9` 裝真的）。
2. 他自己刪 `~/aos-home`（照第二節開頭的檢查表）＋殼設定拿掉 proto8 那段；agent 只在 wf 入口加一句「proto8 的樹已拿掉」。**不可逆**；什麼時候刪他定，後面每一步都不等它、也不靠它還在。
3. 最小工具包（opus，半天）。
4. aos mcp（opus，半天）。
5. wf：`compact_reload.sh` 加 proto9 那條路（opus，1 小時）。
6. 接起來：安裝程式裝進 ③④、eca 原始碼夾、短文件、起停指令、直接關機後叫回來（opus，半天；等第十四輪和 ③④）。
7. 裝到 `~/aos9`、殼設定加 proto9 那段、起一隻全新的試用 eca＋一隻給它派的，跑一天、當天 17:00 真關機、隔天早上驗（sonnet 跑檢查＋使用者用，跨一夜）。
8. wf 入口文件改成 proto9 的（opus，2 小時）。
9. 家機照 ②、⑦ 做一次（先查原型 3 項紅）。

最快的時程：第十四輪今天（12-09）交件 → ③～⑥ 今明兩天 → ⑦ 跨 12-10 那一夜 → 12-11 早上開始在 proto9 上做事。

**要使用者裁的一題**（細節在第七節）
1. `~/aos-home` 以外 proto8 剩的要不要一起清（殼設定那段、`~/.aos/user`、`~/.aos/stack`、`~/.aos/scratch`、llm kernel 的端點名單）？推薦：都清，端點名單不抄（裡面沒金鑰，名字從 LiteLLM 問得到）；`~/.cache/aos-commit-queue` 留著（commit-request 在用）。都是他自己動手清。

什麼時候刪 `~/aos-home` 不列成題目：第 243 段他說自己動手、預期直接沒有。

`agent-1207` 搬不搬出 `experiments/`：第 242 段沒講到，**他沒裁、照推薦**——proto9 開始用之前不搬，用穩一週再搬到 `proto9/aos/`（第五節）。

---

## 一、proto9 準備好可以用：清單

刪 `~/aos-home` 不用等這張表（見總結）。這張表是「可以開始在 proto9 上做事」的條件。驗法都在暫存樹或 `~/aos9` 跑。

### 一定要（11 項）

| # | 項目 | 驗法 |
|---|---|---|
| R1 | 第十四輪交件：eca（至少 Claude Code）、安裝程式接上 eca、洞 162 修好；原型照今早的基礎通用規範 0.2.0（`layout-check` 只提醒）與 llm kernel 0.3.0（忙閒在 `L llm status`）改好 | `./run.sh` 0 FAIL；`proto9/install/test.sh` 0 FAIL；`eca.sh` 的 Claude Code 那節全 PASS（codex、pi 可以 SKIP） |
| R2 | 最小工具包：proto8 現成的 `json_get`、`json_ls`、`index_view`、`peek_now_time`（改名 `now`）包成新規範的工具夾；另寫三支薄殼 `mail_send`、`mail_ls`、`mail_show`（讀 JSON、轉成 `$AOS_AGENT_SELF agent mail …`） | 裝出來的 `tool/` 每支過 `iface-check`（tooldef）；在一隻跑著的 agent 上 `tools call` 每支各一題、答案對；樹裡 `grep -r ~/repo` 沒東西（不靠 repo） |
| R3 | aos mcp（第六節）：一支 `aos-mcp X`，列工具＝`X agent tools ls -j`、叫工具＝`X agent tools call` | 不連網的測試：JSON-RPC 打 initialize、tools/list（跟 `tools ls -j` 一樣）、tools/call（返回碼 0／4／其他對到 isError）、`tools add` 之後送 list_changed、取消會收掉那支工具；真 CLI：Claude Code（haiku）在對話裡叫到 `mcp__aos__now` 和 `mcp__aos__mail_send` |
| R4 | eca 出廠原始碼夾 `src/eca-claude`：短的 system、R2 那幾支工具、Claude Code 帶上 aos mcp、帳號照 env | 複製一份 → `kernel exec` → `open` → `tmux attach` 講一句 → 畫面裡 `/mcp` 看得到 aos；關畫面後 `agent ask` 照樣答，而且是同一段對話 |
| R5 | 一頁給 agent 讀的短文件 `doc/agent.md`（怎麼看自己、寄信收信、派一隻下去、有哪幾支工具）＋ R4 的 system | 兩份加起來 ≤ 3 KB；一隻只讀過它們的全新 haiku eca，能寄信給另一隻、收到回信、說出回信內容 |
| R6 | 起停指令 `aos9-up`／`aos9-down`（安裝程式附的小腳本，不進規範）＋殼設定範例 | `aos9-up` 之後 `kernel ls -l` 每隻 running；`aos9-down` 之後 `pgrep -f ~/aos9` 沒東西、kernel 的名單每隻記 sleeping |
| R7 | **直接關機後隔天接得上**（第三節） | 暫存樹 `kill -9` 整群後 `aos9-up`：每隻回到 running、Claude 對話 id 沒換、停機時寄來的信有收到、沒有殘留 sock 造成的錯；再加一次真的 17:00 關機、隔天早上同樣驗 |
| R8 | 兩個 Claude 帳號：照第 225 段第 5 題，起兩個 kernel（預設帳號一個、帶 `CLAUDE_CONFIG_DIR=~/.claude-alt` 一個） | 各起一隻 eca，只看那一個值：`tr '\0' '\n' < /proc/<pid>/environ \| grep '^CLAUDE_CONFIG_DIR='`；alt 那隻的對話檔出現在 `~/.claude-alt/projects/` |
| R9 | 兩隻 eca 互相做事：寄信、收到信被叫起來、回信；跨兩個 kernel 也通 | 甲寄乙一題 → 乙的 `new_mail` 讓它答 → 甲收到回信；甲、乙分在兩個 kernel 再做一次 |
| R10 | `wf/tools/compact_reload.sh` 認得 proto9 的 agent、找得到它的筆記檔；測試跟著加 | 帶假的 `AOS_AGENT_SELF` 跑腳本，印出的筆記路徑對；`wf/tools/tests/test_compact_reload.sh` 全過；試用 eca 真的 `/compact` 一次，接回來第一句就讀了筆記 |
| R11 | 試用 eca 在 `~/aos9` 上跑滿一個工作天＋一次 17:00 關機 | 試用記錄裡沒有「卡住、當天做不下去」的項目；有的都修了，或使用者說可以先不管 |

第一版的「殼設定保護」（proto8、proto9 同時跑時，proto8 那段會把 proto9 agent 的 env 清掉）**刪 `~/aos-home` 時一起拿掉 proto8 那段就不會發生**，不再單列；萬一 proto9 裝好時他還沒刪、殼設定那段還在，才要先改那段的判斷（第八節第 3 條）。

### 可以之後補

| 項目 | 為什麼可以晚 |
|---|---|
| codex、pi 的 eca 原始碼夾與 aos mcp 接法 | 先用 Claude Code；第十四輪會測到三家，接法第六節已列 |
| 派工的工具（`agent_exec`、`agent_say`、`agent_ls`） | 調度者現在派工靠 Claude Code 自己的 Agent 工具；先寫成短文件裡的幾行指令 |
| `json_set` 一族、`math` | 交件走 commit-request 的 `--op`，不靠它們 |
| 使用者專區（`user-brain`、`aos-user`）與授權驗證 | 驗證還在「先放著的」（第 150 段）；題目放 `wf/user`、授權回到他當面說 |
| proto9 的 llm kernel（0.3.0） | 試用期不要不經 CLI 的 agent（第 225 段第 4 題），eca 不經過它；要起時見第二節「llm kernel」那段 |
| 樹狀檢視（FUSE）、開機自動起、當掉自動再起、清理 | 規範還沒有，或他說等有需要再做 |
| Claude Code 自己派的子 agent 只給唯讀工具 | 先記成邊緣狀況（第八節第 5 條） |
| wf 裡 proto8 的 hook（`quiet`、`autoreply_tick`） | 要再照 hook介面重寫 |

## 二、整個刪掉之後會壞什麼

12-09 08:2x 在公司 WSL 唯讀查的。**結論：壞的只有 proto8 自己的東西和殼設定那兩個值；交件、壓縮重讀、三軸裡的 progress 與 wf/user 都照常。刪之前沒有一定要抄出來的檔。**

### 刪之前他要先做的事（他自己打；agent 不碰 `~/aos-home`）

```sh
# 1. 樹停了、沒有行程還開著裡面的檔（三行都要沒有輸出）
pgrep -af 'aos-daemon|aos-loop|aos-eca-turn|agent_fsm|aos-mcp|aos-exec'
ls -l /proc/[0-9]*/cwd 2>/dev/null | grep -F "$HOME/aos-home"
command -v lsof >/dev/null && lsof +D "$HOME/aos-home" 2>/dev/null | head
#    第一行有輸出＝樹起著：先 aos-daemon-ctl -d ~/aos-home/.stack shutdown，再看一次（細節見下面「跑著的 eca」）
# 2. 該抄的：沒有（沒有金鑰在裡面；端點名單要不要留見第七節那題，推薦不留）
# 3. 刪（先確認是真的夾不是連結）
[ -d "$HOME/aos-home" ] && [ ! -L "$HOME/aos-home" ] && rm -rf -- "$HOME/aos-home"
ls -d ~/aos-home          # 要說 No such file
# 4. 殼設定：~/.zshrc 第 120～126 行、~/.bashrc 第 127～133 行那段 proto8 的（開頭是 AOS_STACK 的判斷，裡面有 aos-home 兩處）整段刪；
#    下面 WSL_INTEROP 那段不是 aos 的，留著。改完開一個新視窗確認沒報錯
```

第 4 步不做也不會壞（開新視窗不報錯），只是留兩個指到不存在夾的值；之後裝 proto9 時兩段會打架（第八節第 3 條），所以建議同一次拿掉。

### `~/aos-home` 裡有什麼（322 MB）

| 東西 | 是什麼 | 刪了之後 |
|---|---|---|
| `.stack/`（幾乎全部的 322 MB） | 根與七棵子樹的狀態：19 隻 eca、agent-fsm 那批的對話紀錄、信箱、system、工具清單、對話 id | 全沒了。照第 242 段不帶 |
| `root/`、`forum/`、`guanyu/`、`mine_*/`、`mod_tome4/`、`wf/eca_main` | 根與子樹的定義（`daemon.json`、`_entry`、`.env`）；幾個 `.env` 只寫 `CLAUDE_CONFIG_DIR` 指哪個帳號 | 沒了；proto9 不用這種定義 |
| `llm/` | 這台 proto8 llm kernel 的定義，見下面 | 沒了；proto9 要的話另寫 |

**llm kernel（`~/aos-home/llm/`）**：檔案是 `.env`（只有 `AOS_HOME` 一個欄位）、`_entry`、`daemon.json`、`interfaces.json`、`kernel.json`（7 KB）、`kernel_hooks.json`、`kernel_hookeds.json`、`endpoints/litellm/_entry`、`fake_slow/_entry`。

- **裡面沒有金鑰。** `endpoints/litellm/_entry` 寫的是從起它那個行程的環境變數 `LITELLM_KEY` 讀（沒設就不送）；`kernel.json` 各端點的欄位是 `exec`、`url`、`model`、`fixed`、`slots`、`speed`、`cost`、`context`、`summary`、`api`、`reasoning_efforts`、`session_key`（18 個字的普通字串，不是金鑰）。
- 端點十幾個：`smart-high`、`judge`、`luna`、`terra`、`sol`、`sol-high`、`astra` 都指 `localhost:4000`（LiteLLM）；`stupid-fast` 指 `localhost:1234`（LM Studio，使用者說過不准碰）；其餘是假模型。
- **LiteLLM 本身不在 `~/aos-home`**：設定與起法在 `~/repo/llm_proxy/`，master key 在哪寫在 `wf/workflows/dev-env/01-跨機與外部工具.md` 那張表。刪了不影響。
- **proto9 的 llm kernel 要什麼**（llm kernel 0.3.0）：原始碼夾 `S/.exec`＋`S/llm/conf.json` 的模型名單；金鑰照第6～10條，**放一個只有自己讀得到的檔（`$AOS_HOME` 外面，佈局第13條）**，不要放進起它的那個 kernel 的 env（第10條：kernel 的 env 會傳給每一隻）。名單要的模型名，從 `curl localhost:4000/v1/models` 問得到。**所以刪之前沒有一定要抄的**；要不要抄一份舊的端點名單當參考，併進第七節那題（推薦不抄）。

### repo 外面指著它或 proto8 的

| 地方 | 看到什麼 | 刪了之後 |
|---|---|---|
| `~/.zshrc` 第 120～126 行、`~/.bashrc` 第 127～133 行 | proto8 那段：`AOS_HOME`＝repo 的 `proto8`、`source $AOS_HOME/env.sh`、`AOS_DAEMON`、`AOS_LLM_KERNEL` 指進 `~/aos-home/.stack`（每檔 2 處 `aos-home`） | **開新視窗不會報錯**（`env.sh` 只查 `AOS_HOME` 那個夾有沒有 `install.py`，repo 的 proto8 還在）；只是那兩個值指到不存在的夾，打 proto8 的指令才會錯。建議刪的時候整段拿掉（第二節開頭第 4 步），之後換成 proto9 那段。下面的 `WSL_INTEROP` 那段跟 aos 無關、留著 |
| `~/.claude/settings.json`、`~/.claude-alt/settings.json` | 沒有 hook、沒有 MCP | 不受影響 |
| `~/.claude.json`、`~/.claude-alt/.claude.json` | 只有一個專案自己的 MCP（`teamsite`），沒有 `aos` | 不受影響。proto8 的 `aos-mcp` 是每隻 eca 起的時候用 `--mcp-config` 帶小格裡的 `mcp.json`，小格在 `.stack` 裡，跟著刪 |
| `~/.claude*/projects/` | Claude Code 自己的對話檔（含那 19 隻 eca 的）；沒有連到 `~/aos-home` 的連結（反過來是 `.stack` 裡有連到這裡的，跟著刪） | 不受影響。他平常直接在那些專案開 Claude Code 也用這裡，不要順手清 |
| systemd user unit、crontab、`~/.tmux.conf` | 都沒有 | — |
| `~/.local/bin` 等處的連結 | 沒有指到 `~/aos-home` 或 proto8 的 | — |
| `~/.aos/user`（116 KB） | proto8 的使用者專區 | 不受影響（不在 `~/aos-home`）；要不要清併進第七節那題 |
| `~/.aos/stack`（20 KB，只有 `mailbox`） | proto8 早期的舊信箱 | 同上 |
| `~/.aos/scratch`（3.7 GB、58 夾） | 各線的暫存樹；**proto9 的測試也在用**（`agent-1207/`、`install/`） | 不受影響；要清只能在沒有測試在跑的時候清（第八節第 9 條） |
| `~/.cache/aos-commit-queue`（73 MB） | commit-request 的鎖、claim、快取樹 | **不受影響，不要清** |

### repo 裡

- **`wf/tools/commit-request` 與排隊：完全不靠 `~/aos-home`，也不靠跑著的 proto8。** `commit-request` 是一行 `exec python3 commit_queue.py`；`commit_queue.py` 只用 Python 標準庫和 `git`，快取在 `~/.cache/aos-commit-queue/`，生成物用 repo 裡的 `wf/tools/index_gen.py`（也只用標準庫）。`.git/hooks/` 這台沒有裝別的 hook。刪了照常交件。
- **`.claude/settings.json` 的 hook → `compact_reload.sh`：照常。** 樹外的 session 沒有 `AOS_STACK`、`AOS_PARENT_STACK`，腳本就印 `user.md`、HANDOFF 第一條、`wf/user` 的檔名；`user-seen.json` 找不到筆記檔時用 `wf/ws/eca-aos/user-seen.json`。調度者現在這個 session 就是這樣在跑。
- `wf/tools/index_check.py` 用 repo 裡的 `proto8/py/aos/`；proto9 的 `schema-check` 會找 repo 的 `proto8/bin/aos-directive`。**刪的是 `~/aos-home`，不是 repo 的 `proto8/`**，都不受影響。

### 三軸

| 軸 | 刪了之後 |
|---|---|
| 信 | 樹內的 `mailbox_peek`（repo-aos 那棵的信箱）沒了，裡面的信不帶；**樹外的 `ls wf/inbox/*.md` 照常**（在 repo 裡） |
| `wf/progress.json` | 照常（在 repo 裡；改它走 `commit-request --op`） |
| `wf/user/` | 照常（git 看的）；壓縮後 `compact_reload.sh` 印檔名也照常 |

另外：`AGENTS.md`、規矩卡、`user.md` 裡「樹內用 `index_view`／`mailbox_peek`」「題目寄使用者專區 `aos-user send`」這些句子會指到不存在的樹。樹外的 agent 本來就照「沒有 `index_view` 的環境就照連結讀」、「沒有專區就放 `wf/user`」那兩條走，**不會卡住**；所以第 2 步只在 `AGENTS.md` 與規矩卡各加一句「proto8 的樹 12-xx 已拿掉，現在都是樹外」，整批改寫等 proto9 裝好（第 8 步）。

### 跑著的 eca 要先停嗎、怎麼停

**08:24 看：這台 21 分鐘前開機，`aos-daemon`、`aos-loop`、`aos-eca-turn`、`agent_fsm`、`aos-mcp` 一支都沒有，也沒有 tmux session**——昨天 17:00 關機之後今天還沒人起樹（proto8 是手動 `aos-up`）。所以現在沒有東西要停。刪之前還是照上面的檢查表再看一次。如果那時又起了：

```sh
aos-daemon-ctl -d ~/aos-home/.stack shutdown          # 一行停整棵（根停時會收底下每一列）
pgrep -af 'aos-daemon|aos-loop|aos-eca-turn|agent_fsm|aos-mcp|aos-exec'   # 沒有輸出才往下
tmux ls                                               # eca 的畫面若還開著，裡面的 claude 會繼續寫 ~/.claude*/projects，但已經不在任何樹上；要關就逐一 tmux kill-session -t <名>
```

不要用 `pkill`／`killall`（活樹旁硬規則第 4 條）；照上面一行停，沒停乾淨的再看 pid。

### proto9 的安裝不靠 `~/aos-home`

查過：`proto9/` 底下沒有一處讀 `~/aos-home`（`proto9/py/tests/aos-home.sh` 只是名字像，它在暫存夾另做一份）；安裝程式裝進 `$AOS_HOME`（建議 `~/aos9`），跑起來的樹放外面。要從 proto8 抄的（`aos-mcp`、工具包）都在 repo 的 `proto8/py/`，不在 `~/aos-home`。proto9 的 llm kernel 要的模型名從 LiteLLM 問。所以第 3～9 步什麼時候做都不管 `~/aos-home` 還在不在。

### 家機

`wf/progress.json` 的 `workspace-stack-alloc` 條寫著家機還有：`~/aos-home`、搬家退路 `~/aos-home.old-1122/`、`~/.aos/scratch`（11-18 時 9.1 GB）、`~/.claude/projects`（2.5 GB）、`~/.cache/aos-*` 四夾、`~/.stack` 舊信箱，「等家機時照同一判準清」。照這次的方向：

- `~/aos-home`、`~/aos-home.old-1122/`、`~/.stack`：跟公司同一張檢查表，刪。
- `~/.aos/scratch`：沒有測試在跑時整夾可以刪（測試每次自己開新夾）。
- `~/.cache/aos-commit-queue`：留著；`~/.cache/aos-*` 其他三夾到家機時看是什麼再列。
- `~/.claude/projects`：是 Claude Code 自己的，不歸這次（他直接開 Claude Code 也在用）。
- 家機殼設定一樣有 proto8 那段（`dev-env/03` 寫兩台同一段），一樣拿掉。
- 一樣由他自己刪（指令同上面那四步，多一行 `rm -rf -- "$HOME/aos-home.old-1122"`、`"$HOME/.stack"`）；他刪完說一聲，agent 把 `workspace-stack-alloc` 那條收掉（`--op progress_delete`）。

## 三、直接關機再開機，接不接得上（R7）

**現在的原型接不上**：kernel 被直接收掉（沒先停）時，名單上的 agent 還記著 running；kernel 再起時原型把它們改記成 **stopped**、寫一行 log，**不會自動叫醒**（`kernlib.py` 的 `load`）。規範允許這樣（kernel 第24條「沒來得及收就死了，自己處理」、第32條「再起時不另外掃」）。這台每天 17:00 關機，要補：

- **做法（實作，不改規範）**：`aos9-up` 起 kernel 之後，把「這次開機被改成 stopped」的那幾隻 `start` 回來（kernel log 有那一行可以認；人自己 `kill` 的不會有這行，不會被誤叫起來）。也可以改成 kernel 自己把它們當 sleeping，交給第 6 步的人選。
- **WSL 每天 17:00 關機當成直接收掉**，不要假設行程收得到 SIGTERM。

要驗的，暫存樹先驗、再拿真的 17:00 驗一次：

1. 起兩個 kernel、各一隻 eca（一隻開著畫面、一隻在答題中），`kill -9` 整群（含 tmux）。
2. 停著的時候寄一封信給其中一隻（應該進 spool）。
3. `aos9-up`：每隻回到 running；`open` 之後是同一個 Claude 對話 id（tmux 關機就沒了，畫面要重開）；停機時的信被收進來、`new_mail` 讓它答；log 沒有 Traceback；沒有「sock 檔還在、連不上」的錯（第32條說留下的照舊留著）。
4. 答題中被收掉的那一輪：照 agent 規範是擱著（`ctl retry` 叫得回），確認它不會一起來就重做、也不會整個不見。

## 四、`wf/` 裡寫死 proto8 的地方（照「打掉重來」重看）

第一版 `grep` 出 140 多個檔（認的字：`AOS_STACK`、`AOS_PARENT_STACK`、`AOS_WS`、`AOS_DAEMON`、`AOS_LLM_KERNEL`、`AOS_CLOCK`、`AOS_KERNEL`、`aos-home`、`notes_path`、`.stack`、`mailbox_*`、`index_view`、`json_get`、`user_send`、`aos-user`、`aos-*` 指令、`$AOS_HOME/knowledge`、`subagent`、`self_state`）。不用交接之後，**變成不用管的**比第一版多：

**甲、程式**

| 檔 | 現在怎麼處理 |
|---|---|
| `wf/tools/compact_reload.sh`＋`tests/test_compact_reload.sh` | 刪了照常（樹外那條路）；R10 只**加** proto9 那條路：有 `AOS_AGENT_SELF` 就用它，筆記路徑放 agent 原始碼夾的 `notes_path`（`aoscall $AOS_AGENT_SELF src` 找得到原始碼夾），「是不是下屬」看 `AOS_KERNEL` 指的是不是一隻 agent。proto8 那條路（`AOS_STACK`、`AOS_PARENT_STACK`）之後順手拿掉 |
| `wf/tools/quiet.py`、`quiet_hook.py`、`quiet_tick.py`、`autoreply_tick.py`＋測試 | **不用管**：proto8 的 hook，樹沒了就沒人叫；凍結，要用再照 hook介面重寫 |
| `wf/public/tools/waitdone/`、`wf/public/tools/fsm-guard/`、`wf/workflows/dispatch/kits/` | **不用管**：proto8 與 agent-fsm 的，凍結 |
| `wf/tree/root/`、`wf/ws/main/def/` | **不用管**：proto8 樹的定義，沒人起它；留著當紀錄（刪要另外問） |
| `wf/tools/commit-request`、`commit_queue.py`、`index_gen.py`、`index_check.py`、`.claude/settings.json` | **不受影響**（見第二節） |

**乙、agent 開場會讀的入口文件**：`AGENTS.md`（10 處）、`wf/workflows/common/rules-card.md`（4）、`common/user.md`（2）、`user/01-說話授權與記憶.md`（3）、`user/03-討論紀錄與規劃.md`（2）、`wf/WORKFLOWS.md`（4）、`wf/workflows/inbox.json`（7）、`dispatch/aos-teams.md`（13）、`aos-teams/01`（3）、`02`（1）、`06-公司WSL活樹與任務書硬規則.md`（12）、`07-預設流程與agent-fsm.md`（9）、`dispatch/README.md`（1）、`dispatch/CLAIMS.md`（2）、`wf/workflows/dev-env.md`（8）、`dev-env/01`（3）、`dev-env/02`（1）、`dev-env/03-換機.md`（99）、`testing.md`（9）、`wf/org/README.md`（3）、`org/chore`（5）、`org/core`（1）、`org/frontend`（6）、`feature-dev/README.md`（3）、`planning.md`（1）、`resources.md`（2）、`team-model/context.md`（1）、`tidy/README.md`（1）、`TEMPLATE.handoff.md`、`TEMPLATE.workflow.md`（各 1）、`common/conventions/01`、`02`（各 1）、`wf/ws/README.md`（3）、`wf/ws/eca-aos/README.md`（1）。

- 第 2 步（刪的時候）：只在 `AGENTS.md` 與規矩卡各加一句「proto8 的樹已拿掉，現在都是樹外」，其他不動——樹外的讀法本來就寫著，不會卡。
- 第 8 步（proto9 裝好）：`dev-env/03-換機.md` 不逐句改，另開一份 proto9 的「每台怎麼設、怎麼起」，舊的那份頭上加一句「proto8 時期，凍結」；其他檔只改指路的那幾句（知識庫入口 → `$AOS_HOME/doc/agent.md`；`mailbox_peek` → `mail_ls`；專區 → `wf/user`）。`aos-teams/03-使用者原話.md`（5 處）是原話，不改。
- 規矩裡兩句要他說了才改：鐵律 2 的「專區回信算授權」（proto9 沒有 `aos-user verify`）與「`eca_main` 轉來的算授權」（`eca_main` 沒了）。在他補之前，授權只認他當面說的話。這兩句第 8 步時再問他，不放進這次的題目。

**丙、參考用的文件**（`wf/public/` 20 份、`wf/advices/`）：第 8 步時頭上加一句「proto8 時期」，用到再改。

**丁、不改的**：`wf/ws/eca-aos/notes*`、`temp/`、各 `reports/`、`inbox/done/`、`session_logs/`（歷史）；`wf/user/`（他的地盤）；`wf/knowledge/code-map*`、`_index.json`、`index_gen_desc.json`（生成物或描述）；`wf/HANDOFF.md`、`progress.json`（活狀態，照常寫）。

## 五、`agent-1207` 要不要搬出 `experiments/`（他沒裁、照推薦）

裝出來的樹裡它叫 `lib/agent-1207/`，agent 平常看不到 repo 的位置，所以搬不搬不影響開始用。搬的代價：安裝程式、`run.sh`、README、洞檔與 thinking 裡幾十處連結要改；第十四輪他說了「夾名不改、不搬」。**照推薦：proto9 開始用之前不搬，用穩一週再搬到 `proto9/aos/`**（裝出來的 `lib/` 跟著改名）。判準：用起來一週內沒有因為原型出事而回頭改大結構，就派人搬。

## 六、aos mcp

**先講結論**：照抄 proto8 自己的 `aos-mcp`（只用 Python 標準庫、在三家 CLI 上實跑過），把後面接的 `aos-tools` 換成 proto9 的 `X agent tools ls -j`／`X agent tools call`；不另外引入現成的套件。排在準備清單第 3 項，跟工具包同時做；接進 eca 原始碼夾在第 6 步。**規範不用改**：eca 第5條已經說 CLI 經 `X agent tools call` 叫工具，怎麼讓 CLI 看到是實作。

**它做什麼**：`aos-mcp X`（X＝這隻 agent 的根），stdio。

| MCP | 對到 proto9 |
|---|---|
| `tools/list` | `aoscall X agent tools ls -j` 原樣轉（tooldef 的 name、description、inputSchema 跟 MCP 一樣） |
| `tools/call` | `aoscall X agent tools call <名>`，參數走 stdin；返回碼 0→結果、4→isError（工具跑了但失敗）、其他→isError（沒跑，附英文原因）。會經過 before_tool hook（擴充 tools-call 第1條） |
| `notifications/cancelled` | 把那次連線整個關掉＝收掉那支工具（擴充 tools-call 第4條） |
| `notifications/tools/list_changed` | 每次叫完再列一次，不一樣就送（`tools add` 之後同一輪就叫得到；proto8 實測過） |
| 同時叫好幾支 | 一則一條執行緒（照抄 proto8 的 `serve.py`）；擴充 tools-call 第3條本來就准 |

**最小要有的工具**＝R2 那 7 支：`mail_send`、`mail_ls`、`mail_show`、`json_get`、`json_ls`、`index_view`、`now`。出哪幾支由 eca 原始碼夾的 `agent/tools/` 決定（每隻可以不同），不是橋決定。第 238 段說工具太多 agent 會亂、prompt 與文件越短越好，所以先只放這 7 支，其他寫進短文件讓它自己跑 shell。

**跟三家 CLI 怎麼接**（`proto8/py/aos/agentlib/cli_mcp.py`、`cli_pi.py` 都實跑過，照搬）：

| CLI | 接法 | 要注意 |
|---|---|---|
| Claude Code（這台 2.1.340） | 起 CLI 時帶 `--mcp-config <這隻的小格>/mcp.json`，內容 `{"mcpServers":{"aos":{"command":"$AOS_HOME/bin/aos-mcp","args":["X"]}}}`；`--allowedTools` 放行 `mcp__aos__*`。畫面（`open`）與 llm 那條路帶同一份 | 不要加 `--strict-mcp-config`，不然他自己設的 MCP（例如 ops-notes 那個 `teamsite`）會不見 |
| codex（0.172.0） | `-c mcp_servers.aos.command=…`、`-c mcp_servers.aos.args=[…]`，**`env` 要明寫**（`AOS_HOME`、`AOS_AGENT_SELF`、`PATH`） | codex 起 MCP server 不帶父行程的 env（proto8 11-11 實測） |
| pi（1.5.2） | 每次起時寫一支一行的外掛 `pi-aos-mcp.mjs`：`pi.registerMcpServer("aos", {...})`，用 `-e` 帶進去 | 綁 pi 的外掛 API，pi 一更新可能就壞；新版 pi 有內建 MCP、也有社群的 pi-mcp-adapter（授權沒查），壞了再換 |

**網路上查到的現成輪子**（12-09）：

| 輪子 | 授權 | 為什麼不選 |
|---|---|---|
| 官方 MCP Python SDK（PyPI `mcp`，含 FastMCP） | MIT | 能用，但要 pip 裝一串相依；原型與安裝程式只用標準庫、裝完不靠外面。協定改版、自己寫的跟不上時再換它 |
| avelino/mcp（Go，反向模式把任何 CLI 變成 MCP server） | MIT | 工具清單寫死在設定檔，沒有「每隻 agent 自己的清單、中途會變」 |
| cli-as-mcp（Python，`command_template` 設定） | MIT | 同上，靜態清單 |
| mcp-commands（Go，把腳本變工具） | MIT | 同上；多一支 Go 執行檔 |
| cli2mcp、CLImax | 沒查到 | 看 `--help` 猜參數，跟 tooldef 已有的 inputSchema 重複 |
| click-to-mcp | Apache 2.0 | 只認 Click／Typer 寫的 CLI |

proto8 的 `aos-mcp`（`proto8/py/aos/apps/mcp/main.py` 380 行＋`serve.py` 100 行）就是我們自己的現成輪子，處理過清單中途變、同時叫、取消、失敗附 stderr 尾巴；proto9 那份預計 200 行上下。它在 repo 的 `proto8/` 裡，刪 `~/aos-home` 不影響照抄。

**邊緣狀況**：X 停了但畫面還開著（例如 kernel 被收掉）時每一支都叫不到，錯誤要寫明「X is not running」；Claude Code 的 MCP 逾時跟工具的逾時（agent 第17條）不一樣長，等很久的工具會被 CLI 先放棄；Claude Code 自己派的子 agent 也看得到這些工具（第八節第 5 條）。

## 七、要使用者裁的題目

`~/aos-home` 什麼時候刪不列成題目：第 243 段他說「我預期就直接沒有aos-home了。我會自己動手刪。」第一版的「甲現在刪／乙試用完再刪」拿掉。給他判斷用的一句：**現在刪少掉的只有那批 eca（他說不帶）和 proto8 的 llm kernel（只有 agent-fsm 在用）**；proto9 裝好前（最快 12-11 早）用直接開的 Claude Code，交件照常；退路沒了，proto9 出事也回不去 proto8。

### 唯一一題：`~/aos-home` 以外 proto8 剩的要不要一起清？

「全都不帶」講的是對話和 eca；下面這幾樣是機器上的設定與殘留，不在 `~/aos-home` 裡，所以問一次。

| 東西 | 推薦 | 不清的後果 |
|---|---|---|
| 殼設定裡 proto8 那段（`~/.zshrc`、`~/.bashrc` 各 7 行） | **清**，跟刪 `~/aos-home` 同一次（第二節開頭第 4 步）；proto9 那段第 7 步再加 | 留著也不會報錯，但 `AOS_DAEMON` 指到不存在的夾；之後裝 proto9 時兩段會打架 |
| `~/.aos/user`（116 KB，proto8 使用者專區）、`~/.aos/stack`（20 KB，舊信箱） | **清** | 沒有程式再用；規矩裡「有專區的機器寄專區」會讓 agent 以為這台有專區 |
| `~/.aos/scratch`（3.7 GB） | **清**，挑沒有測試在跑的時候（先 `pgrep -af 'run.sh\|test.sh\|eca.sh'` 看是空的） | 只佔空間 |
| proto8 llm kernel 的端點名單（`kernel.json`，沒有金鑰） | **不抄** | 抄的話是一份 proto9 讀不了的舊格式；要的名字 `curl localhost:4000/v1/models` 問得到 |
| `~/.cache/aos-commit-queue` | **留著**（commit-request 在用） | — |
| `~/.claude*/projects/`、`~/repo/llm_proxy/` | **不碰**（Claude Code 與 LiteLLM 自己的，不是 aos 的） | — |

- **判準**：以「proto9 用得到嗎」為準——用不到、又不是別的程式的，就清。家機同一套（第二節「家機」）。

## 八、邊緣狀況

1. **直接關機不會自動叫醒**（第三節）：原型把收不到的改記 stopped；`aos9-up` 要補叫，而且要分得出是「被關機收掉」還是「人 kill 的」。
2. **畫面（tmux）關機就沒了**：隔天要重 `open`，必須接上同一個對話 id；Claude Code 認對話是照 cwd 分夾的，工作夾的路徑字串要跟上次一模一樣（連結與真實路徑算不同）。
3. **只在 proto9 裝好時他還沒刪、殼設定那段還在時才有**：殼設定那段只看 `AOS_STACK` 有沒有值，proto9 的 agent 沒有 `AOS_STACK`，Claude Code 的 Bash 讀殼設定時會走進去、`source proto8/env.sh` 把 `AOS_*` 全清、把 `AOS_HOME` 改回 proto8。試用期要先把判斷改成「`AOS_STACK`、`AOS_AGENT_SELF`、`AOS_PROC_SELF` 都沒有」。刪的時候殼設定同時拿掉那段就沒有這個坑。
4. **殼設定換成 proto9 時**：`AOS_HOME` 的意思變了（proto8 原始碼 → 裝出來的那一份），`AOS_KERNEL` 也變了（權限站 → kernel 的根）。proto9 那段不要再 `source $AOS_HOME/env.sh`（裝出來的那一份沒有這支，開新視窗會印錯），proto8 的 `bin/` 也不要放進 `PATH`。
5. **Claude Code 自己派的子 agent 也看得到 aos 的工具**，叫的時候用的是父那隻的身分（`AOS_AGENT_SELF`），可以用父的名義寄信。proto8 用 `tools_sub` 只給唯讀那幾支；先記著，要擋再做。
6. **工具清單中途變**：`tools add` 之後 Claude Code 收 list_changed 會重拿；codex、pi 收不收要實測。
7. **等很久的工具**：Claude Code 的 MCP 呼叫有自己的逾時，跟 agent 的工具逾時（第17條）不一樣長，先到的那邊會放棄、另一邊還在跑。
8. **兩台輪流用**：裝出來的那份與跑起來的樹每台各一份、不跟 git 走。pull 到新的原型之後兩台各自要重裝：**跑著的 kernel 用的是舊的 `lib/`**，建議裝到帶日期的夾、`~/aos9/home` 是連到它的連結，換的時候 `aos9-down` → 換連結 → `aos9-up`（佈局第12條准整棵換掉；安裝程式不收非空的夾，這樣剛好）。兩台的 Claude 對話各在各台，跨台照舊靠 HANDOFF。
9. **清 `~/.aos/scratch` 會打斷正在跑的測試**：`run.sh`、`install/test.sh`、`eca.sh` 都把暫存放那裡；清之前確認沒有在跑。第十四輪今天在跑，**今天不要清這一夾**。
10. **家機原型 3 項紅**：14.8 與 17.1 都是拿 `ls -A` 的輸出跟 `.sock kernel log state` 這種固定順序比，`run.sh` 沒設 `LC_ALL`。家機若不是 `C` 語系，排序會忽略開頭的點、把 `.sock` 排到中間——**比較像語系問題，不像 Python 3.14**（這台是 `C.UTF-8`、沒裝別的語系，沒辦法重現，只是推的）。家機先 `LC_ALL=C ./run.sh` 重跑一次就知道；13.3（log 有 Traceback）要看那份 log。
11. **效能有沒有變好要有證據**：他換的理由是 proto8 太慢。今早 proto8 沒起時 load average 是 0.47（昨天樹在跑時常在 20 以上）；第 7 步試用時記一次 proto9 跑著、閒著時的 load average 與 aos 行程的 CPU，跟這兩個數比。
12. **蒐集交 agent-fsm 的規矩做不到**：試用期不要不經 CLI 的 agent；`user.md` 那條「蒐集先給 fsm gpt、掛不起來才由 sonnet 補位」之後實際上都是 sonnet 補位。要不要改寫，第 8 步時問他。
13. **授權來源**：proto8 的使用者專區與 `eca_main` 都沒了之後，授權只認他當面說的話；題目放 `wf/user`（他 11-23 說過沒有專區就放那裡）。
14. **17:00 關機的時間窗**：第 7 步要跨一夜；背景的子 agent 要在 16:30 前交件（`/tmp` 的暫存關機就沒了）。刪 `~/aos-home` 那步只要幾分鐘，什麼時候做都行。

## 九、動手的順序

| 步 | 做什麼 | 誰 | 多大 | 跟誰同時 | 要先點頭／不可逆 |
|---|---|---|---|---|---|
| 0 | （已在跑，別人做）第十四輪剩下的，含原型照基礎通用規範 0.2.0、llm kernel 0.3.0 改。這份只請調度者在 eca 轉接加一樣：起 CLI 時有地方掛 mcp 設定（做不進第十四輪就放第 6 步） | opus | — | — | — |
| 1 | 使用者看這份、答一題 | 使用者 | — | — | **閘一**（開新工作、在 `~/aos9` 裝真的） |
| 2 | 他自己刪 `~/aos-home`、拿掉殼設定那段、第七節那題要清的一起清（第二節開頭四步）；agent 在 `AGENTS.md` 與規矩卡各加一句 | 使用者自己；那兩句 sonnet | 15 分鐘 | 隨時，跟 3～8 都不互等 | **不可逆**；agent 不碰 `~/aos-home` |
| 3 | 最小工具包（R2）：放新夾 `proto9/tool/`（不碰原型夾），從 proto8 抄 `aos` 套件裡用到的幾個模組 | opus | 半天 | 2、4、5 | — |
| 4 | aos mcp（R3）：新夾 `proto9/aos-mcp/`，不連網的測試 | opus | 半天 | 2、3、5 | — |
| 5 | wf：`compact_reload.sh`＋測試加 proto9 那條路（R10，只加不拿，可以先交） | opus | 1 小時 | 2、3、4 | — |
| 6 | 接起來：安裝程式裝進 3、4；`src/eca-claude`（R4）、`doc/agent.md`（R5）、`aos9-up／down`＋殼設定範例（R6）、直接關機後叫回來（第三節）；暫存樹先跑 R7、R9 | opus | 半天 | 等第十四輪、3、4 交件 | 同時只有它在改原型夾與安裝程式 |
| 7 | 裝到 `~/aos9`（建議帶日期的夾＋連結，第八節第 8 條）；殼設定加 proto9 那段；兩個 kernel；一隻全新的試用 eca＋一隻給它派的；跑 R7～R11；當天 17:00 真關機、隔天早上驗 | sonnet 跑檢查＋使用者用 | 跨一夜 | — | 閘一已含；殼設定由使用者改（或他說了才代改） |
| 8 | wf 入口文件改成 proto9 的（第四節乙、丙）；鐵律 2 那兩句與 agent-fsm 那條問他 | opus | 2 小時 | — | 規矩那兩句要他說 |
| 9 | 家機：pull、裝、先查原型 3 項紅（`LC_ALL=C ./run.sh`）、照第 2 步刪（含 `~/aos-home.old-1122/`）、照第 7 步試 | sonnet 查＋opus 修＋使用者 | 一天 | — | 刪檔一樣要他在家機當場說 |

步 3、4、6 都會讓 `proto9/` 多東西，交件照舊走 `commit-request`，訊息中文、註線名。
