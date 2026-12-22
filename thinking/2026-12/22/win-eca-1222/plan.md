win-eca-1222 的步驟：Windows 原生 eca 從實驗、proto9 的縫、無畫面版、到畫面，每步改哪個 repo、怎麼驗。

開工要你點頭（README 第 4 題）。`E/` 指 `proto9/lib/agent/eca/`。全部在暫存夾、用 haiku；WSL 上要跑整套測試時照 12-22 的規矩包 `flock ~/aos/scratch/fulltest.lock`。

## 第 0 步：四個實驗（Windows，comp-wsl 或 Windows 的 opus，不改任何 repo）

- E1：從 Python 的 Popen 起 `claude.exe -p --output-format stream-json`（haiku），一來一回、中途取消後行程整棵收掉。證明無畫面那段能跑。
- E2：起 `claude.exe` 帶一個只把環境變數與 shell 印到檔的 SessionStart hook，不叫模型：看 Windows 上有沒有收件口（`CLAUDE_CODE_MESSAGING_SOCKET`）、是什麼形狀（named pipe？），hook 跑在 Git Bash 還是 PowerShell。決定「畫面開著時送話」能不能做。
- E3：psmux 能不能照 eca 要的七個動作做（私人伺服器、開、讀字、按鍵、接、關、收乾淨）。要裝 psmux，看第 2 題的裁決；沒准就跳過。
- E4：約 60 行的 pywinpty 小程式起 `claude.exe`，晚一點接上去看會不會整個重畫、改大小、等 `start` 之後再送字會不會被吃掉，跑一輪 haiku。

驗：每個實驗一頁結果，寫在 `aos-comp-wsl/plan/`。

## 第 1 步：proto9 切縫（aos 的線，Linux 行為不變）

- 1a 七個畫面動作收進 `E/ecascreen.py`：`E/agentecaopen.py`、`E/agentscreen.py`、`E/claude/ecausage.py`、`E/eca-a2a/ecaa2aesc.py`、`E/agenteca.py` 改叫它。
- 1b hook 與 MCP 的指令由一個函式產生（`#!` 的檔前面接直譯器），含 `E/ecaagy.py:41` 的 MCP。
- 1c 三處「`/` 開頭才算絕對路徑」收成一個檢查。
- 1d 檔鎖收進一個模組；events.jsonl 每次讀重開（Windows 上開著的檔不能被改名蓋掉，`E/eca-a2a/ecaa2aevents.py:83`）。
- 1e 收件口的送法依位址形狀選（`E/eca-a2a/ecaa2awire.py:46-62` 的 `deliver`）。
- 1f agy 的 `Acp` 改走 `ecallmrun.spawn`、取消時收整棵（`E/ecaagy.py:66,126`，argon 指出現在只殺 `agy.exe`）。

驗：`proto9/test/eca/` 照舊全過；新增一個檢查：除了 `ecascreen.py`，eca 夾裡沒有別處叫 `tmux`。誰做：opus 帶隊，寫程式給 sonnet（或照當時的派工規矩），opus 審。

## 第 2 步：Windows 無畫面版（comp-wsl，`aos-comp-wsl/win-eca/`）

- 換 AOS_COMMIT 到含第 1 步的那版；`eca-llm` 的開頭（`E/eca-llm:21` 假設 unix 的根）、MCP 的叫法、磁碟代號路徑補好；全程 UTF-8。
- `open` 先拒絕（像 agy，`E/agentecaopen.py:42`）；給了 `--eca-kernel` 也拒絕。
- 驗：一支假的 stream-json CLI（接續、插話、取消後整棵收、中文），再一輪 haiku 真跑、能接續上一輪。

## 第 3 步：Claude Code 的 hook 與 agy（comp-wsl）

- eca-a2a 的 hook 在 Windows 跑：`setsid -f`、`/proc` 祖先、flock 換掉；session 追蹤要有。guard、steps 先不搬，block 模式要開就拒絕起。
- agy 原生跑 `agy acp`；先試兩個 agy 同時跑（Windows 一隻、WSL 的 argon 一隻）會不會互相打架。
- 驗：hook 的事件重播（逾時、`/clear`、同時進來）；一輪 haiku 加接續；agy 一輪。

## 第 4 步：畫面（comp-wsl）

- holder `eca-screen`：握 ConPTY，在 `X/eca/screen/.sock`（pointer file）回答七個動作；接上去看時強制重畫；Ctrl-] d 離開；關＝ClosePseudoConsole、等 5 秒、收 job。
- holder 放哪個 job 要寫清楚（argon）：建議自己一個 job，agent 掛了由 agent 起來時收掉遺留的畫面（照 `E/agentscreen.py` 現在對 tmux 的做法）。
- `eca-attach` 在 Windows Terminal 與 WSL 都能接。
- 驗：一支假的終端程式（中文、接兩次、Esc、關後沒有遺留行程），再真的 Claude Code 開一次畫面、你從桌面接上去看。

## 第 5 步：畫面開著時送話（comp-wsl，看 E2）

- E2 找到 named pipe：照它的格式實作 `deliver`，要有收據與回答的對應。找不到：維持擋下，畫面關了再跑。

## 第 6 步：規範（aos）

- `proto9/spec/agent/eca/impl/` 加「The Windows implementation」一節（照 `proto9/spec/proc/ns/impl.md:35-48`），`main.md:17` 那句改成也說 Windows 原生的做法。

## 之後

讀字與 /usage（要 pyte）、Windows 版 eca-kernel（take 改走 pointer file、用量改讀 job）、guard、steps、codex、pi。照 12-21 的長期裁決（`aos-comp-wsl/plan/win-agent-1221.md:93`），跑穩後把 Windows 的分支併回 aos 的共用模組。
