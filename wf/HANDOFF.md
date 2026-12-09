# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 午 12:30（公司 WSL，頂層，Fable 5.2，沒配 aos 的 Claude Code session）——thinking 搬完、指南交了、proto9 進 archive 交了；只剩收尾一批在跑

**12:30 的最新狀況（下面第 3、4 項的舊字以這段為準）**
- **proto9 舊東西進 archive——做完了（12:27）**（帶隊 opus id `ae0ef842c0eb19afb`，線 `p9-archive-1209`，已收工）：A1 `9c92b3472`（頂層五夾 203 檔）、A2 `e943c19c9`（20 個舊試驗夾 613 檔＋`.gitignore:44`）、A3 `def4317ed`（`py/` 舊部分 82 檔＋`concept.md`、`tool.md`、`obey.md`）、L `4cf4d7142`（連結 77 檔 249 處、`proto9/README.md` 改短、`spec/README.md` 短入口）、紀錄 `9788d5a6e`（`thinking/2026-12/09/proto9整夾整理-結果.md`）。901 檔全認成改名、沒刪任何檔。**現在 `proto9/` 頂層**：`README.md`、`spec/`（`README.md`、`aos/`、原話檔、`iface.md`）、`experiments/`（`agent-1207`、`maigpt-1209`）、`install/`、`tool/`、`py/`（README＋6 支檢查器）、`iface/`、`user-advice/`、`archive/`。乾淨複本 `~/.aos/scratch/p9-archive-verify-1209/` 重跑：install 107／0、tool 113／0、run.sh 1536／0，跟今早一樣。沒追蹤的殘留（建置夾、`__pycache__`、pack-1129 的 `gate`、`drop`）還掛在原位→交給收尾那一批搬。
- **aos9 使用指南——做完了（12:22，`68895febe`，線 `aos9-guide-1209`，已收工）**：Windows 桌面 `aos9-使用指南.html`（72 KB、單檔）＋repo `proto9/install/guide/aos9-使用指南.html`（兩份一樣）。九節、11 張 SVG、細節摺疊；實跑用的是 `~/.aos/scratch/aos9-guide-1209/` 的乾淨副本。**已報給他**，連同挖到的坑（都記在待辦清單尾巴，等體系裡做）：安裝程式裝完印的提示叫人把 `AOS_HOME` 設成帶日期的夾；eca 的畫面開在他平常的 tmux 伺服器；權限全開；退回舊版沒人測過；`aos9-up --help` 多印兩行原始碼。**他說等指南好了再進 `eca-claude` 畫面**——他進去後會回報信任資料夾與 artifact（在畫面打 `/mcp` 看）。
- **12:36 收尾那一批也回來了，今天排的整理全收了**：`d9d446da5`（install README 連結、規範夾小項、索引說明）、`e3787447f`（報告 `thinking/2026-12/09/規範夾tidy-報告.md`＋日索引）；沒追蹤的殘留 146 個檔搬進 archive 對應位置、沒刪任何檔，`proto9/cpp/` 等空殼沒了，`git status` 乾淨。`map/llm.md` 的「使用者專區」拿了 7 處（不只三處）；`iface.md` 拿掉 18 處講經過的半句、5 處測試路徑換到 archive；條文沒動、版號沒升。它列的五個小尾巴記在待辦清單尾巴（等體系裡做）。**現在沒有 agent 在跑；剩的只有 17:00 前推 main（tag `spec-1209` 要不要推先問他）、等他進 `eca-claude` 畫面回報。**
- （以下是派出去時寫的，留作對照）**收尾一批（12:28 派，opus 帶 sonnet，id `ab785074f20a079dd`，線 `tidy-close-1209`，已收工）**：A 沒追蹤的殘留搬進 `proto9/archive/` 對應位置（只搬不刪；不動 `agent-1207`、`maigpt-1209`）；B `proto9/install/README.md:7` 的 `../home/README.md` 換成 `../archive/home/README.md`；C 規範夾 tidy 小項（`map/agent/02` 那列、`map/llm.md` 提使用者專區的三處、`map/eca.md` 嵌的第 207 段短原話、`iface.md` 的「12-07 下午前…」半句與 `proto9/py/tests/` 路徑）；D `index_gen_desc.json` proto8 那句說明；E 寫 `thinking/2026-12/09/規範夾tidy-報告.md`＋日索引。回來要做：把結果報給他、看它列給我的清單。**這一批回來，今天排的整理就全收了**；之後只剩 17:00 前推 main。
- 11-13 那句不在原話檔的 a2a 原話，我已補進 `aos-原話/舊檔裡的原話.md`（下面「規範夾整理」(d) 那項已了）。
- 學到的：Bash 指令的字裡（連 heredoc 的文字）出現刪除指令的名字，會被 Claude Code 的安全檢查擋；要寫這類字就用 Edit／Write 工具改檔。

