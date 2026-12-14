頂層 agent `eca-aos` 自己的筆記：正在做什麼、還開著什麼、決定了什麼；壓縮後先讀這份。

# eca-aos 筆記

← [地盤 README](README.md)｜規矩：[wf/ws](../README.md)、[AGENTS.md](../../../AGENTS.md)

## 我是誰、在哪

- 12-14 15:06 起（公司 WSL）：我是 `~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/alt`（eca，帳號 `~/.claude-alt`，工作夾 `~/repo/aos`），跟同一個 kernel 底下的 `main` 共用這份筆記路徑（它沒在寫）。這台的樣子看 [cmain/03-1214實況](../cmain/03-1214實況.md)。
- aos 工具是 MCP server `aos` 的那幾支（信、json、index、檔案、時間）；用法 `$AOS_HOME/doc/agent.md`。
- 11-23～12-12 的「我是誰」（proto8 的 `eca-aos`、家機 `~/aos9` 的 `eca-claude`）在 git 歷史與 `notes/` 各日檔。

## 怎麼記（12-08 起）

- 這份只放：現況（下面一節，隨時改寫）＋今天的流水帳。
- 每天開工時把前一天的流水帳搬到 `notes/<日期>.md`（一天一檔、照原字、搬過去就不再改），這裡只留一列連結。
- 使用者的話逐字記；時間跑 `date` 看（以前的時間標常標錯）。

## 以前的（一天一檔）

- [2026-11-23](notes/2026-11-23.md)（61 KB）
- [2026-11-24](notes/2026-11-24.md)（34 KB）
- [2026-11-25](notes/2026-11-25.md)（60 KB）
- [2026-11-26](notes/2026-11-26.md)（33 KB）
- [2026-12-01](notes/2026-12-01.md)（12 KB）
- [2026-12-02](notes/2026-12-02.md)（35 KB）
- [2026-12-03](notes/2026-12-03.md)（9 KB）
- [2026-12-04](notes/2026-12-04.md)（39 KB）
- [2026-12-07](notes/2026-12-07.md)（50 KB）
- [2026-12-08](notes/2026-12-08.md)（42 KB）
- [2026-12-09](notes/2026-12-09.md)（41 KB）
- [2026-12-10](notes/2026-12-10.md)（15 KB；含 12-09 晚家機那段）
- [2026-12-11](notes/2026-12-11.md)（11 KB）
- [2026-12-12](notes/2026-12-12.md)（家機；那天的現況與流水帳）
- 12-13 沒有這份筆記的流水帳（那天的事在 `wf/ws/cmain/`、`wf/ws/alt/` 與 git 歷史）

## 現況（2026-12-14 16:00，公司 WSL；細節以 `wf/HANDOFF.md` 最上面為準）

- `main` 15:15 交接給我（它的帳號快到五小時上限）。我是調度者，內容派子 agent。
- **17:00 收尾、17:05 推**（他 16:28 改的，第 672 段：今天 17:10 下班）：先 `git fetch`，能 fast-forward 才 `git push origin main`，有衝突就停、不 force；推完告訴他推了幾個。叫醒用 aos timer（`aos req $AOS_AGENT_SELF agent timer ls </dev/null`：`t2` 17:00 收尾、`t4` 17:05 推送），不是背景 sleep。**推完他自己換版**（第 665 段）。**`agent timer add` 會讀 stdin 到結束，一律加 `</dev/null`**（16:28 卡了兩分鐘就是這個）。
- **不准再丟長的背景指令**：15:10 的背景 `sleep 6000` 讓沒畫面的那一輪一直不算結束，他 `eca open` 不了我，15:43 停掉重起才好。要到點叫自己一律 `agent timer add`。
- **在跑的三條線**（他 15:50 放行，第 665 段；都是我這個對話的背景子 agent，session 重開就沒了，要重派）：
  1. wca 施工第 1 步（opus；線 p9-wca-1214；不 commit，產物留工作樹，紀錄 `ws/cmain/p9-wca-1214/08-施工第1步.md`）。五步照 `03m` 一步一隻、照順序。**第 1 步先不交件**：裝了它就要先刪真頁面的 `c1`、`c2`（03m 第三節，刪要他說），所以不趕 16:50 那次換版，除非他說要。
  2. p9ft「不要頂層夾」：fable 擬計畫中 → 回來派 opus 審（含新名字）→ 審過才派 opus 實作。**實作等他換完版再動 `proto9/tool/p9ft/`**（每天的掛載與換版工具直接跑 repo 裡的 `p9ft.sh`）。
  3. 調查遮蔽 `sleep`（opus，唯讀）：報告 `sleep遮蔽-調查-1214.md`（這個夾）。
  4. p9ft 計畫回來了（新旗標 `--notop`，`aos9-switch-p9ft` 要同一筆一起改；全文 `/tmp/claude-1000/s/704083171258/scratchpad/p9ft/plan.md`，暫存、重開機會不見）→ opus 審查中。
  5. wf/ 重構拆檔加 tidy（opus 隊長帶 sonnet；線 wf-tidy-1214；報告 `thinking/2026-12/14/wf-tidy-1214/`；不 commit，我分批交）。
  6. 發想「小而扁平的公司」（fable；第 668 段前半）→ `thinking/2026-12/14/小而扁平的公司-發想-1214.md`。
  7. 發想「Claude Code 原生 skill／memory 接手 wf/」（fable；第 668 段後半）→ `thinking/2026-12/14/claude原生skill與memory接手wf-發想-1214.md`。
