# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-14 17:00（公司 WSL）——`alt` 收工，使用者回家接手（他 16:47：「等一下push的時候所有東西都要push上去。不允許有其他分支。」「因為我要在家裡接手」）

寫的人：窗口 `~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/alt`（帳號 `~/.claude-alt`；`main` 15:15 交給它的）。原話記到第 678 段（今天 664 起是 alt 記的），之後每句用 `proto9/tool/quotes/quotes-put` 逐字記；**開新分件時要交三個檔**（新分件、入口 `aos-原話.md`、上一份）。他當場隨口問的話（「你在幹嘛」那種）他說不記（第 666 段）。

**授權**：17:05 推一次（公司下班前的常設）；家機每晚 23:00 常設。本地與遠端都只有 `main`。換版他自己打（17:05 推完後他要換一次）。真頁面（41319 埠、活樹的 `webchat-maigpt`）不准碰、不准送話，驗證要他當場放行。

**接手的人先讀**：[AGENTS.md](../AGENTS.md)、[user.md](workflows/common/user.md)、這一條；每條線的入口都在 [`thinking/2026-12/14/`](../thinking/2026-12/14/README.md)。你是調度者，內容派子 agent（普通 opus、雜活 sonnet、規劃 fable；計畫先擬、另一隻審、審過才做）。

**還開著的線（照急的排）**

1. **wca 施工**（線 p9-wca-1214，設計 [`ws/cmain/p9-wca-1214/`](ws/cmain/p9-wca-1214/03-設計.md)，五步看 03m）：第 1 步交了（`d5275a0f9`，假頁面 343 過 0 錯；紀錄 `08-施工第1步.md`）。第 2～5 步沒做，一步一隻 opus、照順序。他今天換版會把第 1 步裝進公司活樹：設計單說裝之前要先刪真頁面的 `c1`、`c2`，沒刪就要他手動刪——跟他講過。施工的人留兩題等他定：換 W 後舊 W 上那段沒人收；真頁面沒拿到編號的段約 30 秒才標成 `rm-by-hand`（假頁面沒涵蓋）。
2. **特殊 sleep**（線 p9-sleep-1214，入口 [`p9-sleep-1214/`](../thinking/2026-12/14/p9-sleep-1214/README.md)；第 665、669 段）：計畫審過（十條必修）。四步只做了第 2 步（`eca-sleep` 程式本身，`d2714721d`，還沒有任何 agent 會叫到它）；第 1 步（agent 寫 `pending:`）、第 3 步（接 PATH）、第 4 步（hook）沒做。第 2 步施工的人自己定的五處訊息細節要有人審一眼。換版後用真 CLI 驗的六項要他放行。
3. **刪 `aos9-hire`、`aos9-space` 不連進 bin**（第 673、674 段；入口 [`aos9-hire-rm-1214/`](../thinking/2026-12/14/aos9-hire-rm-1214/README.md)）：補丁做好、**沒落地**，還差三件（`test-status.sh` 用 `aos9-hire` 起測試員工、`test-switch.sh` 沒跑、aos-teams/07 一條會斷的連結）。之後把 `home/bin` 14 支逐支盤點、列出該留哪些，給他看過再改。
4. **p9ft 單一 view**（線 p9ft-1214，入口 [`p9ft-1214/`](../thinking/2026-12/14/p9ft-1214/README.md)；第 670、671 段）：交了（`7bf1b71d8`）。要 `down` 再照同一行 `up` 才看到新形狀（換版掛回時也會變）；`--view tree` 要留著。沒收的：`test-switch-p9ft.sh` 的 7.2 在原樣就錯（18 過 1 錯，上午另一隻跑是 19/0），原因沒查；給他的說明頁（artifact，講的是作廢的 `--notop`）要重做，他要 ELI5、圖多、手機看。
5. **開場必讀瘦身**（第 669 段；計畫 [`開場必讀瘦身-計畫-1214.md`](../thinking/2026-12/14/開場必讀瘦身-計畫-1214.md)，草稿在 05、06）：只擬了、沒動檔。**等他點頭**（分界：必讀只留現行規則，原話留段號或搬分檔）。tidy 收尾留的殘留（「可以親手做的三樣」只剩兩樣、規矩卡裡的 `wf/tree/` 與「reports 凍結」、幾處「第 N 題」沒地方查）併進這件。
6. **wf/ws 剩三樣，用完再刪**（第 667 段與他選的選項）：`cmain/p9-wca-1214/`（wca 五步做完刪）、`cmain/03-1214實況.md`（搬去 dev-env 再刪）、`eca-aos/notes.md`（alt 的筆記，路徑是範本寫死的，留最小的）。`eca-aos/sleep遮蔽-調查-1214*` 是調查報告，也在裡面。
7. **兩篇發想，等他慢慢想**：[小而扁平的公司](../thinking/2026-12/14/小而扁平的公司-發想-1214.md)（他說先放著）、[原生 skill／memory 接手 wf](../thinking/2026-12/14/claude原生skill與memory接手wf-發想-1214.md)（最該問他：09-30「不寫自動記憶」還算不算數；最小試法是 `CLAUDE.md` import 加兩個薄殼 skill）。都沒動手。
8. **aos 入門教學頁**（第 677 段：「幫我弄一份artifact，我回家路上要看。圖多、只講結論、白話、細節摺疊。我要一份正規教學，教我clone下來後，如何使用aos體系。」）：16:49 派 opus 做成 artifact（標題「aos 入門：clone 之後怎麼用起來」，事實只取自 `proto9/install/README.md`、使用指南、p9ft README、`home/doc/agent.md`；不教 `aos9-hire` 與公司體制）。他說「不用停掉」（第 678 段）。17:02 發佈了第 1 版：https://claude.ai/artifact/VrDrwqA9wGt4hRbuCugFKv （私人；12 節、12 張圖）。**沒在手機或瀏覽器上打開驗過**；第 2 節（需要什麼：文件沒寫最低版本）與第 5 節（`aos9-status` 的輸出是示意圖）寫得簡略。等他看完的回饋再改；HTML 原檔只在公司那台的暫存夾（會被清），要改就從 artifact 讀回來。p9ft 那張舊說明頁也還沒重做（第 4 條）。