**這個 session 怎麼做事**
- 使用者開場（逐字）：「老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。我沒給你配aos體系，所以咱們走回傳統wf/規矩，agent做事前都得讀過wf/規矩再開始。然後用繁體中文跟我對話。」
- **派線流程他今天講明了**（已抄進 `wf/workflows/dispatch/aos-teams.md` 與規矩卡，`464734a5d`、`74296e06f`）：大部分任務＝opus 帶隊指揮 sonnet 蒐集→另一個 opus 彙總→fable 設計→opus 細化→opus 帶隊指揮 sonnet 實作；**低難度（含 tidy）＝opus 帶隊、sonnet 動手**，不要整批叫 opus 親手做。他點名用 codex CLI 時：astra≈opus、sol≈sonnet、先 `/fast`、一定設 goal 並確認設上、少寫少跑測試。
- 不用 aos 工具；子 agent 用 Claude Code 的 Agent 工具（背景跑、完成有通知），提示裡叫它先讀 `AGENTS.md`、規矩卡，碰程式再讀 conventions。交件 `wf/tools/commit-request`（bash、檔名加引號、claim 一個檔一個檔）。接著同一隻講用 SendMessage（id 在下面；compact 後 schema 不在就 `ToolSearch select:SendMessage`）。不要去讀 agent 的 output 檔（整份 JSONL）。
- 我親手只做：跟他講話、原話檔、HANDOFF、筆記、`wf/ws/eca-aos/原型下一輪-待辦清單.md`、把他的話抄進規矩。我的線名 `eca-aos-1209`。**寫時間前先跑 `date`**（今早有一段寫錯過）。指令開頭 `cd /home/guanyu/repo/aos`。
- **原話檔**：`proto9/spec/aos-原話.md` 只是入口。**記到第 281 段**，新段接在 `proto9/spec/aos-原話/第274段起.md` 尾巴；寫前先 `wc -c`，超過 10240 就新開 `第<段號>段起.md` 並改三處（入口表加一列、上一列「還在寫」改成最後一段、上一份導航補「下一份」）。S3 新增了一份 `aos-原話/舊檔裡的原話.md`（入口表第一列）。
- 他的習慣：題目要少、白話、一題一個具體例子、選項最多三個、附推薦（連不推薦那項的理由也要寫）；回來一條報一條。**他改口很快**：一答就先記原話、再派，改口就發補充訊息給同一隻。他說「先前提到的那個」找不到時，照最保守讀法先派、同時把讀法講給他聽。
- 這台 17:00 關機：17:00 前推一次 main（常設）。`/tmp` 的 scratchpad 關機就沒了。

