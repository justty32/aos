# wf/tree：`.stack` 那棵樹的定義（子 daemon，不帶時鐘，只帶清道夫）

← [wf](../)｜規劃：[02-規劃 線 5](../../thinking/2026-11/22/工作區與stack-1122/02-規劃.md#線-5根那份小定義進-repo)

`root/` 是 proto8 那一代 repo 那棵（表上 `repo-aos`）那台 daemon 的定義（資料夾名字叫 `root`，但它不是根，是掛在上層根底下的子 daemon；使用者 11-23「repo aos這個樹會變成~/aos-home底下的一個proc」）：表上只有 `_sweeper`，agent 之後用 `aos-agent ctl add` 掛上去（表上存相對 `.stack` 的路徑）。`.stack` 被 git 忽略、每台各有各的，不跟著 git 搬（使用者 11-23）；這份定義跟著 git 走。llm kernel 與權限站**不在這裡**，各台自己跑、放在 repo 外（使用者 11-22 決定 E）。

`AOS_LLM_KERNEL`（公司那台另有 `CLAUDE_CONFIG_DIR`）記在上層那一列（`repo-aos`）的環境值裡，子 daemon 傳給底下每一隻。**鐘只在上層的根**：`AOS_CLOCK` 由上層傳下來，所以這份定義沒有 `_clock` 那列、`.env` 不設 `AOS_CLOCK`（使用者 11-23「可以拿，不用馬上重啟」）。

**這份定義不能單獨起成一台根**：單獨起照樣起得來、不印任何警告，但底下的 agent 拿不到 `AOS_CLOCK`，on_clock hook（收信通知 mail_notify、context 收尾 context_wrap 等）都不跑。更容易看錯的是起過舊定義的 stack：表上留著的舊 `_clock` 列會被接回、照樣每秒寫 `.stack/clock`，看起來鐘在走，agent 還是拿不到。

- **真的得臨時單獨起**：改起範本 `daemon-root`（它自己帶鐘），殼裡先 export 好 `AOS_LLM_KERNEL`：`cd ~/repo/aos && env -u AOS_DAEMON -u AOS_STACK -u AOS_CLOCK aos-exec --stack <repo 那棵的 stack> "$AOS_HOME/templates/daemons/daemon-root"`（底下拿得到 `AOS_CLOCK`）。殼裡忘了 export 的話，範本 `.env` 那行預設會把 `AOS_LLM_KERNEL` 指到 `../llms`，agent 問腦就一直等。
- **已經掛在上層根底下的那台**別單獨起（會 `DaemonExists`，或在上面的根沒開時起成一台沒帶 alt 帳號、也沒鐘的獨立根）。
- **舊的 `_clock` 列要自己拿掉**：daemon 只在起來時讀一次 `daemon.json`，表上已有的列照記錄接回，所以改了定義、重起都不會讓它消失。下 `aos-daemon-ctl -d <repo 那棵的 stack> rm _clock` 一次就好（不用重起；拿掉後重起也不會回來）；留下的 `.stack/clock` 不再更新、沒人讀。

## 跟範本 `proto8/templates/daemons/daemon-sub` 的差異

它跟子 daemon 範本 [`daemon-sub`](../../proto8/templates/daemons/daemon-sub/README.md) 設定一樣（`daemon.json` 只有 `procs_requests` 與同一列 `_sweeper`，`.env` 只設 `AOS_HOME=${AOS_HOME}`，`_entry` 同一行 argv），差在：

- `.env`：第一行寫明是 `repo-aos` 那一列；多三行註解：`AOS_LLM_KERNEL` 從那一列的環境值來、故意不給預設（那一列忘了帶時，agent-fsm 第一次問腦就停下，`procs/<名>/stderr.txt` 寫 `agent-fsm: error: LlmKernelMissing AOS_LLM_KERNEL is not set …`，不會指向不存在的資料夾默默一直等）、不要在這裡設 `AOS_KERNEL`（權限站是各台的）。
- `daemon.json`：展開排版，說明句寫明是 repo 那棵。
- `_entry`：說明句寫明它是上層根表上 `repo-aos` 那一列。
- 沒有範本的 `README.md`（這份就是）。

## 忘了 export 之後怎麼救

`AOS_LLM_KERNEL` 沒傳到時，agent 連續三次一起來就退出，表上會變成 `stopped`（原因欄只寫 `RunFailed … not restarting again`，代號要看它的 `stderr.txt`）。補上（上層那一列的 `--envs AOS_LLM_KERNEL=…`）、重起之後，它**不會自己醒**，要再下一次 `aos-agent -d <repo 那棵的 stack> ctl start <名>`；起來後先前排隊的問題會照樣答。
