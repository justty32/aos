# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 午 14:23（公司 WSL，頂層，Fable 5.2，**aos 體系裡的 `eca-claude` session**，`~/aos9` 的 `home-20261209d`）——下午這一批全交了、沒有 agent 在跑；repo 的程式比他裝著的新一版，還沒重裝

**一句話**：他 13:44 在 aos 體系裡開了這個 session（開場逐字：「…事情盡量交給agent做(大部分時候你就直接用claude task subagent)，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。並且用繁體中文跟我說話。」），說「能派的就先派，需要深入討論的就先放著」（第 286 段）。派了三條線，中途他又裁了幾件（第 287～291 段），都做完交了。

**這一批交的（都報過他了，都沒 push、沒裝進 `~/aos9`）**
1. 規範（線 `p9-shell-spec-1209`）：新檔 `proto9/spec/aos/tool-shell.md`「aoscall介面」0.2.0（`0e22b7c32`、`1d5baa478`；變數定名 `AOSCALL_PREFER`）；eca 0.8.0（`280e3ceda`、`31ba8a506`、`3788154c7`）：第1條＝每個畫面開在自己的一台 tmux 伺服器（名字＝畫面名，`tmux -L xxx attach -t xxx`）、`-a` 接上是呼叫端做的事、不在終端機上叫 `-a` 不接也不開畫面。還開著的洞：203（`.exec` 根裡打錯字照轉）、204（沒在跑的 agent 補不出 `say`／`ask`）、205（只做 zsh）。
2. 程式（線 `p9-catchup-1209`，回報 `wf/ws/eca-aos/p9-catchup-1209/for-dispatcher.md`）：`af2d0e871`、`48d1818cf`。待辦清單的原型小項大多第十五輪就做了；這次：工具名字兩處補檢查、`aos9-up --help`、`tests/shell.sh` 掛進 `run.sh`、`AOSCALL_PREFER` 改名（可 export）、eca 畫面一個畫面一台 tmux（`aos9-down` 整台收、不碰他平常那台）、**`eca open -a` 真的能接上**（`aoscall` 認最後一個字是 `-a`／`--attach` 且在終端機上；tmux 裡自動畫中畫；程式在 `ecalib.attach`）、aos 那台前綴鍵 Ctrl-a、刪 `install/test.sh` 1.6 與 2.3b。三套測試 1583／0、110／0、113／0。**真的 Claude Code 沒驗**（`eca.sh` 沒跑）。
3. 雜項（線 `p9-tails-1209`、`p9-tails2-1209`）：排隊新 op `progress_desc_set`（`89e6aad43`、`3aded7266`）；`index_gen_desc.json`（`d9c5b685a`）；使用指南（`35423c7aa`、`68c579f3a`；repo 與桌面兩份逐字相同；新第 6 節 aoscall 介面、第 3 節進畫面重寫、第 8 節換版提醒）；`thinking/README.md` 標題與 `STRUCTURE/01`（`850e05a99`）。

**他裁的（原話檔第 286～291 段；尾檔 `proto9/spec/aos-原話/第288段起.md`，寫前先 `wc -c`，超過 10240 就開新檔）**
- 286：能派的先派；`aoscall` 介面條文收進規範；信任畫面按掉後正常、介面試用還可以。
- 287：洞 201 **不補**；eca 畫面改開 aos 專用 tmux；變數改名。
- 288：一個畫面一台；`install/test.sh` 兩段刪。（「包一支 `aos9-attach`」那半被 290 取消。）
- 289：`eca open -a` 要真的能接上（他在 `aoscall` 介面裡實際吃到拒絕）。
- 290：`aos9-attach` **不要了**（寫了一半的在 `~/.aos/scratch/p9-catchup-1209/dropped/`，沒進過 git）。
- 291：洞 206 不動（只留在 eca）；洞 207 維持不開畫面。

**等他回的（不急、不追問）**
- **重裝**：repo 的程式比 `home-20261209d` 新（接畫面、Ctrl-a、`AOSCALL_PREFER`）。**換版前要先用舊版 `aos9-down`**（新版看不到開在他平常那台 tmux 上的舊畫面）；`aos9-down` 會把這個 session 的畫面關掉。下次裝要帶 `aos-directive`（見待辦清單「11:08 補」）。
- Ctrl-a 在 Claude Code 與殼裡是回行首、畫面裡要按兩次：要不要換鍵（我舉過 Ctrl-q）。
- agent「停」的時候畫面怎樣，eca 規範沒寫（規範線留的）；`commit_queue.py` 911 行超過 300 行上限要不要拆；proc 死了以後 `X/state` 還寫 running（程式線記的，條文沒寫）。
- 上一條交接留下的：as-kernel 第1條末尾 pause 那句、MaiGPT 的 `__pycache__/` 與腳本安裝、Windows 收件匣的信、`aoscall`→`aosexec` symlink、月索引 12-09 摘要、家機 `LC_ALL=C` 重跑、12-08 晚記錄檔還沒拆。

**先放著、要跟他深入談的**：as-kernel 拆成可選擴充（擴充怎麼開關）；iface／iface-check 重做；namespace kernel；eca 當 kernel；「人怎麼當一隻 agent」；洞 185、186、188、199、200；base 三則註要不要補成條文；bash 版介面。清單在 `wf/ws/eca-aos/原型下一輪-待辦清單.md`（尾巴幾節最新）。

**這個 session 怎麼做事**
- 子 agent 用 Claude Code 自己的（Agent 工具，背景跑、通知回來再看）：普通 opus、簡單與雜活 sonnet；任務書開頭叫它讀規矩卡、`proto9/README.md`、`proto9/spec/aos/README.md`（雜活免讀）。中途改任務用 SendMessage 續同一隻（已結束的也會被叫醒）。
- aos 工具只有 now、json_get、json_ls、index_view、mail_send、mail_ls、mail_show；信箱開場是空的。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、待辦清單。線名 `eca-aos-1209`。寫時間前先跑 `date`。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦；一答就先記原話、再派。他說「等等」＝要插話講剛試到的問題，停手等他講完。
- 這一批學到的：①提案舉例的名字（`AOSCALL_PREFER`、`aos9-attach`、Ctrl-a）他多半直接收下，所以舉例前先想清楚代價（Ctrl-a 撞回行首是事後才發現的）；②規範寫了、原型卻沒有任何一條路做得到的選項（`-a`），他一用就踩到——盤點「條文對不對得上實作」時要包含「這個選項實際走得到嗎」；③同一件事兩個入口時他會問「還需要嗎」，先自己砍。

**不變的規矩**：未經確認不 push（公司 17:00 前、家裡 23:00 各推一次是常設例外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；`proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；**`~/aos9` 只准唯讀，起停、換版、裝東西先跟他講**（我們就跑在裡面）；不寫他的 Claude Code 設定、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；不寫 Claude Code 自動記憶；只有 `main` 一個分支；使用者的 email、姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務；`~/.aos/scratch` 不清、`~/.cache/aos-commit-queue` 要留；子 agent 不准用 pkill／killall；打與推 tag 先跟他講（tag `spec-1209` 只在本機、沒推）。

**push**：13:40 上一個 session 推過一次；之後這一批都還沒推。**今天 17:00 前要照常設例外再推一次 `main`**（16:45～17:00；先 `git fetch`、能 fast-forward 才推、不 force；`commit-request claims` 要是空的）。
