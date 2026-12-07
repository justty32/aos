# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-07 下午 16:20（公司 WSL，eca-aos，Opus 5.5）——第六次 compact 前：條文寫到第 126 段、原型第十輪交件；13 條正規流程草擬（11 條回來交件、4 條在跑）；回答頁在做

**狀態**：原話寫進兩份原話區到**第 132 段**（[agent介面-1207](../proto8/thinking/2026-12/07/agent介面-1207.md)、[UA](../proto9/user-advice/20261207-aos呼叫格式.md) 檔尾；131、132 隨本次交件）。條文到第 126 段（呼叫格式 v0.0.11、kernel v0.1.6、proc v0.1.3、原始碼 v0.1.5、執行中的本體 v0.1.13、安裝佈局 v0.1.0）。原型 `proto9/experiments/agent-1207` 第十輪：run.sh 716、real.sh 21 全過，洞到 99（83～99 未問）。本機領先 origin 約 114 個 commit，**16:50 照例 push**（16:45～17:00 不交件）。

**session 內授權**：照舊——原話逐字記兩份原話區（續記第 133 段起）；大題一次一題、甲乙表＋推薦；小細節 AI 定標「AI 取的」；交件走 `wf/tools/commit-request submit --line call-format-1207`（scratch msg 到 msg114，刪檔用 `--rm`）；只准 gpt／chatgpt 系模型；這台 zsh 的 `bash` 被包過，跑腳本用 `/bin/bash ./run.sh`。正規流程同時最多 5 條（第 130 段「多派三個名額」）。

**今天下午後段定的**：124 proto8 工具搬移、全景頁先不管，其餘都得做；125 使用者專區「把人類當llm」方向好（以後做讓人方便看 history、下 tool 的接口）；126 甲 agent 不另設 cwd（只有 kernel、proc 有）；127 以後 kernel 定期清停太久的 proc、同 id 再起時直接刪舊的；128 proto8 遷移後做 agent 樹 FUSE 掛載（`cd agents/.../workman-1 && say …`）；129、130 剩下的派出去、多三個名額；131 要互動式回答頁；132 要留備註的地方。

**正規流程草擬**（產物 `proto8/thinking/2026-12/07/<題>調查-1207/README.md`＋網頁 `proto9/docs/pages/drafts-1207/<頁>.html`，桌面 `aos-規範草擬-1207/`，目錄 index.html）：
- 已回來交件（11）：before_shell、log規範、使用者專區、tools-call、llm-kernel、timer、檢查時呼叫、比佈局常用詞、複合領域盟約、用量與compact、mail。各自拍板題在 README；要他特別看的：timer 第 1 題（11-10「改寄信」vs 115 甲）、比佈局第 2 題（跟 12-05 第 39 段反向）、盟約第 4 題（pause「各管各的」要他親自定）、mail 第 1 題推丙、第 5 題（跟 11-10「讀完就沒」反向）、用量與 compact 全是推的。
- **在跑（4）**：依格式自動配（auto-checker）、hook補事件（hook-started-rewrite）、eca、安裝（install）。都不 commit、不改 index（回來我補連結）。
- **回答頁子 agent 在跑**：`drafts-1207/answers.html`＋`questions.js`（題目資料分開；含洞 83～99；使用者專區第 1 題標已答甲）。

**下一步（compact 後）**
1. 各條回來：看報告 → 交件（README 夾＋頁；index 用 python 換「還沒擬好」那格成連結、複製到桌面）。
2. 回答頁回來：確認每題有備註欄，補**每份草擬一格、整頁一格總備註**（第 132 段），都進匯出；四條新草擬的題補進 `questions.js`；交件。
3. 16:50 push。
4. 等他貼回答（匯出文字）→ 逐題寫進條文／派原型第十一輪。

**以後另出一版的（先放著）**：使用者看 history／下 tool 的接口、kernel 清停太久的、agent 樹 FUSE、proto8 工具搬移、全景頁重規劃、quad-1206 照新規範改、proto8 安裝與公司五項。

**還開著（承前）**：頂層規範五題等 v0.2；新 fsm agent 要不要取代 `py/agent`；`ctl_split` 測試偶爾失敗。