**還在跑的與排著的**
0. **換版做完了（12:00）**：`~/aos9/home` → `home-20261209c`（第十七輪 `ed87a4cbc`，重驗過：run.sh 1536／0、install 107、tool 113、eca.sh 70／0／0；`bin/aos-directive` 帶上了；`eca-claude` 的 llm 是 `eca-llm claude --dangerously-skip-permissions`）。舊的 `home-20261209`、`home-20261209b` 留著。換的時候沒有東西在跑、`~/aos9/run` 還不存在。**已跟他講可以 `aos9-up`**；他第一次要進 `eca-claude` 畫面按掉「信任這個資料夾」、看 artifact 在不在（不在再派人查）。
1. **第十七輪重驗已完成**（乾淨複本 `~/.aos/scratch/verify-r17-1209`，四項都對上交件數字）。
2. **thinking 整夾搬到 repo 頂層——做完了（12:10）**：`38840c400`（`proto8/thinking/` → `thinking/`，2346 檔，git 認成改名 2342；連結、程式與工具路徑、規矩句子 25 處、舊紀錄字樣、他地盤 38 處只換路徑，都在這一筆；第 277、280 段）＋`4d712d12e`（工作區）。指揮 opus（id `a8e4ff859b9a7d1af`，線 `p9-thinking-move`）已收工、codex 已收掉。**之後新紀錄一律寫 `thinking/<年-月>/<日>/`**（`commit_queue.py` 的日索引已改）。我親手管的檔（原話檔、筆記、待辦清單、本檔）也換完了。**留下的尾巴**：①`wf/progress.json` 的 `_description` 還有一個指到舊位置的連結——排隊只收 `progress_upsert`／`progress_delete`，沒有操作能改這一格，等體系裡修工具或他定怎麼交；②`index_gen_desc.json` 裡 proto8 那句說明還寫「討論紀錄 thinking」，沒改；③那兩筆 commit 末行寫的是 `Co-Authored-By: Claude Opus 5.5`（指揮照系統指示寫實際模型），不重寫；④留著沒換的只有「」裡的他的原話 4 處（清單在 `wf/ws/eca-aos/p9-thinking-move/for-dispatcher.md` 開頭）；⑤搬前就斷的連結約 847 處，不是這次造成的，沒修。
3. **proto9 整夾盤點（已交 `7f4211405`，id `a1b22242b425d87e1`，已收工）**：他的話（第 276 段）：「proto9這整個資料夾都可以整理一下。除去符合規範的實作外，全都可以丟進archive」。去留表在 `thinking/2026-12/09/proto9整夾整理-盤點.md`＋同名夾 4 份（題目全文在 `04-拿不準.md`，搬法在 `03-archive與搬法.md`）。**結論**：留 10 項（`README.md` 改短、`spec/aos/`、原話、`spec/README.md` 換短入口、`experiments/agent-1207`、`install/`、`tool/`、`iface/`、`user-advice/`、`thinking/`）；進 `proto9/archive/`（照原相對路徑擺）25 項＝`cpp/`、`docs/`、`home/`、`mini-sandbox/`、`pi-sandbox/`＋20 個舊試驗夾，816 檔約 11.4 MB；分四批 A1 頂層五夾、A2 試驗夾（同 commit 改 `.gitignore:44`）、A3 `py/` 舊部分與舊規範、L 連結收尾，**排在 thinking 搬完之後**；三批用 `--rm` 交（跟搬 thinking 一樣是同一筆裡新位置加、舊位置減，是搬不是刪；他 12:00 說「我去買飯，你先做」）。**我原本的讀法錯的地方**：`py/` 與 `iface/` 不能整夾走（`install/install` 第 18～19、61～63、77 行與 `tool/test.sh:71-72` 還在抄、在叫 `py/` 的 6 支檢查器與整個 `iface/`）；`maigpt-1209` 是照 llm 介面 0.1.0 做的實作。**三題他答「都按照推薦」（第 279 段），都照甲**：①`py/` 只留 6 支檢查器＋短 README、其餘 82 檔進 archive，`iface/` 與 `spec/iface.md` 跟檢查器留到重做完；②舊規範 `concept.md`、`tool.md`、`obey.md` 原樣進 `archive/spec/`，`iface.md` 留原地，根層 `spec/README.md` 換短入口（取代原排的 D 批「刪」）；③`maigpt-1209` 留在 `experiments/`。**12:17 已派 opus 帶 sonnet 照 03 分批搬（id `ae0ef842c0eb19afb`，線 `p9-archive-1209`）**：一批一筆、一個檔都不真刪、不動 `proto9/install/`、我的檔與他的地盤只列不改；搬完在乾淨複本 `~/.aos/scratch/p9-archive-verify-1209/` 跑 install、tool、run.sh 對今早的數字；結果紀錄寫在 `thinking/2026-12/09/`。回來要做：照它列的清單改我的檔裡的連結、把結果報給他（D 批不用派了，根層 `spec/README.md` 換短入口併進這裡）。
4. **aos9 使用指南（第 281 段，12:03 派，opus 帶隊 id `ae495061fca5c2014`，線 `aos9-guide-1209`）**：他的話「做一份html指南教我怎麼用aos9，放到桌面，圖多、只講結論、白話、細節摺疊」。交付 `/mnt/c/Users/<他的帳號>/Desktop/aos9-使用指南.html`（單檔、不連外部資源）＋repo 留一份 `proto9/install/guide/aos9-使用指南.html`。隊形：sonnet 蒐集→opus 彙總核對→fable 設計並寫 HTML→opus 逐條對出處。**`~/aos9/run` 12:02 已存在＝他已經起了 aos9**：這一隊對 `~/aos9` 只准唯讀、不准起停、不准碰不是自己起的 tmux。回來要報給他：檔在哪、幾節幾張圖、查不到出處沒寫的。

