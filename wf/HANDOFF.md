# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 早 10:40（公司 WSL，頂層，Fable 5.2，沒配 aos 的 Claude Code session）——今早第四次整理；使用者要 compact

**這個 session 怎麼做事**
- 使用者開場（逐字）：「老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。我沒給你配aos體系，所以咱們走回傳統wf/規矩，agent做事前都得讀過wf/規矩再開始。然後用繁體中文跟我對話。」
- 不用 aos 工具；子 agent 用 Claude Code 的 Agent 工具（背景跑、完成有通知），提示裡叫它先讀 `AGENTS.md`、規矩卡，碰程式再讀 conventions。交件 `wf/tools/commit-request`（bash、檔名加引號、claim 一個檔一個檔）。接著同一隻講用 SendMessage（compact 後 id 不在上下文裡，用 ListAgents 找；找不到就開新的一隻、叫它先讀相關的檔。傳之前對一下是哪一隻）。
- 我親手只做：跟他講話、原話檔（`proto9/spec/aos-原話.md`，**記到第 262 段**）、HANDOFF、筆記、`wf/ws/eca-aos/原型下一輪-待辦清單.md`。我的線名 `eca-aos-1209`。**寫時間前先跑 `date`**。跑完指令若 cwd 跑掉，下一個指令開頭 `cd /home/guanyu/repo/aos`。
- 他的習慣：題目要少、白話、一題一個具體例子、選項最多三個、附推薦；他會一路追問到懂（今早 sock 那題問了五句才定），耐心用例子講，別丟抽象選項。回來一條報一條。
- 同時只放一隻改規範夾、一隻改原型／安裝／工具夾。這台 17:00 關機：17:00 前推一次 main（常設）。`/tmp` 的 scratchpad 關機就沒了。

**還在跑的一條（compact 完等通知）＋剛交的一條**
0. **10:56 補記（compact 之後）**：**原型第十六輪已交**（`b40047525` 程式、`fc50bbacd` 測試、`3edae51d2` 文件；它報 run.sh 1424／0、eca.sh 69／0／0、install 106、tool 113；新洞 182～190）。接著同時派了兩隻：**sonnet 重驗**（乾淨複本 `~/.aos/scratch/verify-r16-1209/`，取 `3edae51d2`）、**原型第十七輪 opus（線 `proto-r17-1209`）**做走 sock 的雙引號（洞從 191 起，洞檔 `洞191起-第十七輪.md`）。重驗過了 → 在對話裡留一句 → 換 `~/aos9`（他說「繼續做，我去處理事情」，換版照下面寫的做法）。**要報給他、等他定的兩處跟規範對不上**：洞 187（規範 eca 0.5.0 只寫 close 才自動重跑；原型連畫面被 tmux 關掉、CLI 自己結束也重跑）、洞 190（agent 第1條的旗標規則規範只寫 say／ask；原型連 goal set、mail send、compact 也比照）。另：洞 186（T 秒過了才收到，同一句會答兩次）、洞 185（畫面的夾沒在 Claude Code 信任過就投不進去）、洞 188（斜線開頭的那輪一直卡住要 `ctl cancel`）。用法：eca 的 llm argv 在 CLI 名字後加 `--a2a`（改 T 用 `--a2a-wait S`），已開的畫面要關掉重開才算。下面第 1 條是交件前寫的，留著對照。
1. **原型第十六輪 opus（線 `proto-r16-1209`）**：eca 的擴充 eca-a2a（只做 Claude Code；codex、pi 照擋）＋中途加的三項：洞 180（eca 關畫面時自動 retry 被擋下的輪）、洞 181（叫工具只把 stdout 給模型；出廠工具靠 stderr 報錯的改印 stdout）、洞 179 甲（話後面 `-` 開頭當旗標、`--` 之後全算話；**引號那個寫法留到第十七輪**）。任務書寫死：不准寫 `~/.claude*`／`~/.claude-alt*`（設定只放測試 agent 自己的夾）、跨 session 只投給自己起的畫面、tmux 用暫存夾自己的伺服器、不准 pkill、不碰 `~/aos9`。洞從 182 起，洞檔 `proto8/thinking/2026-12/09/洞182起-第十六輪.md`。**交件後**：派 sonnet 在乾淨複本重驗（`git archive HEAD proto9 | tar -x`；`HOME` 別指到長路徑，會撞 sock 路徑長度上限）→ 過了再換 `~/aos9`（見下）。
2. **規範第十三輪已交（`16212942e`，10:45 補記）**：基礎通用規範 **0.4.0** 第3條a——參數裡有空白、換行、是空的、或以 `"` 開頭時，發起端寫成一個 JSON 字串；收的那邊以 `"` 開頭的那塊照 JSON 字串讀；引號沒關、關了緊接別的字算格式不對、不執行回非 0；只認雙引號；轉發的人參數要保持一樣。第7條那句拿掉。agent 0.4.1、介面檢查程式 0.2.1 跟著改一句。已白話報給他。AI 定的、他沒答的（都標在 `base.md` 檔尾）：認 JSON 全部跳脫、`"a"b` 算錯、`a"b` 當普通字。拿不準四件沒問他：空白包不包 TAB、連續空白、第4條「單純的名字」要不要排除帶空白的、各檔頭的基礎通用規範下限要不要拉到 0.4.0。**規範夾現在沒人在改。**

