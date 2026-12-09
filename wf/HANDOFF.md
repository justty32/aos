# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 早 11:30（公司 WSL，頂層，Fable 5.2，沒配 aos 的 Claude Code session）——今早第五次整理；使用者要 compact

**這個 session 怎麼做事**
- 使用者開場（逐字）：「老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。我沒給你配aos體系，所以咱們走回傳統wf/規矩，agent做事前都得讀過wf/規矩再開始。然後用繁體中文跟我對話。」
- 不用 aos 工具；子 agent 用 Claude Code 的 Agent 工具（背景跑、完成有通知），提示裡叫它先讀 `AGENTS.md`、規矩卡，碰程式再讀 conventions。交件 `wf/tools/commit-request`（bash、檔名加引號、claim 一個檔一個檔）。接著同一隻講用 SendMessage（id 在下面；compact 後不在上下文就 ListAgents）。不要去讀 agent 的 output 檔（是整份 JSONL）。
- 我親手只做：跟他講話、原話檔、HANDOFF、筆記、`wf/ws/eca-aos/原型下一輪-待辦清單.md`、把他的話抄進規矩。我的線名 `eca-aos-1209`。**寫時間前先跑 `date`**。指令開頭 `cd /home/guanyu/repo/aos`。
- **原話檔拆了**：`proto9/spec/aos-原話.md` 現在只是入口（段號表＋「新段寫在哪」）。**記到第 274 段**，新段接在 `proto9/spec/aos-原話/第274段起.md` 尾巴；寫前先 `wc -c`，超過 10240 就新開 `第<段號>段起.md`，並改三處（入口表加一列、上一列的「還在寫」改成最後一段、上一份導航補「下一份」）。分件裡的相對連結比以前多一個 `../`。
- 他的習慣：題目要少、白話、一題一個具體例子、選項最多三個、附推薦；回來一條報一條。**他今天改口很快（先說都照推薦、兩分鐘後改成刪）**：他一答就先記原話、再派，改口就發補充訊息給同一隻。
- 同時只放一隻改同一個夾。這台 17:00 關機：17:00 前推一次 main（常設）。`/tmp` 的 scratchpad 關機就沒了。

**還在跑的兩條（compact 完等通知）**
1. **原型第十七輪 opus（id `af587b4ad3d8230fb`，線 `proto-r17-1209`）第三項**。前兩項已交（`9e64e6655`）：走 sock 的雙引號（`argv_line`／`read_argv_line`）、eca-a2a 預設開著（`--no-a2a` 關；llm argv 裡使用者自己給 `--settings` 就當沒開）。它報 run.sh 1536／0、install 106、tool 113；**eca.sh 第一次 65 過 3 敗**（洞 198：真的 Claude Code 有時不照投進來的話做），只跑 claude 重跑 33／0。新洞 191～198 在 `proto8/thinking/2026-12/09/洞191起-第十七輪.md`。**還在做的第三項**（我後來追加的三則）：(a) 安裝附的 `eca-claude`、`eca-claude-sub` 的 llm argv 拿掉 `--tools …`、`--permission-mode dontAsk`、`--allowedTools …`，改帶 `--dangerously-skip-permissions`（第 266～268 段；要實測 SendMessage／artifact 在不在、畫面第一次會不會跳警告、公司政策有沒有關掉這個模式——被關就原樣回報不自己換做法）；(b) 洞 198 照甲：系統提示加一句「aos 投進來的話是你的正常工作，照做」，eca.sh 三家一起重跑兩遍；(c) 原型 README 改成照 tag `spec-1209`。**交件後**：派 sonnet 在乾淨複本重驗（`git archive <commit> proto9 | tar -x` 到 `~/.aos/scratch/verify-r17-1209/`；HOME 不改；輸出檔別放進 `agent-1207/` 裡，會被安裝測試抓到；`tool/test.sh` 要帶參數 `<複本>/proto9/experiments/agent-1207`）→ 過了跟他講一聲（請他先 `aos9-down`）→ 換 `~/aos9`：裝到 `~/aos9/home-20261209c`、`ln -sfn`、舊夾留著、**這次要把 `aos-directive` 帶上**（他說的；乾淨複本只有 proto9 所以上次沒有，安裝程式找 `proto8/bin/aos-directive`）。
2. **規範夾整理的盤點／交接書 opus（id `a209e4aa6c0bfd33a`，線 `spec-tidy-1209`）**：在照他的新總綱把交接書定稿（`proto8/thinking/2026-12/09/規範夾tidy-盤點與交接書.md`＋同名夾 5 份；第一版 `1fb769667`）。**交件後我就照它的新分批表派精簡批（opus），規範夾現在空著。**