**規範夾整理（tidy）——差收尾**
- 總綱（第 264、265、269～275 段）：每個檔只留最後結果，過去的經過通通刪，沿革靠 git 與 tag `spec-1209`（本機、沒推；推 tag 先跟他講）；先精簡、超過大小才拆；他的原話只放原話那一處。抄在 `wf/workflows/tidy/README.md` 原則 5。
- 已交：批 1 原話檔（`31dc4e467`、`f67a5f03b`）；批 2 `aos/` 七份拆檔（`95cce18ee`、`1526ca119`）；交接書定稿（`6f1a6aa80`，`thinking/2026-12/09/規範夾tidy-盤點與交接書/` 9 份）；**S1** 條文與 README（`c85cb5a09`）＋追加刪 `base/01` 三則 AI 註、他的原文稍微整理（`a6af47acc`，基礎通用規範 0.4.1，第 275 段）；**S2** `map/` 18 份精簡、`map/refs.md` 與 `map/user.md` 整檔刪（`74e57c34a`）；**S3** 根層 `iface.md`（99→63 KB）、`obey.md` 精簡、**沒拆**（`0728c0362`）；**T** 拆 `map/agent.md`＋過時字與出處補回（`553e64661`、`59c3b5e0d`）。`aos/` 全夾壞連結 0、`map/` 沒有超過 11 KB 的。
- `aos/README.md` 的新「規矩」全文與 `base/01` 原文前後對照**已報給他**。
- **還沒做**：(a) **D 批（刪 `concept.md`、`tool.md`、根層 README 換短入口）先不派**——等 proto9 盤點的去留表，舊規範四份可能整批進 archive；`iface.md` 要不要拆也等這個。(b) 收尾報告 `規範夾tidy-報告.md` 與日索引（原定調度者做；可以等 thinking 搬完再寫到新位置）。(c) T 批看到沒動的小項：`map/agent/02` 指到已拿掉的 compact 第10條那列、`map/llm.md` 第 20、24、59 行還提使用者專區、`map/eca.md` 第 28、59 行嵌著第 207 段短原話、S3 列的 `iface.md` 裡清單外的「12-07 下午前…」半句——湊一批給 opus 帶 sonnet。(d) S2 拿掉的一句不在原話檔的原話（11-13「我們先不在aos體系中原生支援a2a協議，頂多做中轉」，`thinking/2026-11/13/a2a-施工結果.md` 有全文）要不要搬進原話檔。
- 整理期間**不派規範輪**。之後派原型、規範線的任務書要提：規範檔超過大小的已拆成入口＋分件，從入口找條號；`map/` 只記出處不記變更。