**交件之後排著的**
- **原型第十七輪**（等第十六輪交件、同一個夾）：走 sock 的雙引號——`aoslib.py` 送的三處（現在 `' '.join`）、收的一處（`.split()`）、`proto9/tool/lib/aostool/call.py`、`mail-exec`、舊的 `proto9/py/aos-call`；.in/.out 同格式。清單在 `wf/ws/eca-aos/原型下一輪-待辦清單.md` 最後一節。
- **換 `~/aos9`**：他說「等」——等第十六輪交件、重驗過再一次換（第十五輪的版本不單獨裝）。做法：從**乾淨複本**裝到 `~/aos9/home-20261209b`，`ln -sfn` 換 `~/aos9/home`，舊夾留著。現在 `~/aos9/home-20261209` 是第十四輪的版本、**沒起過任何東西**。動手前仍要跟他講一聲。他那邊要自己做的（做了沒有不知道）：`~/.zshrc` 第 120～126 行、`~/.bashrc` 第 127～133 行 proto8 那段拿掉；加 `export AOS_HOME="$HOME/aos9/home"`、`export PATH="$AOS_HOME/bin:$PATH"`；新視窗 `AOS9_CWD=~/repo/aos aos9-up`。新版注意事項：沒有 `--user-zone`、派下屬用 `src/eca-claude-sub`、舊的 `bin/user-brain`、`bin/aos-user` 新夾裡本來就不會有。
- **MaiGPT 等他裝**：腳本交了（`884912edc`，假頁面 `test.sh` 127／0；油猴裡一次都沒跑過）。步驟已講給他（README「他本人要做的」）：WSL 起橋 → Chrome 裝 Tampermonkey、貼 `maigpt.user.js` → 檔頭 `@match` 的 `MAIGPT-HOST-FILL-ME` 換成主機名（只改他油猴裡那份，repo 不寫主機名）→ 開 `https://<主機>/maigpt#aos` 釘選 → `curl …/status` 看 `"script": "online"`、`maigpt-llm` 印 `{"text": "ok"}`。第 6 步接進 agent 要先有跑著的 `~/aos9`。他卡住會貼畫面上的字來。已告訴他：每次開新對話、把整段歷史貼成一則；這條路不回用量、自動壓縮不會觸發、要手動 `agent compact`（要不要用字數估用量等他試用後說）。
- 收尾：**17:00 前推 main**；規範穩了打 tag `spec-1209`（打與推 tag 先跟他講）→ 原型 README 改成照新 tag。

**compact 之後這段定的（原話檔第 256～262 段）**
- **eca-a2a 五題**（第 256 段）：沒有寄件人時顯示 `aos-notify`（他提「aos notify」，`-` 是頂層推的，講過、他沒改）；CLI 忙也馬上投；投不進去擋掉、話留著；`/` 開頭不投（條文寫成整輪擋，AI 定的，講過）；先不列成 eca 必備。定稿 `ext/eca-a2a.md` **0.2.0**（`0c4477909`）。已告訴他的邊角：投進去 30 秒沒收算投不進去，CLI 晚收會答兩次（只記在 map）。
- **MaiGPT 字數上限 30 萬字**（第 257、258 段）：`maxChars` 預設 300000、算字元數、超過不送清楚失敗（做法是頂層定的，講過）。Windows session 實測：前端不擋、送 30 萬字元成功、真上限沒量到；頁面出錯時長得跟正常回答一樣（腳本靠開頭字樣判，`errorTexts`）。
- **洞 178、180、181 照推薦**（第 259 段）：規範第十二輪 `b28ed0972`——eca **0.5.0**（關畫面自動 retry，只重跑「照第6條擋下」的，畫面不是用 close 關的不重跑）、tooldef **0.4.0**（結果只算 stdout；他的話「工具想讓模型看到stderr，就自己把錯誤輸出到stdout」）、基礎通用規範 **0.3.1**（建議先開深的入口）。
- **洞 179 定甲**（第 259～261 段；第 260 段的乙作廢）：agent **0.4.0** 第1條——話後面碰到 `-` 開頭就當旗標、`--` 之後全算話。旗標夾在話中間（`hi -t 5 there`→話是 `hi there`）是頂層定的、講過。
- **走 sock 帶空白的參數：雙引號加回去**（第 262 段）：NUL 隔開他不要（「感覺好怪」）。規範第十三輪在寫。
- **`aoscall` 該改叫 `aosexec`**（第 262 段）：「先這樣，之後再用symlink弄」，記在待辦、不排進這幾輪。

