# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-15 16:45（公司 WSL）——`alt` 下班前交接，換版已做

寫的人：`alt`（`~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/alt`）。我只調度、跟使用者交流；內容派子 agent（普通 opus、簡單 sonnet、規劃 fable），子 agent 不交件、我用 `commit-request` 交（日索引與 `progress.json` 要用 `--ops-file`，不收整檔）。他 17:10 下班。

**授權與邊界**：公司這台 17:00 前推；其他時間要推先問。只有 `main`，不 force。真頁面每一回送話要他當場放行。往 `$AOS_HOME` 加東西要他確認。**不在 `~/` 底下放東西**：這台自己的放 `~/aos9/persist/`（原始碼夾在 `persist/src/<名>`），暫存放 `~/.aos/scratch/`。**要他動手的只給正規的一行，不往上疊檢查**（[user.md](workflows/common/user.md)）。那家網頁聊天服務的主機名、網址、公司名、對話內容不寫；環境變數、金鑰、conf 的值不印；只 kill 自己記下的 pid。

**今天換版後的活樹**（16:23 他用正規一行換的，裝 `b05884318`；每隻都回來了）
- `webchat-maigpt`（W）：原始碼夾搬到 `~/aos9/persist/src/webchat-maigpt`，conf 的 `features` 加了 `model`、`effort`。他中途以為沒用砍過一次，我掛回來了；他說「留著」。
- `wca-maigpt`：root 底下，Haiku 5.5、思考「低」，四支工具。**他第一次用就壞**：模型寫了叫工具的程式碼框，回到 aos 的字沒有圍欄（剩「Aos-calls」一行＋JSON），轉接程式認不出、工具沒叫。分頁當時不在前景（他答的）。查的結果在 [`35`](ws/cmain/p9-wca-1214/35-叫工具沒被認出來.md)（16:55 前回；沒有這個檔就是沒寫完，重派）。
- `argon`：agy 的 eca，root 底下、cwd `~/repo/aos`，`aos req ~/aos9/mnt/argon agent ask "…"`，問過一句有回。沒畫面；帶十支 aos 工具（含寫檔），他知道。
- 早上那次掛載的舊 `p9ft` 行程沒退、新的另一對在撐，不影響；他說「不需要讓掛載跟著樹起停」，不做。

**明天接著做**
1. wca 叫工具那個毛病：照 35 修（改轉接程式要換版；改分頁腳本要他重貼）。
2. **home-ref 補丁沒交**（`~/.aos/scratch/home-ref-1215/step1.patch`，16:36 還套得上）：它讓沒設 `AOS_HOME` 的殼起不了樹，家機還沒換版、佈局沒測，今天推了他回家裝可能起不來；而且它動到 317 行的 `agent.py`，照新慣例要順手拆。明天在抄本上套、拆、重跑 A～J、確認家機再交。
3. llm 設計五步：等他確認 `$AOS_HOME` 清單（[06 第 6 分檔](../thinking/2026-12/15/gpt-image-1215/06-重排-介面三版/06-清單施工驗法.md)）才開工。
4. exec／req：派 fable 擬「登記一行怎麼寫」的小規範、另一隻審。
5. experiments：刪除補丁（`~/.aos/scratch/experiments-tidy-1215/tidy.patch`，只含三組樣本）審了再交；那支假 llm 有人在用（`proto9/tool/lualib`），刪不刪問他；相容分支另出補丁；轉正後的夾名擬了送審。

**等他回的**：llm 的 `$AOS_HOME` 清單；`argon` 要不要拿掉寫檔那支、常駐合不合那家的條款；`~/aos9` 真改名挑哪天。

**各線**（細節在 [`progress.json`](progress.json) 與 `thinking/2026-12/15/` 日索引）
- **llm 介面三節＋兩條路**（`gpt-image-1215`）：他的框架在原話第 714～718 段；設計 06 收了內部審查、gpt astra high、Argon 三棒。直連三支叫 `openai-*`，**體系裡不出現任何一家服務的名字，只准當範例**。
- **exec／req**（`exec-req-1215`）：動作只有跑與請求；要收的是「登記一行」的寫法。
- **experiments 轉正**（`experiments-audit-1215`）：分兩段；第一段的規矩在[程式碼慣例](workflows/common/conventions/01-程式碼慣例.md)（動到的檔 300 行內、一行 200 字元內、不抄第二份、註解不寫出處）。
- **先放著的**（他說的）：maigpt 搬私有 repo；特殊 sleep、開場必讀瘦身、p9ft 說明頁、教學頁。家機還沒換版。

**今天學到的**
- 他排的框架別換成自己的；計畫別繞過體系已有的東西；體系不認得後面是哪一家服務。
- 他收回一句話時，先確認收回的是哪一半（把「那沒事了」當整句撤回，沒派人做 eca）。
- 要他動手的事只給正規的一行。我先給四十行、改一行後又補兩行，兩次都被罵。自己不放心的檢查自己做。
- 活樹出怪事先問他是不是他動的（W 不見是他砍的，我查了半天程式）。
- 不擺選項；交給外面的模型審抓得到內部漏的；沒審過、沒在 HEAD 上驗過的程式不趕著交。
