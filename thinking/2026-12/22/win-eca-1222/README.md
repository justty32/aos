win-eca-1222：調查怎麼在 Windows 的 aos 上原生做出 eca，結論是做得到，先做沒有畫面的版本，再用我們自己的 ConPTY 小程式代替 tmux 做畫面；只調查與規劃，沒改程式、沒裝東西。

## 結論

- **做得到，分兩段。** eca 平常一輪的對話本來就不經 tmux（每輪起一次 CLI，用管線收送，`proto9/lib/agent/eca/ecallmrun.py:13`），這段搬到 Windows 只要補一些小地方（hook 的指令、路徑、鎖），估一兩天。tmux 只管「畫面」那一塊，約 800 行，Windows 沒有 tmux，要換成 ConPTY（Windows 10 起內建的虛擬終端）。
- **畫面推薦自己寫一支小程式（holder）握住 ConPTY**，eca 對畫面只用七個動作（開、在不在、關、讀字、按鍵、接上去看、列行程），holder 照這七個回答；你在桌面開 Windows Terminal 打一行指令就能接上去看、也能從 WSL 接。fable 與 argon 選這條，astra 選先試 psmux（Windows 版的 tmux 仿製品）、不行再寫 holder。我採 holder，psmux 當備案，理由在 [options.md](options.md)。
- **先在 proto9 切一條縫**：把七個畫面動作收進 `ecascreen.py` 一個模組（照 `proto9/spec/impl/py/os.md` 的前例：一族系統差異一個模組），Linux 行為不變；Windows 那邊只要蓋掉這一個小檔，不用整份抄大檔。
- **CLI 先做 Claude Code**（hook、收訊息都靠它，也是你主力），再做 agy（原生跑 `agy acp`，但 `ecaagy.py` 有三個洞要補，argon 指出），codex、pi 後面。
- WSL 的 eca 透過互通去開 `claude.exe`（像現在的 argon 開 `agy.exe`），或 Windows 樹寄信給 WSL 的 eca，只當備案：都不是「Windows 自己的 agent」，WSL 關了就沒有。

## 他裁的（12-22，在 alt 畫面）

四題都選推薦：1. 先出無畫面版，再加畫面（推翻 12-21「不做無螢幕版」）；2. 畫面自己寫 holder，用 pywinpty；3. Windows 的 Claude Code 跟 WSL 同一個訂閱；4. 現在就讓 comp-wsl 排第 0 步實驗。第 1 步的縫（1a）由線 [eca-seam-1222](../eca-seam-1222/README.md) 做。

## 要你裁的（給 alt 擺選項框，一框一題）

1. **12-21 你裁過「eca 在 Windows 維持現狀、不做無螢幕版」（`aos-comp-wsl/plan/win-agent-1221.md:94`），今天要原生做，先出無畫面版可以嗎？**
   - 先無畫面、再加畫面（推薦）：一兩天就有 Windows 自己的 eca 能收信回話，畫面晚一步。
   - 不出無畫面版，等畫面一起做好：照 12-21 的意思，但要多等畫面那幾天。
2. **畫面用什麼做？**
   - 自己寫 holder，用 pywinpty（pip 的現成輪子，不用編譯、不用管理員）（推薦）：Windows 這邊第一次多一個第三方套件（現在全是標準庫）。
   - 自己寫 holder，只用標準庫（ctypes 直接叫 ConPTY）：不加套件，多花一兩天。
   - 裝 psmux（winget）：能沿用 tmux 的寫法，但要 PowerShell 7，Store 版的 pwsh 會跑出 job 的管控，指令相容性沒驗過。
3. **Windows 上的 Claude Code 用哪個帳號？** Windows 的 `%USERPROFILE%\.claude` 已經在（沒讀裡面）。
   - 跟 WSL 同一個訂閱（推薦先這樣試）：不用另外登入，但五小時額度跟 WSL 所有 eca 共用。
   - 另一個帳號：額度分開，要你登入一次。
4. **什麼時候開工、准不准在 Windows 上跑程式做實驗？** 第 0 步四個實驗（[plan.md](plan.md)）要在 Windows 跑 `claude.exe`、Python，由 comp-wsl 或 Windows 的 opus 在暫存夾、用 haiku 做。
   - 現在就讓 comp-wsl 排第 0 步（推薦）：實驗結果決定第 2 題的細節，最省。
   - 等 aos-comp-wsl 那邊手上的 AOS_COMMIT 換版做完再開。

## 照前例我自己定的

- Windows 的程式歸 comp-wsl（`aos-comp-wsl`），照它的做法：釘一個 AOS_COMMIT、aos 的檔原樣取、Windows 的同名檔蓋掉；Windows 的 opus 寫、comp-wsl 審（前例 `3f11444` win-wca）。proto9 的縫、spec 由 aos 的線做。
- 畫面開著時，沒有可用的收件口就**擋下來、等畫面關了再跑**，不往輸入框貼字（照 codex、pi 現在的做法，`proto9/lib/agent/eca/ecallmscreen.py:31`；astra、argon 都這樣選，fable 原本想貼）。
- Windows 版 eca-kernel 還沒搬之前，給了 `--eca-kernel` 就**拒絕**，不默默略過（不讓限額悄悄失效；astra、argon 選這個）。
- hook 的指令寫成直接叫 `python.exe 檔名`，Git Bash 與 PowerShell 都能跑；Windows 已裝 Git（`C:\Program Files\Git` 在），不必再裝。guard、steps 先不搬，在 Windows 上要開 block 模式就拒絕起。
- 所有管線、檔一律 UTF-8（Windows 是 cp950，argon 提醒）。
- 你說 Windows 的樹要「繁茂一點」、重的工作會慢慢搬過去：原生 eca 正是讓 Windows 樹自己能跑 Claude Code 的那塊，所以主線走原生、不走 WSL 橋。

## 這條線怎麼做的

- 蒐集：四隻 sonnet 平行查（eca 要什麼、Windows 移植現況、ConPTY 等技術、相關的線與你的裁決），整理成 [work/facts.md](work/facts.md)。
- 設計：fable、astra 各寫一份（[work/design-fable.md](work/design-fable.md)、[work/design-astra.md](work/design-astra.md)；astra 沒權限寫 repo，它的回覆由我原樣存檔），argon 短審一輪（[work/review-argon.md](work/review-argon.md)）。三隻都先看過沒人在用、用 goal set 派、做完 goal clear。
- 沒跑 Windows 程式、沒碰活樹、沒改 aos-comp-wsl；只從 WSL 看了 `C:\Program Files\Git` 與 `.claude` 夾在不在。
- 沒驗的：Windows 的 Claude Code 有沒有收件口（Linux 上是 `CLAUDE_CODE_MESSAGING_SOCKET`），psmux 的指令相容性，ConPTY 下接上去看時會不會整個重畫；都排在第 0 步。

檔：[options.md](options.md) 各條路的比較與 eca 對主機的需求，[plan.md](plan.md) 步驟。
