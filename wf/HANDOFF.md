# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-07 晚上 22:45（家機，main，Fable 5.2）——第二次 compact 前：逐份講草擬，已定 8 份；比佈局在寫條文、介面檢查程式規範 fable 在重擬；下一份講複合領域盟約

**怎麼做事（session 內授權）**
- 使用者開場：「事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet」；現在不在 aos 樹裡；main 自己派子 agent，不找 main-alt。第 151 段：「有需要的話你可以開子agent幫你思考/做事」。高難度規劃派 fable。
- 他不自己看回答頁：main 一份一份講——先一兩句說這份在做什麼，大題單獨問、細節題用一張表一次問完，每題推薦＋另一條路＋白話後果；他當場答，常常不照選項、另提做法，這時先複述讀法、挖邊緣狀況（附推薦）再往下。他常回「都按推薦」。
- 每份答完派**一個 opus 子 agent**（先讀知識庫入口、規矩卡）：兩份原話區逐字續號、寫進 UA 條文、兩份決定紀錄、草擬 README 改定案版＋新增 `05-…定案.md`、`drafts-1207` 網頁與目錄標已定、`questions.js` 標已答；原型與程式不動、只列清單；走 `wf/tools/commit-request --line call-format-1207`（訊息檔放 scratchpad）。**會改 UA／原話區／drafts 網頁的同時只跑一個**；只新增自己一個檔的（例如 fable 擬稿）可以並行。任務書範本：照最近幾個 agent 的寫法（看 commit `cb75dec27`、`bde2320af`、`0333acf99`）。
- agent 留下「要使用者決定的題」→ main 排著，等他答完手上那份再一次問。
- **23:00 照例 push**（鐵律 2 常設例外），到時提醒他。**看時間要跑 `date`，不要估**（今晚估錯過兩次）。

**今晚已經寫進條文的**（原話第 135～164 段；逐字在兩份原話區，各份細節在各夾的定案檔）
- before_shell：不加事件、不動條文。hook補事件 → 執行中的本體 **v0.1.14**。log → **proc v0.1.4、kernel v0.1.7**。
- 使用者專區第一版 → **使用者專區規範 v0.1.0**、本體 **v0.1.15**（擱著、parked、ctl retry）、**v0.1.16**（--from）。停著的 agent 換腦：規範不加，先 kernel start 再 llm set（第 162 段）。
- tools call → 本體 **v0.1.17**：返回碼 0／4／其他；paused 照叫；不進 history；**不加 via**（第 158 段改的）；這版不收 --from；外面叫的 id 建議避開正在跑的（v0.1.19 第 6 條）。
- llm kernel → **llm kernel 規範 v0.1.0～v0.1.3**（定位：llm 領域的 kernel、降壓器；`L llm call <preset> [旗標]` 或 `--model`，沒有預設模型；先來先送、只管同時幾個、L 不重試；金鑰；只記帳不擋；`L llm hook before_call add -b`，被擋回 5）、本體 **v0.1.18**（llm 回覆多的鍵不理）。kernel 規範沒動（「全名 aos proc kernel」只在定位句提）。
- timer → **agent規範v0.1.0・timer**、本體 **v0.1.19**：什麼都能叫；`--missed once|skip`（預設 once）；不收 cron；失敗發 timer_failed。before_timer_exec、kernel 的 timer 記在「先放著的」。