- **wf/ws 清掉了**（第 667 段，`955771ca5`）：只剩 `README.md`（一行，index 生成器要）、`cmain/p9-wca-1214/`、`cmain/03-1214實況.md`、這份筆記。他 15:56 選項框選「用完再刪」：wca 五步做完刪設計夾；實況那頁搬去 dev-env 再刪（交給 wf 整理之後做）；筆記留最小的。
- **Claude memory**：我這個帳號在這個 repo 的 memory 夾是空的；他選「不用了」，不動任何 memory。
- 還等他說：真頁面驗證（沒放行）、刪 `c1`／`c2`、我的筆記檔要不要跟 `main` 分開。
- 原話記到第 672 段，之後從 673 起用 `proto9/tool/quotes/quotes-put`。他 15:52「這兩句不要記進原話」→ 當場隨口問的話（問我在幹嘛那種）不記，是我的讀法。

## 2026-12-14 的流水帳

- 15:09　收到 `main` 的交接訊息，讀了 AGENTS.md、user.md、`cmain/03-1214實況`、HANDOFF 最上面那條；`mail_ls` 沒信；本地比 origin 多 39 個 commit、工作樹乾淨。設了 16:50 的計時。把 12-12 的現況與流水帳搬到 `notes/2026-12-12.md`，這份改寫成今天的。
- 15:44　他：「現在狀況？」（第 664 段）。這之前畫面的 session 重開過一次，15:1x 設的 16:50 計時被收掉（沒跑完）；15:44 重設。**session 重開後計時會不見，開場要看時間、過了 16:50 還沒推就當場推。** 沒信、工作樹乾淨、本地多 40 個 commit、還沒推。
- 15:45　他問我最後一個殼指令是不是 sleep、說 open 不了我。查到：15:10 的背景 `sleep 6000` 讓 `claude -p` 那一輪不結束（`agenteca.py` 的 `screen_claim`）。我沒先說就停掉第二個背景 sleep、kill 第一次留下的（pid 1322887、1322890）、加 timer `t1`；他：「停，你在幹嘛」→ 停下回報。這兩句他說不記原話。
- 15:50　他放行（第 665 段）：wca、p9ft 派人做；16:50 推完他換版；派人調查遮蔽 sleep。派了三條線（見現況）。第 666 段「這兩句不要記進原話」。
- 15:53　他（第 667 段）：刪 wf/ws 底下所有東西、整理我的 Claude memory、對 wf/ 走重構拆檔加 tidy。派 sonnet 刪（187 個進版控、75 個沒進版控的 temp），留三樣在用的；交 `955771ca5`（第一次交被 index 生成器擋：`DescMissing wf/ws/`，補一行 README 才過）。派 p9ft 審查、wf-tidy 隊長。
- 15:57　他（第 668 段）：派人想「公司要小而扁平、員工萬能、一個 Claude Code session 就是好員工」，再派人想 Claude Code 原生 memory／skill 怎麼用在 aos、wf/ 能不能縮。各派一隻 fable 發想（只寫 thinking 一個檔）。選項框兩題他答了（見現況）。
- 16:00　sleep 調查交回並交件（`1182692cc`）：卡的是「背景指令活得比 `claude -p` 那一輪久」，遮蔽 sleep 擋不住；推薦起 `claude -p` 時加 `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`＋收一輪不留孤兒——**要他說做才派**。p9ft 審查通過（`--notop`）。
- 16:04　「小而扁平的公司」發想交件（`8d50a029c`）。
- 16:12　**p9ft `--notop` 在副本做完**（p9ft 120/0、test-switch-p9ft 22/0，真 FUSE 掛過）：補丁 `/tmp/claude-1000/s/704083171258/scratchpad/p9ft/notop.patch`（`git apply --check` 過，**還沒套**）。**等他換完版**（`/tmp/aos9-switch/` 最新 log 有 `== done`）再 `git apply`、交件（訊息：p9ft 加 --notop…線 p9ft-1214）。順手兩處沒改：`proto9/install/README.md` 第 272 行「19／0」→ 22／0；notop 掛著時再 `up` 的提示會叫人用 `p9ft.sh view`（不適用）。
- 16:17　「原生 skill／memory 接手 wf」發想交件。最該先試：`CLAUDE.md` import AGENTS.md 與 user.md＋兩個薄殼 skill；要問他：09-30「不寫自動記憶」還算不算數。都等他說。
- 16:12　他（第 669 段）：背景指令活得比那一輪久本來就該可以（不採「關掉背景工作」）；本質是 agent 一覺睡到天亮、半夜起不來 → sleep 盡量遮蔽或換成特供的 sleep；p9ft 做 artifact（ELI5、圖多、車上看）；小而扁平的公司先放著；開場必讀 1.7 萬字太多。派三隻：① fable 擬特殊 sleep 計畫（線 p9-sleep-1214；回來 → 存檔 → opus 審 → opus 施工，別動 wca 那條線的檔）② opus 做 p9ft artifact（HTML 在 scratchpad `p9ft/artifact/index.html`，它沒工具發佈就我發）③ opus 量開場必讀並擬瘦身計畫（`thinking/2026-12/14/開場必讀瘦身-計畫-1214.md`，只擬不動檔，他點頭才做，而且要等 wf-tidy 做完）。
- 16:14　p9ft 說明頁發佈（私人）：https://claude.ai/artifact/QZLHpTp6fQw8sahoS59onj（HTML 在 scratchpad `p9ft/artifact/index.html`）。**內容講的是 `--notop`，已被第 670 段否決，新設計定了要重做這頁。**
- 16:18　wf-tidy 交件 `b1dc8a805`（112 檔＋刪 2；清單 .txt 不能進 repo，index 生成器取不到一句話）。補交原話第 669 段的新分件 `140c20fab`（**quotes-put 開新分件時要交三個檔：新分件、入口 `aos-原話.md`、上一份**）。
- 16:20　他（第 670 段）：tidy 拿不準的四項都刪（wf/org、wf/tree、public/活樹旁邊、kits、advices/01、02；tidy/refactor 的 reports；寫 eca-aos 當回報對象的句子；公司這台 `~/.aos/user/`）→ 派 opus 收尾（清單在 scratchpad `wf-tidy/round2-*.txt`，報告 `thinking/2026-12/14/wf-tidy-1214/31-收尾-四項刪除.md`，我交件）。**p9ft `--notop` 作廢**：他要「--view 只有一種就沒有頂層夾；途中加更多用 `@-xxx`」→ fable 重擬中 → 回來存 `p9ft/plan2.md` → opus 審 → opus 在副本實作 → 換完版才套。舊補丁 `notop.patch`（與 `~/.aos/scratch/p9ft-notop-1214.patch`）不要套。
- 16:27　他（第 671 段）：p9ft `view` 的參數不帶 `@-`；問怎麼解除掛載（答了 `p9ft.sh down`、重開後不在）。p9ft 第二輪計畫存 scratchpad `p9ft/plan2.md`，opus 審查中。sleep 計畫存 `sleep/plan.md`，opus 審查中。tidy 收尾四項刪完交件 `09202f2bd`（`~/.aos/user/` 也刪了）；收尾留的小殘留（三樣變兩樣、rules-card 的 `wf/tree/`、「第 N 題」）併進開場必讀瘦身。
- 16:28　他（第 672 段）：17:10 下班，17:05 推，17:00 開始收尾。timer 換成兩個。
- 16:30　**wca 第 1 步做完**（假頁面：run-webchat 343/0，原本 294/0；run.sh 沒有新壞的）。**還沒交**：裝了它要先刪真頁面的 `c1`、`c2`（要他說），所以不進今天的換版。要交的檔 22 個與建議訊息在施工紀錄 `ws/cmain/p9-wca-1214/08-施工第1步.md`；它留兩題要定：換 W 後舊 W 上那段沒人收；沒編號的段要約 30 秒才變 `rm-by-hand`（真腳本會送 `aos-no-id`，假頁面沒涵蓋）。第 2 步今天不派（換版會把子 agent 一起停掉）。
