win-eca-1222 的比較：eca 對主機要什麼、Windows 有什麼可以代替，以及各條路的得失。

## eca 對主機要什麼（Windows 有沒有）

以下 `E/` 指 `proto9/lib/agent/eca/`。

| eca 用到的 | 在哪 | Windows 原生 | 代替 |
|---|---|---|---|
| tmux 私人伺服器、開、關、接、讀字、按鍵 | `E/ecascreen.py:15-54`、`E/agentecaopen.py:97`、`E/agentscreen.py:41-103`、`E/claude/ecausage.py:129-149`、`E/eca-a2a/ecaa2aesc.py:71` | 沒有 | ConPTY（自己的 holder 或 psmux） |
| unix socket（aos 請求、eca-kernel 的 take、Claude Code 收件口） | `proto9/lib/base/req/aos_serve.py:167`、`E/kernel/ecakconn.py:35-44`、`E/eca-a2a/ecaa2awire.py:46-62` | Python 沒有 AF_UNIX（CPython issue 77589 還開著） | aos 已有：`.sock` 寫成 `tcp 127.0.0.1:<埠> <密碼>`（`aos-comp-wsl/win-proc/aosnet.py`）；Claude Code 收件口在 Windows 長怎樣不知道，要實驗 |
| 訊號、行程群、`/proc`、pidfd | `proto9/lib/base/req/aos_kill.py:46-140`、`E/kernel/eca-run:60-104`、`E/eca-a2a/eca-a2a-hook:47-57` | 沒有 | 已有：job object，關掉就整棵收（`aos-comp-wsl/win-kernel/kernjob.py`、`win-fsm/aos_kill.py`） |
| cgroup 量用量 | `E/kernel/ecakspawn.py`、`ecakmeasure.py` | 沒有 | job object 的 CPU 時間與記憶體高峰 |
| flock、`setsid -f`、`O_NOFOLLOW`、SIGALRM | `E/eca-a2a/ecaa2aevents.py:90`、`E/claude/ecaclaude.py:81`、`E/guard/eca-guard-hook:195` | 沒有 | Windows 檔鎖、hook 自己脫離、執行緒計時 |
| `#!` 腳本當指令 | hook 與 MCP 的指令（`E/eca-a2a/ecaa2aset.py:47-74`、`E/ecaagy.py:41`） | 不能直接跑 | 寫成 `python.exe 檔名` |
| 路徑以 `/` 開頭才算絕對 | `E/eca-a2a/eca-a2a-hook:74`、`E/guard/eca-guard-hook:57`、`E/kernel/eca-run:39` | `C:\` 會被拒 | 一個共用的檢查 |

不綁主機、可以原樣用的：一輪的流程（`ecallmturn`、`ecallmstream`、`ecaargv`、`ecamedia`、`ecainterject`），eca-kernel 的排隊與判定，agent 本體（跟 fsm 同一個 `agent.Agent`，Windows 的 fsm 已經在跑）。

規範那邊：`proto9/spec/agent/eca/impl/main.md:17` 寫標準 eca「只在有 tmux 的地方跑」，但那頁本來就說另一種 eca 可以用別的方式留畫面；照 `proto9/spec/proc/ns/impl.md:35-48` 的樣子加一節「The Windows implementation」就好，不用改 eca 本身的規範。

## 各條路

| 路 | 能做到 | 做不到、會壞 | 工 | 風險 | 誰做 |
|---|---|---|---|---|---|
| (a) Windows 原生 eca，畫面用自己的 ConPTY holder（**推薦**） | Windows 樹自己的 agent，在 job 與沙盒裡，WSL 關了也活；桌面上看得到畫面；能用 PowerShell 與 Windows 的工具 | 頭一段沒畫面；收件口要看實驗；/usage 讀字要等 pyte 那步 | 無畫面一兩天；畫面約三四天；proto9 的縫一天 | ConPTY 接上去看的重畫、第一次送出被吃掉（別人踩過） | comp-wsl（Windows 的 opus 寫）；縫由 aos |
| (a') 同上但畫面用 psmux | 沿用 tmux 那套寫法 | 要 PowerShell 7，Store 版的 pwsh 跑出 job；會設 `TMUX`；`-L`、`capture-pane -e`、`send-keys -l` 沒驗過 | 若全相容最省 | 一個指令不相容就要分岔 | 同上；裝 psmux 要你點頭 |
| (b) eca 留在 WSL，經互通開 `claude.exe` | 現在的 argon（開 `agy.exe`）就是這樣，只有管線那段能用 | hook 在 Windows 跑卻拿到 Linux 路徑；畫面仍是 WSL 的 tmux；不是 Windows 樹的 agent | 小 | 路徑轉換的坑（`E/ecaagy.py:34-50` 的 wslpath） | aos |
| (c) eca 留在 WSL，Windows 樹寄信過去 | 今天就能用、不花工 | Windows 的工具用不到；WSL 關了就斷 | 零 | 無 | 無 |

我選 (a)：你要的是「在 Windows 實現」，而且 Windows 的樹要長大、重的工作要搬過去；(b)(c) 都把 agent 留在 WSL。holder 勝過 psmux 的理由（fable、argon）：eca 只要七個動作，自己寫小；CLI 留在我們的 job 裡，環境與目錄直接交給 CreateProcess，不必學 tmux 的 `env -u` 那套（`E/agentecaopen.py:88-97`）；psmux 的伺服器會跟 job 的「關了就全收」打架。astra 的意見（先試 psmux）收成第 0 步的實驗 E3：一小時就知道相不相容，相容又比較省，再回頭問你。

## 你在 Windows 上會多得到什麼

- 桌面上一個 Windows Terminal 視窗，看得到 eca 裡的 Claude Code 在做什麼，可以直接打字（接上、Ctrl-] d 離開）。
- eca 能用 PowerShell、Windows 的程式與檔（Windows 的 fsm 已有 powershell 工具，`aos-comp-wsl/win-fsm/README.md:82-94`）。
- WSL 沒開時 Windows 樹也有一隻會寫程式的 agent（模型的錢仍看帳號，見 README 第 3 題）。

帳號與額度：Windows 的 `claude.exe` 若登入同一個訂閱，跟 WSL 的 eca 搶同一個五小時額度；agy 也一樣，Windows 與 WSL 的 argon 共用 `%USERPROFILE%\.gemini\antigravity-cli` 與背景伺服器（argon 提醒）。實驗一律 haiku、暫存夾。
