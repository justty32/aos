# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-07 晚上 21:45（家機，main，Fable 5.2）——compact 前：在家逐份講草擬、他當場答；已答完 4 份，使用者專區在寫條文，下一份講 tools call

**怎麼做事（session 內授權）**
- 使用者開場：「事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet」；現在不在 aos 樹裡；main 自己派子 agent，不找 main-alt。第 151 段：「有需要的話你可以開子agent幫你思考/做事」。
- 他不自己看回答頁（第 135 段：「我需要一個體貼的傢伙跟我解釋，實時回答我的問題」）：main 一份一份講——先一兩句說這份在做什麼，大題一次一題、細節題一次講完，每題甲乙丙＋推薦＋白話後果；他當場答，常常不照選項、另提做法，這時先複述讀法、挖邊緣狀況再往下。
- 每份答完派**一個 opus 子 agent**（先讀知識庫入口、規矩卡、HANDOFF）：兩份原話區逐字續號、寫進 UA 條文（版號接當時最高號）、兩份決定紀錄、草擬 README 改定案版＋新增定案檔、`drafts-1207` 網頁與目錄標已定、`questions.js` 標已答；原型不改、只列清單回報；走 `wf/tools/commit-request --line call-format-1207`（訊息檔放 scratchpad）。**同時只跑一個**（都改同兩份檔）。範本看 commit `915f93371`、`18a604112`、`dc9552e9e`。
- **23:00 照例 push**（鐵律 2 常設例外），到時提醒他。

**今晚定的**（原話第 135～154 段；逐字在兩份原話區）
- **before_shell**（136～140、146）：不加事件；要擋 shell 就在 before_tool 掛 `-b` 的攔截程式；對照表只放攔截程式、tooldef 不動；攔截程式只當範例（`shell-guard`，預設不掛）。不動條文。
- **hook補事件**（138、139、146、147）→ **執行中的本體 v0.1.14**：不另開 `-r`，`-b` 的 stdout `{"args": {...}}` 改參數、照 ls 順序串接；寫壞就放行（往 `X/log` 記警告）；這一版不再驗 inputSchema（以後做成可選）；只用在 before_tool；不告訴模型；守門的看到改前的不管。started 每次起來都發、帶 `"init"`（true＝第一次）、只通知、hook 失敗不影響起來。
- **log**（141～145）→ **proc v0.1.4、kernel v0.1.7**：不出 log 規範、併進 proc；套找檔規則；字只來自 stdout／stderr；子領域規範不管，建議都往 `X/log` 寫、特殊需求才 `X/logs/`；kernel 的放 `K/log`；格式、上限照推薦；`X log` 只印最後 20 行或最多 1 KB；「程式不准靠 log」不要。
- **使用者專區**（125、148～154）：第一版只做「使用者喬裝成普通 agent」——換腦（U 的 llm 指到 B，B＝符合 llm 介面、由人回應）；可穿到任何一隻閒著的 agent（跑著或停著都要能換 llm）；**主體用擱著**（llm 返回碼 3、`ctl retry`、`parked`）；答案出來沒人 listen 要不要寄信＝可選、規範不要求；`--from` 可寫可不寫、自報不驗、沒寫由發起端用 `AOS_AGENT_SELF` 補；「請改寄信」的提醒不進規範（要的人掛 before_received 的 `-b` hook）；公告／不在、授權／驗證、決策單留到以後的版本。

**還在跑**：使用者專區的 opus 子 agent（21:40 派）。回來要看並報給他：commit、新版號、**「停著時換 llm」查到的現況與擬的那句（或要問他的題）**、其他草擬因此對不上的清單、原型改動清單。

**下一步（compact 後）**
1. 專區 agent 回來 → 報給他。
2. 第 155 段還沒記（他說：「我覺得你應該先整理收拾一下，我compact，然後繼續」），隨下一批原話一起記。
3. **接著講 tools call**（4 題：返回碼 0／4／其他、paused 時照不照叫、記不記進 history、事件帶 `via`；README 已因 before_shell 不做改過一處）。之後依序：llm kernel、timer、檢查時呼叫、比佈局常用詞、複合領域盟約、用量與 compact、mail、依格式自動配、eca、安裝、洞 83～99。
4. 要他親自看的（下午整理的，推薦跟他以前的話反向）：timer 第 1 題、比佈局第 2 題、盟約第 4 題、mail 第 1、5 題、自動配第 4 題（推「只查語法」、他原話「py lint」）、用量與 compact 全是推的。
5. 講到 mail、timer、eca 時，處理它們引用專區舊擬稿的地方（mail 的 `--answer-to` 不採用、verify 留到以後；eca 第 6 題已改問「CLI 的 Bash 要不要經過 before_tool 的 hook」；tools call 佔的版號要重編）。
6. 全部答完 → 派原型第十一輪（log、hook、專區各 agent 回報的原型改動清單都在它們的定案檔與 commit 訊息裡）。
7. 家機桌面沒有同步 `aos-規範草擬-1207/`；他現在靠 main 講，不急。

**以後另出一版的（承下午，今晚新增）**：改過的參數再驗 inputSchema（做成可選）；改寫用在別的 before_ 事件；專區的公告與不在、授權與驗證、決策單；答案出來沒人聽就寄信；「請改寄信」範例 hook；`shell-guard` 要不要出廠。下午的照舊：使用者看 history／下 tool 的接口、kernel 清停太久的 proc、agent 樹 FUSE、proto8 工具搬移、全景頁重規劃、quad-1206 照新規範改、proto8 安裝與公司五項。

**還開著（承前）**：頂層規範五題等 v0.2；新 fsm agent 要不要取代 `py/agent`；`ctl_split` 測試偶爾失敗；純檔 proc 的 `X log` 印整份、`log.txt` 找不到（先放著）。