**compact 之前今早定的（第 246～255 段，細節看 git 歷史裡上一版 HANDOFF `1f5c861c1`）**
- 長出一個領域：正規做法是在自己的資料夾裡新增程式。找法預設從深的開始（基礎通用規範 0.3.0 第4條；`.aosm` 寫 `"lookup": "shallow"` 改回）。原始碼夾撞名只加提醒，`.aosm` 的規定這幾版不動。
- `agent ctl pause` 時 `X/state` 仍是 running（agent 領域跟 proc 無關）。
- 使用者專區拿掉，人類就當一隻普通的 agent（規範 `user.md` 標成已拿掉、檔留著；原型兩個檔已刪）。「人怎麼當一隻 agent」還沒談。
- eca 畫面開著時 llm 那條路直接擋掉（eca 第6條）；a2a 擴充接進畫面。
- MaiGPT 開工（公司可以、只讓指定的 agent 用、對話留不留要有選項、預設留）；可以裝 `~/aos9` 試用。

**今天交了的（compact 之後）**
- 原型第十五輪（`9f5e63a42`、`29c704a36`、`77748163c`、`bdac9b78d`、`dc3206be9`；安裝與工具那半 `1c4ebde72`、`4912b27dc`、`c2ad57eeb`），sonnet 重驗對得上：`run.sh` 1332／0 兩次、安裝 106、工具包 113、真 CLI 53／0／0。它用過一次 pkill（自己報的，沒傷到別的）。
- 規範第十一輪（`0c4477909`）、第十二輪（`b28ed0972`）。版號以 `proto9/spec/aos/README.md` 為準。
- MaiGPT 腳本照真頁面填好（`884912edc`）；真頁面的事實在 `proto9/experiments/maigpt-1209/真頁面DOM-1209.md`。
- Windows 那個 session（cwd `/mnt/c/code/mine/simple_tools/aos`，那份 repo 停在昨晚的 `0ee84caf5`）：我寄兩封（09:40、09:56）、它回三封（09:50、09:54、10:10），都在它的 `wf/inbox/`（未追蹤的檔；讀 `/mnt/c` 加 `timeout`）。事情做完問他要不要收進 `done/`。Claude Code 的 Chrome 外掛不支援 WSL，要看網頁只能靠它。

**等他回的（不急、不追問）**
- as-kernel 第1條末尾加 pause 那句（「X agent ctl pause 停住的只是agent的輪；kernel那部分照常」，加了升 0.1.1）。
- 規範第十二輪列在「拿不準的」：`goal set`、`mail send` 的標題也能把字寫在後面，沒比照洞 179 改。
- MaiGPT 的實驗夾裡有個被 git 忽略的 `__pycache__/`，做腳本的那隻問要不要刪（刪檔要他當場點頭；不礙事）。
- 他沒回、不追問的：擴充是起的時候定死還是後來帶上；timer 第9條字不改；昨晚的幾題（agent 要整份讀規範還是另給短用法、`ls` 樹狀檢視要哪種）。

**更後面的**
- 「人怎麼當一隻 agent」（等他想談）；iface／iface-check 照新規範重做（沒排）；MaiGPT 的上傳檔案、深度研究（Windows session 都試通了，記在 DOM 文件，沒做）。
- 月索引 `proto8/thinking/2026-12/README.md` 12-09 那列的摘要有一句過時，現有的 `--op` 改不了，收工前手改或不管。
- 家機：`run.sh` 用 `LC_ALL=C` 重跑驗語系排序的假設；12-08 晚記錄檔（57 KB）還沒照主題拆。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；**不寫、不刪 `~/aos-home`（他自己刪），不動他的行程；`~/aos9` 起停與換版先跟他講**；不寫他的 Claude Code 設定（`~/.claude*`、`~/.claude-alt*`）；不印環境變數；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；`~/.aos/scratch` 今天測試在用、不清；`~/.cache/aos-commit-queue` 要留；使用者的姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務；`.aosm` 的規定這幾版不動。
