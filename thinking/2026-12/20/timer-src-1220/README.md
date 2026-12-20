Line timer-src-1220: an agent's source folder may carry its timers in a file, applied again at each start; spec, code and a test in proto9, and how chores would carry its three clocks this way.

# timer-src-1220

依據：他 12-20「timer這塊我覺得OK，直接在src那邊添加也挺好。」（窗口的提案：source folder 帶一份 timer 檔，agent 起來就照它掛鐘，換版、重建後沒人要再貼 timer 那幾行，改檔就改鐘）。JSON 照他當天的原則「只精簡到留下最必要的，剩下的全部都可選，並且json內想寫啥就寫啥」。

## 定了什麼

細節與前例在 [design.md](design.md)。一句話：`S/agent/timer/timers.json`（鍵＝timer 名，必要只有 `"run"` 與排程 `every`／`after`／`at`，其他鍵隨便寫），timer 每次起來、ready 之前按名字套一次；同定義的原封不動、改了的換掉、檔裡沒了的移掉、手加的留著（同名被檔換掉）；`ls -j` 多 `"source"`。新的對外名字：`timers.json` 這個位置、鍵 `"run"`、`ls -j` 的 `"source"`（其餘鍵沿用 `add` 旗標與 `ls -j`）。

## 改了哪些

規範（英文）：`proto9/spec/agent/timer/main.md`（新規則「Timers from the source」，「timer is carried on」加一句例外）、`main-detail.md`（格式表、例子）、`impl.md`（`timerproc X S`、`"source"`）、`readme.md`、`proto9/spec/agent/main/restart.md`（例外一行）。

受影響的中文頁（沒跑 spec-zh gen，中文樹另一條線要拿出 repo）：`proto9/spec-zh/agent/timer/{readme,main,main-detail,impl}.md`、`proto9/spec-zh/agent/main/restart.md`。end-check 因此會說 timer 三頁的標題數跟中文對不上，這是預期的。

程式：`proto9/lib/agent/timer/timersrc.py`（新）、`timerproc`（`timerproc X [S]`，ready 前套檔、警告送 agent 的 status）、`agenttimer.py`、`timercmds.py`（`ls -j` 的 `"source"`）、README。

## chores

提案在 [chores.md](chores.md)：`~/repo/aos-private/chores-wsl/`、`chores-home/` 兩個 source folder，`agent/timer/timers.json` 帶三個鐘，每台不同的路徑用 `AOS_CHORES_WINDOW`、`AOS_CHORES_TREE`、`AOS_CHORES_OUT` 在 `kernel exec --env` 給。夾名、位置、三個變數名要他點頭；活樹沒動。

## 驗證

- 新 fit builder `proto9/test/fit/tree-agent-timer.sh`（只有 need，沒新物件）15 條：起來就有檔裡的鐘、相對目標接成絕對、壞條目在 status、到點真的跑；改檔重起後拿掉的消失、只改 note 的那條 next 不變、執行中 rm 的回來、同名手加的被換成檔裡的、其他手加的留著；檔壞掉重起清單不動、status 有警告。
- 另在暫存樹手驗：檔裡同名那條加不進去（過去的一次性 at）時，手加的那條留著，status 一行警告。
- `proto9/test/run`：463 過、0 不過（暫存樹 `--overlay-changed`）。end-check 只剩 timer 三頁跟中文的標題數對不上（預期，中文沒重產）。

## 還沒做

- `proto9/spec/agent/source.md` 的 Folder layout 該加一行 `S/agent/timer/timers.json`（指到 timer 的「Timers from the source」）：那檔被 llm-from-1220 claim 著，本線沒動，等它放掉再補。