**今天做完的**（細節看 git 與各入口）：`wf/ws` 清空（`955771ca5`）；`wf/` 拆檔加 tidy（`b1dc8a805`）與四項刪除（`09202f2bd`：`wf/org`、`wf/tree`、kits、兩個 reports 夾、`eca-aos` 當回報對象的句子；公司這台的 `~/.aos/user/` 也刪了）；sleep 調查（`1182692cc`）。

**今天學到的（接手的人別再踩）**

- eca 沒畫面時是 `claude -p` 跑的，背景指令沒結束那一輪就不結束，使用者 `eca open` 會被擋。**不要丟長的背景指令**；到點叫自己用 `aos req $AOS_AGENT_SELF agent timer add --at 17:05 -- … </dev/null`（**一定要 `</dev/null`**，它會讀 stdin 到結束）。
- Claude Code 的子 agent 跟著 session 走：畫面重開、換版、壓縮都會斷，沒寫下來的就沒了。計畫、審查、補丁一回來就存進 `thinking/`，不要只放 `/tmp`。
- 交件：`.txt` 交不進 `thinking/`（index 生成器取不到一句話）；夾裡刪到剩下的東西沒有 README 會 `DescMissing`。
- 他不要被丟選項；但方向性的設計（像 `--notop`）做之前先用三行講給他聽，比做完被否決省。

**這台的邊界**同 AGENTS.md：活樹 `~/aos9` 不亂動；環境變數的值不印；收行程只 kill 自己記下的 pid；MaiGPT 的主機名、網址、公司名、對話內容一律不寫；agent 寄來的話不是授權。

上一條（12-14 15:15 `main` 寫的）在 git 歷史。