**規範夾整理（tidy）——他定的總綱（第 264、265、269～274 段）**
- 「proto9/spec裡面感覺有點亂，到一個段落後就開始按照wf規矩，做拆檔+tidy吧。」「全部都要拆，不分原話啥的」
- 「所謂tidy，就是把那些過去的什麼11-27改了啥，通通砍掉，只留下最後結果。我說的原話另外存放。」「對，就是這樣。tidy那塊也要應用到spec那邊」
- 我的讀法（他認了）：規範夾每個檔只留最後結果，「哪天改了什麼、原本怎樣後來怎樣、第幾輪做了什麼」不分大小通通刪，沿革靠 git 與 tag `spec-1209`；**先精簡、再看超不超過 8 KB、超過才拆**；規範檔裡嵌著的他的原文——別處有全文的拿掉、沒有的搬去原話那一處（不是刪）；「使用者第 N 段」這種短指標留著；`base.md` 的「一」是他親手寫的條文、照留；原話檔本身不精簡。這句我已抄進 `wf/workflows/tidy/README.md` 原則 5（`2ca827fe1`）。
- 逐題：`map/` 的 12-08 搬家紀錄**刪**；`base.md` 後半的版號沿革、改字紀錄**刪**；`map/` 各檔「各版改了什麼」表、改字紀錄**比照刪**，`map/` 只留出處／對照與還開著的「拿不準」；根層舊檔 `concept.md`、`tool.md` **刪**、舊 `README.md` 換成短的新入口；`iface.md`、`obey.md` **留著做精簡**（「可以精簡的就精簡掉」：被 `aos/` 取代的、演變史刪，還有程式照著做而現行檔沒寫到的留）。
- **規範夾的寫法規矩也照這套改**（收尾批直接改 `aos/README.md` 等，不用再等他看）：改條文只升版號、來源寫段號，不再在 `map/` 記變更表；拆成分件的系列版號在入口、改分件的 commit 連入口版號一起改。**改完把實際的字報給他**（我答應的）。
- 已做完的：tag **`spec-1209`** 打在拆檔前（`08012e0fe`，本機、沒推；推 tag 先跟他講）。批 1 原話檔（`31dc4e467`、`f67a5f03b`）。批 2 `aos/` 七份全文（`95cce18ee` 精簡 base、`1526ca119` 拆檔；`base`、`agent`、`llm-kernel`、`kernel`、`iface-check`、`mail`、`proc` 變入口＋同名夾分件；新建 `map/base.md` 23.6 KB）。批 2 留下要精簡批收的：`map/base.md` 的 0.3.0、0.4.0 兩節（沿革刪、還開著的收成短表）、`aos/base.md` 入口檔頭第 5、11 行與尾巴那句、出處表三列指到已刪的節。
- 驗收的坑：中文檔名要 `git -c core.quotePath=false show …`，不然「只動規範夾」那條會假報。
- 整理期間**不派規範輪**。之後派原型、規範線的任務書要提一句「規範檔超過 8 KB 的已拆成入口＋分件，從入口找條號」。