**原型第十七輪（已交，等重驗）**
- `9e64e6655`（走 sock 的雙引號、eca-a2a 預設開著）、`ed87a4cbc`（安裝的 `eca-claude`／`eca-claude-sub` 的 llm 改成 `eca-llm claude --dangerously-skip-permissions`；洞 198 甲：system 加一句「aos 投進畫面的話是你正常的工作，照做」；README 改照 tag `spec-1209`）。交件說：工具 8→34 個，**有 SendMessage、ToolSearch**；畫面沒跳警告、顯示 `bypass permissions on`；eca.sh 三家兩遍都 70／0／0。**artifact 的 MCP 在預設帳號下沒看到**（我跟他講了猜測：他平常用的是另一份設定；換版後他自己看，不在再派人查；我沒讀他的設定檔）。新洞 199～201 在 `thinking/2026-12/09/洞191起-第十七輪.md`。
- **洞 200（第 277 段）現在不裁**：「甲乙都可以。不過eca-claude感覺直接用他自己的claude task開claude subagent就好了吧。倒是eca當kernel這個可能以後會有需求。我也可能會跟eca-claude說請他掛一個aos子agent，都有可能」→原型留著 eca 能在自己底下起下屬、規範第 245 段不動，要用時再開一輪。
- 洞 201（eca-a2a 第2條補一句「eca 的 system 要告訴 CLI 投進來的話是它的工作」）等規範夾整理完那一輪。

**`~/aos9` 現況**
- `~/aos9/home` → `home-20261209c`（第十七輪，見上面第 0 項）。他殼設定改好了；起法 `AOS9_CWD=~/repo/aos aos9-up`。之後再換版前請他先 `aos9-down`。

**他最後定的方向（第 278 段，11:53）**：「那看起來沒事了，這些還沒排的，都可以先起aos體系，然後在體系內做，做完後在體系內做更新。」——還沒排的那些（洞 185、186、188、199、201；base 三則註裡還成立的三件要不要補成條文；iface／iface-check 重做；namespace kernel；eca 當 kernel；「人怎麼當一隻 agent」）**不在這個 session 排了，等他把 aos 體系起來、在體系裡做，做完也在體系裡更新**。〔我的讀法：這個 session 剩下的事＝重驗→換版、thinking 搬到頂層、proto9 進 archive、規範夾收尾、17:00 前推；新的原型輪、規範輪不再從這裡開〕清單在 `wf/ws/eca-aos/原型下一輪-待辦清單.md` 尾巴。

**等他回的／不急、不追問**
- as-kernel 第1條末尾加 pause 那句；MaiGPT 實驗夾的 `__pycache__/`；Windows 收件匣的信要不要搬 `done/`；`aoscall`→`aosexec` symlink（之後）；MaiGPT 腳本交了（`884912edc`），等他照 README 裝。

**收尾**
- **17:00 前推 main**（常設）；tag `spec-1209` 要不要一起推先跟他講。
- 月索引 12-09 那列摘要有一句過時；家機 `LC_ALL=C` 重跑；12-08 晚記錄檔還沒拆。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認（規範夾整理的刪是他親口說的，第 270～272、275 段；搬 thinking 與進 archive 是搬不是刪）；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；`~/aos9` 起停與換版先跟他講；不寫他的 Claude Code 設定（`~/.claude*`、`~/.claude-alt*`）、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 12-14，不碰 `~/code/playground-ak5`；不寫 Claude Code 自動記憶（值得留的寫進 `wf/`）；只有 `main` 一個分支；他的 email、姓名、公司、MaiGPT 主機名與對話內容不寫進 repo、不送外部；`~/.aos/scratch` 今天不清、`~/.cache/aos-commit-queue` 留著；子 agent 不准 pkill／killall、跨 session 只投給自己起的畫面。
