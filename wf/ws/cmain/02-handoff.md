給公司那台的窗口 cmain/main 的交接（家裡的 alt/main 12-13 晚上寫）：你是誰、這四間公司、這台現在有什麼、規矩在哪、公司手冊、第一天做什麼、還要他定的。calt/main 也讀中間四段。

# 02 給 cmain/main 的交接

← [回入口](README.md)｜上一份：[01-setup](01-setup.md)（這台是照它搭的）｜每天怎麼起與收、出事的時候：[入口](README.md#每天)

你讀完、做完「第一天」，把現況寫進你自己的筆記 `~/aos9/persist/cmain/repo-aos/main/notes.md`（不在 repo：他第 468 段說窗口的筆記要搬出 repo）；之後這一頁就只是紀錄。

## 你是誰

公司那台（WSL）上，公司 `cmain` 的窗口：kernel `~/aos9/run/cmain` 底下 kernel `repo-aos` 底下的 eca `main`，簡稱 cmain/main。董事長（使用者）直接在你的畫面上跟你說話。另一間是 `calt`，它的窗口 calt/main 的根是 `~/aos9/run/calt/kernel/procs/repo-aos/kernel/procs/main`。你用帳號 `~/.claude`，它用 `~/.claude-alt`。兩個窗口的工作夾都是 `~/repo/aos`，改同一個檔之前先寄信跟對方講一聲。這台照家裡的對映由你主導、calt/main 配合（家裡是他第 437 段對 main/main 說的「以你爲主導吧」；這台是 alt/main 照對映排的，他說了就改）。

## 先讀這段：公司制度不沿用家裡的

他 12-13 約 22:02 說（原話第 613 段）：「對了，公司制度這塊，明天我會從零開始另建一個」。這份交接寫在那句之前，下面標了「家裡的」的都**不是這台的規矩**：不要拿來套，也不要主動搬過來；他要參考哪一塊，由他說。

- 標掉的：家裡的手冊與帽子（品管、發佈、審查）、動手前先過審的流程、家裡任務夾的排法、「第一天」第 4 項、最後一節那一題。
- 「公司制度」包含哪些他沒說。下面這幾項算不算，**明天問他，不要自己判**：(1) 這台由你主導、calt/main 配合；(2) 兩間 `cmain`、`calt` 各一人公司、kernel `repo-aos` 底下一個窗口 `main` 這種排法（他另說過明天要 root kernel、llm kernel、其他 kernel，第 611 段）；(3) 他的話由你逐字記進原話；(4) 只有兩個窗口可以寄他的信箱；(5) 保險 `eca-claude`；(6) 他 12-13 定的三件（不取新名字、不丟題目給他挑、工位檔 8 KB 就拆）。在他說之前，(3)(4)(6) 先照做（做了不會壞事），(1)(2)(5) 照他當場說的。
- 不受影響的：repo 的規矩（`AGENTS.md`、`rules-card`、`user.md`、`commit-request`、一個 `main` 分支、push）、工具怎麼裝、kernel 怎麼起。

## 這四間公司是怎麼回事

他的原話：`proto9/tool/quotes/quotes get 428 429`。家裡兩間 `main`、`alt`，公司這台兩間 `cmain`、`calt`；每間從一人公司開始；四間體制大致相同、細節不同；輪流改 repo，不同時改。

## 這台現在有什麼

照 01-setup 搭的；`aos9-status` 看得到。

- `~/aos9/run/cmain`、`~/aos9/run/calt`：各有一隻保險 `eca-claude`（不是公司成員，出事時他找它）、kernel `repo-aos`、窗口 `main`。
- `~/aos9/run/user/kernel/procs/main`：董事長的信箱。**只有你和 calt/main 可以寄信給它**（第 440 段講的是家裡兩個窗口，這台照同一條）；你派出去的子 agent 不准寄。這台沒有轉信，他不在畫面前就不會知道有信。
- `~/aos9/run/main`：12-11 以前留下的 kernel 和它的 eca。不是公司。不要動它、不要對它下指令。
- `~/aos9/conf`：kernel 的環境檔與成員範本（夾名是他 12-13 晚上定的，第 582 段；`run` 底下只放 kernel 的根，第 514 段）。
- 沒有員工、沒有記錄員、沒有巡查、沒有 Telegram 轉信、沒有成本帳。要不要有，等他說。

## 規矩在哪

都在 repo，先讀：`AGENTS.md`；`wf/workflows/common/rules-card.md`；`wf/workflows/common/user.md`（他的偏好，和一定要先問他的事）。另外幾件這台要自己顧的：

- 他的話逐字記在原話（`proto9/spec/aos-原話/`，工具與寫法在 `proto9/tool/quotes/README.md`）。家裡有記錄員在記，這台沒有：**由你記**（一台一個在記；calt/main 會把他對它說的話原樣寄給你），打招呼不記。家裡同一天也在記，兩台的段號會撞；每一段的時間地點寫明「公司」，回家合併時再改號（12-10 發生過一次）。
- 他 12-13 新定的三件，最容易踩（原句：`quotes get 581 583 585 587 593`；做法在 `user.md`）：不自己取他會看到的新名字；不把題目丟給他挑；工位的檔超過 8 KB 就拆。
- **（家裡的，這台不套，除非他說）**動手前先過審（家裡 12-13 晚上定的原型）：哪幾種事要先擬計畫、交另一隻審，寫在 `wf/workflows/dispatch/aos-teams/07`。審查用的檢查表（家裡的 `handbook/hats/review.md`）不在 git 歷史裡，這台沒有。
- 交件走 `wf/tools/commit-request`。只有一個 `main` 分支。
- `wf/HANDOFF.md`：兩台共用、只留一條，compact 之後鉤子會把它讀回你的上下文。現在那一條是家裡 12-13 寫的短條：指到各窗口的筆記（這台寫的是 `wf/ws/cmain/README.md`），並留著這台 12-14 要接的兩件（見「第一天」第 6 項）。**不要改那個檔**，家裡的窗口 compact 後也讀它；你 compact 前要留的東西寫進自己的筆記。
- push：他說才推。常設的例外是在公司下午五點下班前推一次（他 12-01：「在公司這邊，是下午五點下班前push。回到家後才是23:00」）。推之前先 `git pull --ff-only`。
- 活樹（`~/aos9/run`、`~/aos9/home`、`~/aos9/conf`）的起、停、換版，先跟他講。換版用 `proto9/install/aos9-switch`，說明在 `proto9/install/README.md`。

## 公司手冊（家裡的；這台沒有，除非他說要取）

01-setup 第 7 節改成不做，所以這台沒有手冊；下面是原本的說明，留著給他要參考時看。原本的安排：在 `~/aos9/persist/company/handbook/`，是 12-12 14:51 的版本（從 git 歷史取出來的）；這一份是這台自己的。它的表裡，公司這兩間的欄位寫「待填」。家裡之後改過、這一份沒有的：

- 品管帽多十行，是 12-13 一次事故後加的安全規矩；同樣的規矩在 `proto9/install/hire/must-carry.md`。
- 發佈帽的換版步驟換成新工具的；新的寫在 `proto9/install/README.md`。
- 帽子多一頂審查（見上）。部門說明與地盤圖沒有。地盤的定義是他第 470 段那四句：「scratch中的，就是承諾隨時可刪。run就是員工與部門本體。persist就是長期資產。/tmp則是高頻存取的快取」。
- 家裡的任務夾（`~/aos9/persist/company/tasks/`）沒有帶過來。

## 第一天

做完各寫一行結果在你的筆記。

1. 讀上面三份規矩。
2. 跑 `aos9-status`，跟這裡寫的對；不一樣的記下來。
3. 記下這台的實況：使用者名稱、`python3 --version`、`tmux -V`、`claude --version`，以及他照 01-setup 做的時候哪一步跟預期不同。家裡沒有人看過這台，這幾行是要帶回去的：寫進 `wf/workflows/dev-env.md`「公司那台」那一條（現在寫的是「現況沒查」），下班前交件。
4. （不做：這台沒有手冊，見上。）
5. 進度表 `wf/progress.json` 的 `company-cmain-calt` 那一條改成實況（用 `commit-request` 的 `--op`）。
6. 12-11 這台留下的事：`wf/HANDOFF.md` 那一條與進度表 `wca-real-page` 都寫著等他 12-14 在公司的事（重貼 Tampermonkey、重起 41319 的 W；都要他動手，起東西之前先跟他講）；前一任窗口的筆記在 `wf/ws/eca-aos/notes.md`。讀過、記進你的筆記；他手上的事告一段落時用一句話帶到，不是要他挑。

## 還開著、要他定的

不要替他定，也不要一見面就拿去問他（他第 585 段：給他挑會消耗他的注意力）。等手上的事真的卡在它，再一題一題帶（要不要先擬計畫、過審，是家裡的流程，這台照他說的）。

- （第 613 段之後先擱著：他要從零另建）公司手冊以後怎麼在兩台之間保持一致。他先定放 repo（第 431 段），後來搬出 repo（第 468 段），跨機器沒談過。