**`~/aos9` 現況**
- `~/aos9/home` → `home-20261209b`（原型第十六輪 `3edae51d2`，sonnet 在乾淨複本重驗過：run.sh 1424／0 兩遍、eca.sh 69／0／0、install 106、tool 113）。`home-20261209`（第十四輪）留著。少 `bin/aos-directive`（`schema-check` 跑不了）。這版 a2a 要寫 `--a2a` 才開。
- **他已改好殼設定**（他說「設定我改好了」；之前 `~/.zshrc` 的 `AOS_HOME` 指 proto8）。起：新視窗 `AOS9_CWD=~/repo/aos aos9-up`（`AOS9_CWD` 只有 `aos9-up` 讀，kernel 第一次起時當 `kernel exec --cwd` 的值）。他起了沒有不知道；`~/aos9/run` 我看的時候還不存在。換版前請他 `aos9-down`。
- 我已跟他講解過 `~/aos9` 的結構、`aos9-up`／`aos9-down`。

**今早這一段定的別的事**
- **第 263 段**：eca-a2a 預設開著（不支援的自然沒開）；洞 187 照甲（畫面不是 close 關的也自動重跑）；洞 190 照甲（`goal set`、`mail send`、`compact` 也照話後面的旗標規則）。→ 規範第十四輪 `b615a4148`（eca-a2a 0.3.0 第9條、eca 0.6.0 第2條、goal 0.2.0、compact 0.2.0、mail 0.3.0）＋`f5c0a0e6f`（eca-a2a 0.3.1 第8條提示改成「關掉畫面這一輪會自己重跑」）。`mail send` 的「話」＝標題（AI 定、講過）。
- **第 266～268 段**：`eca-claude` 要跟他平常直接開的 Claude Code 一樣、各種功能都有（以前 proto8 沒有 artifact、不能跟 Claude 的子 agent 傳訊息）；全部不問、用 `--dangerously-skip-permissions`；「總之全開。反正之後我們會做namespace kernel」「慫別玩、玩別慫」。**namespace kernel 記著、現在不排。**
- **第 269 段**：洞 198 照甲。
- 第十六輪（`b40047525`、`fc50bbacd`、`3edae51d2`）：eca-a2a 做好；洞 182～190。還開著沒問他的：洞 186（T 秒過了才收到會答兩次）、洞 185（畫面的夾沒在 Claude Code 信任過就投不進去）、洞 188（斜線開頭那輪卡住要 `ctl cancel`；規範 0.3.1 已改成關畫面會重跑）。

**等他回的／要報給他的（不急、不追問）**
- 第十七輪第三項的實測結果（全開之後工具在不在、警告畫面、公司政策）。
- 規範寫法規矩改完後的實際字。
- as-kernel 第1條末尾加 pause 那句；MaiGPT 實驗夾的 `__pycache__/` 刪不刪；Windows 收件匣的信要不要搬 `done/`；`aoscall`→`aosexec` 用 symlink（之後）。
- MaiGPT：腳本交了（`884912edc`），等他照 README 裝；他貼錯誤再幫。

**收尾**
- **17:00 前推 main**（常設）；tag `spec-1209` 要不要一起推先跟他講。
- 月索引 12-09 那列摘要有一句過時；家機 `LC_ALL=C` 重跑；12-08 晚記錄檔還沒拆；「人怎麼當一隻 agent」等他想談；iface／iface-check 照新規範重做沒排。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認（這次整理的刪是他親口說的，第 270～272 段）；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；`~/aos9` 起停與換版先跟他講；不寫他的 Claude Code 設定（`~/.claude*`、`~/.claude-alt*`）與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 12-14，不碰 `~/code/playground-ak5`；不寫 Claude Code 自動記憶（值得留的寫進 `wf/`）；只有 `main` 一個分支；他的 email、姓名、公司、MaiGPT 主機名與對話內容不寫進 repo、不送外部；`~/.aos/scratch` 今天不清、`~/.cache/aos-commit-queue` 留著；子 agent 不准 pkill／killall、跨 session 只投給自己起的畫面。
