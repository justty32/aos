# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-07 晚上 23:17（家機，main，Fable 5.2）——使用者關機睡覺前：逐份講草擬，剩 eca、安裝、洞 83～99 沒講；mail 定了還沒寫條文

**怎麼做事（照舊）**：使用者不看回答頁，main 一份一份講（先一兩句說在做什麼；大題單獨問、細節一張表；每題推薦＋另一條路＋白話後果）。每份答完派一個 opus 寫條文（改 UA／原話區／drafts 網頁的同時只跑一個；只新增自己一個檔的可並行）。看時間跑 `date`。今晚 23:00 已 push 過一次，關機前又 push 一次。

**關機時可能留下的半截**：使用者只給五分鐘，agent 可能被關機打斷。開工先 `git status`：
- 寫「用量與 compact」條文的 opus：**已交完、已 push**（`da19f0c94` 原話到第 180 段、`74b83eacc` 本體 v0.1.22 compact＋v0.1.23 用量）。只剩網頁沒改：`usage-compact.html` 改定案版、`layout-words.html`／`mail.html`／`index.html`／`questions.js` 標已答、`compound-pact.html` 的「另見 06」改成直接指過去。compact 照純語法糖組不出來的四處（AI 的讀法，寫在 `用量與compact調查-1207/06-第178到179段定案.md`）還沒講給使用者聽：只壓到第一則還沒答到的話之前；進行中別人叫的 pause 會被它 resume 掉。
- 三個對照稿 opus：安裝（`e375f4989`，6 題：2 大 4 細）、洞 83～99（`e8e796bd1`，剩 2 題：洞 87、停時 ask 回 1 還是 3）**已交已 push**；eca（`15df8d718`，5 題：3 大 2 細；eca 的 CLI 不經過 llm kernel、done 的 tools 數法是 AI 取的）也**已交已 push**。三份都不用重派。

**今晚定的（compact 之後）**
- 介面檢查程式規範 v0.1.0～v0.1.2 已進條文（`check <種類名|絕對路徑>`、`rules`、`readonly ls|add|rm`、`kind ls`、`timeout [S]` 整次合計預設 3 秒）；配套 proc v0.1.5、kernel v0.1.9、原始碼 v0.1.6（不認得的呼叫不做事）；本體 v0.1.21（agent 不做 proc 的 `X ctl pause`，兩個 pause 是不同的東西）。
- 比佈局留的 4 題「都按推薦」＝現在的寫法（第 177 段）。
- 複合領域盟約、依格式自動配：整份改成想法草稿，不進條文。`AOS_KERNEL` 給誰：規範不管。
- 用量與 compact（第 178、179 段，條文在寫）：`X agent compact` 開新版、照 goal 當語法糖；自動壓不進規範、出廠附腳本；`X agent tokens` 最近一次與累計；原文不留；用 agent 自己的 llm；不逐筆記帳；不帶 `"compact": true`；in 含不含快取不規定。
- mail（第 180 段＋下面沒記的）：**條文還沒派人寫**。寄件人直接寫檔進 `R/agent/mail/new/`；預設讀完就沒，`show --keep`、`send --keep`，不做 `ls --open`；`new_mail` 事件＋出廠預設 hook 對自己 say 一行；status 只收六種；壞檔直接刪（記 log 警告是 AI 的讀法）；寄件人一律信箱主人、必須是符合 agent 執行期規範的物件（收件人不驗是 AI 的讀法）；不寫「答案晚到建議寄信」；mail 條文不提人的那副身體。對照稿在 `mail調查-1207/05-對過今晚的決定.md`（那份是照丙投遞寫的，使用者改選甲直接寫檔，條文要重擬）。

**還沒記的原話（第 181 段起，逐字）**
- 我問 mail 7 個細節（1 `--keep` 放哪 2 腦怎麼知道 3 人的身體 U 上那支 hook 照不照掛 4 status 六種 5 壞檔 6 寄件人寫誰 7 答案晚到寄信寫不寫成建議〔我推不寫〕）。他回：「都按你的推薦。不過3.我怎麽不知道有aos-user，這個也在規範中嗎？先不管它吧，我還沒開始規劃這個。5.直接刪。6.對，先這樣，但規定必須是一個符合agent執行期規範的物件。」
- 我講 fable 的「停的時間差」（`複合領域盟約調查-1207/06-停的時間差.md`）兩題：1 proc 被硬殺時它起的要不要由 kernel 一併收〔推甲要〕；2 內層等的時間要不要比外層短〔推甲固定 3 秒〕。他回：「1.乙。要的話自己建議用cgroup處理，倒是可以用一個after_stop的hook做一些處理。2.這塊關於時間的我還需要沉澱思考，先不管」
- 「弄一弄就push。然後今晚就到這邊了」／「我想關機睡覺了，差不多差不多就停吧」／「我給你五分鐘」

**我的讀法（當面講過、他沒反對，明天可再提）**：`after_stop` hook 記成想法（只能掛在 kernel 上，kernel 還沒有 hook 機制），跟 kernel 的 timer 一起列下一版 kernel 規範候選；fable 的兩個小修（收尾同時做、agent 收尾 2 秒）跟時間有關，一起不做；kernel 被硬殺再起時不掃 `.sock`。`$AOS_HOME/bin/aos-user` 那句條文先留著，他要撤再開新版。**更正（要跟使用者說）**：我當面說它在「安裝佈局 v0.1.0」，其實是在「使用者專區規範 v0.1.0」第 5 條，句尾〔安裝佈局v0.1.0〕只是引用「指令放 bin/」；名字是 AI 取的。安裝佈局 v0.1.0 本身是他第 112、113 段拍過的。

**下一步**
1. `git status` 收半截（見上）。
2. 派 opus：記第 181 段起的原話、mail 寫成條文、停的時間差兩題記進決定紀錄與「先放著的」、用量與 compact 沒做完的（網頁等）補完。
3. 繼續講：eca → 安裝 → 洞 83～99（先看三份對照稿有沒有交）。
4. 全部答完後派原型第十一輪。

**他說先記著的**：`--from` 拉到呼叫格式那一層；before_timer_exec；kernel 的 timer；`after_stop` hook；停的時間。

**不變的規矩**：未經確認不 push（每晚 23:00 例外）、不開新工作；刪檔要當場確認；交件走 `commit-request --line call-format-1207`（用 bash、檔名加引號）；`wf/user/` 只讀；arknights 凍結到至少 2026-12-14。