**還在跑的兩個 agent（22:40 前後派的）**
1. **opus「比佈局常用詞與幾個小題」**：記第 165～170 段；寫條文——本體 v0.1.20（不加自動重試、`llm_failed` 多帶返回碼；hook 指的程式不見了或叫不動＝放行並記警告）、llm kernel v0.1.4（同一句）、介面通用規範下一版（比佈局常用詞：`.aosm` 只寫路徑指到 **iface 領域的 meta**，詞寫在 meta；`all_optional` 預設 false＋`optional`＋`required`；`others` 只管沒點到的；`callable` 只看不叫；layout-check 先放著）、呼叫格式 v0.0.12（自己停時把 `.sock` 拿掉）、kernel v0.1.8（被硬殺的由 kernel 收 `.sock`）。回來要報：版號與條文放哪、`.aosm` 鍵名與 meta 形式、它留的題。**「meta 不算這一夾的成員」是 main 的讀法**，當面講過、他沒反對，回來時再提一次。
2. **fable「檢查時呼叫照新方向重擬」**：只新增 `proto8/thinking/2026-12/07/檢查時呼叫調查-1207/06-照新方向重擬.md`。方向（第 165～167 段）：不改實作，開新的「介面檢查程式規範」只定對外樣子；照呼叫格式叫得動；規則用 `ls／add／rm` 看與改（ls 必備，add、rm 可不支援）；第一版兩種規則 readonly 與認物件；規則是承諾；唯讀三句定義留著；外來介面檔不保證；逾時算判不了、動手的叫測試寫死在規範；iface-who、layout-check、六份介面檔不進規範。**擬稿回來先講給他聽，他點頭才派 opus 寫進條文**（原話 165～167 已由上面那個 opus 記）。

**還沒記的原話**
- 第 171 段（main 問 timer 留下的兩題：`--missed skip` 對只叫一次的生不生效，甲【推薦，現行寫法】不生效；timer 叫的東西回 3 算不算失敗，甲【推薦，現行寫法】算）：「都按推薦。然後整理一下，我要compact」。兩題都是現行寫法，不用改條文，只補原話、決定紀錄、把 timer 定案檔與「先放著的」那兩題標已答。隨下一批一起記。

**下一步（compact 後）**
1. 兩個 agent 回來 → 報給他（比佈局的結果；介面檢查程式規範的擬稿逐句講）。
2. **接著講複合領域盟約**（第 4 題推薦跟他以前的話反向，要他親自看）。之後依序：用量與 compact（全是推的）、mail（第 1、5 題）、依格式自動配（第 4 題推「只查語法」、他原話「py lint」）、eca、安裝、洞 83～99。
3. 講到那幾份時要先對過今晚的決定（各定案檔「其他草擬因此對不上的」有清單）：
   - 盟約：第 47 行「llm kernel 的領域是 llm、不是 kernel」跟新定位句相反；第 79 行 kernel「最多 3 秒」現在是 5 秒；第 203 行還寫專區沒拍板。
   - 用量與 compact：llm kernel 的用量現在是 v0.1.2；額度不擋了（沒有 4，5＝被 hook 擋）；`"compact": true` 讓 L 換便宜模型、models 加上限欄都不成立；佔位版號全要重編。
   - mail：`--answer-to` 不採用；`user verify` 這版沒有；timer 叫 mail send 時沒人補 --from，寄件人要自己定；版號接在 v0.1.20 之後。
   - eca：佔位 v0.1.17 被用掉；`tools call --own`、第 7 題的前提（via）沒了；第 6 題已改問「CLI 的 Bash 要不要經過 before_tool 的 hook」。
   - 安裝：L 沒有預設模型，出廠 agent 預設的 llm 用哪個 preset 還沒定。
4. 全部答完 → 派原型第十一輪（各定案檔第八節都有原型改動清單：log、hook、專區、tools call、llm kernel、timer…）。
5. 家機桌面沒有同步 `aos-規範草擬-1207/`；他靠 main 講，不急。

**他今晚說「先記著、以後再說」的**（都已進或將進 UA「先放著的」）：`--from` 拉到通用函數規範（呼叫格式）那一層、適用於「請求」類呼叫，什麼算請求他還要想；before_timer_exec；kernel 的 timer（下一版 kernel 規範）；改過的參數再驗 inputSchema（可選）；專區的公告／授權／決策單；layout-check 用常用詞改寫。承前：使用者看 history／下 tool 的接口、kernel 清停太久的 proc、agent 樹 FUSE、proto8 工具搬移、全景頁重規劃、quad-1206 照新規範改、proto8 安裝與公司五項。

**還開著（承前）**：頂層規範五題等 v0.2；新 fsm agent 要不要取代 `py/agent`；`ctl_split` 測試偶爾失敗；純檔 proc 的 `X log` 印整份、`log.txt` 找不到（先放著）；發起端怎麼認出 agent 的 say／ask／chat 才補 --from（UA「先放著的」）。
