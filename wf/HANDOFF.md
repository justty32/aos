# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 早 09:45（公司 WSL，頂層，Fable 5.2，沒配 aos 的 Claude Code session）——今早第三次整理；使用者要 compact

**這個 session 怎麼做事**
- 使用者開場（逐字）：「老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。我沒給你配aos體系，所以咱們走回傳統wf/規矩，agent做事前都得讀過wf/規矩再開始。然後用繁體中文跟我對話。」
- 不用 aos 工具；子 agent 用 Claude Code 的 Agent 工具（背景跑、完成有通知），提示裡叫它先讀 `AGENTS.md`、規矩卡，碰程式再讀 conventions。交件 `wf/tools/commit-request`（bash、檔名加引號、claim 一個檔一個檔）。接著同一隻講用 SendMessage（**傳之前對一下 id 是哪一隻——今早傳錯過一次**；compact 後 id 不在上下文裡，用 ListAgents 找，或開新的一隻並叫它先讀相關的檔）。
- 我親手只做：跟他講話、原話檔（`proto9/spec/aos-原話.md`，**記到第 255 段**）、HANDOFF、筆記、`wf/ws/eca-aos/原型下一輪-待辦清單.md`。我的線名 `eca-aos-1209`。**寫時間前先跑 `date`**（今早寫錯四次）。
- 他今早說過「你問的這些，我都不太懂」：題目要少、白話、一題一個具體例子，選項最多兩三個、附推薦。回來一條報一條。
- 同時只放一隻改規範夾、一隻改原型／安裝／工具夾。這台 17:00 關機：17:00 前推一次 main（常設）。`/tmp` 的 scratchpad 關機就沒了。

**compact 完先做的**
1. **把 a2a 的五題攤給他**（他說 MaiGPT 忙完再看；都有推薦）。擴充 `eca-a2a` 0.1.0 擬稿已進規範夾（`fc77cd141`，`proto9/spec/aos/ext/eca-a2a.md`；題目全文在 `proto9/spec/aos/map/ext-eca-a2a.md`）；eca 0.4.1 第6條那句指路指到它、eca 檔頭還沒列。規範那隻用 Claude Code 2.1.340＋haiku 實測過：投得進開著的畫面、畫面顯示寄件人、人打到一半的字不被動、回答拿得回來。五題：
   - 1 畫面上寫誰寄的：甲 有寄件人寫那個名字、沒有的寫「aos通知中心」（推薦，同 proto8）；乙 一律「aos通知中心」；丙 一律 agent 自己的名字。
   - 2 CLI 忙的時候別人的話要不要馬上送：甲 馬上送（推薦，同他 11-13 裁的；回答可能混著他正在做的事）；乙 等這件答完再送。
   - 3 送不進去時（畫面裡是 codex、或 Claude Code 改版不認）：甲 擋掉、話留著（推薦）；乙 照 proto8 往畫面打字按 Enter（會動到輸入框）；丙 另起不開畫面的 CLI（他今天剛擋掉的路）。
   - 4 斜線指令（例 `agent say /compact`）從收件口進去不當指令：甲 擋掉、叫人在畫面上自己打（推薦）；乙 往畫面打字。
   - 5 eca 要不要把這個擴充列成必備：甲 現在列；乙 先不列、原型做通用一陣子再列（推薦，因為靠 Claude Code 沒寫進文件的格式）。
   他答了 → 請規範那隻照改 → 原型排第十六輪（第十五輪之後；「原型要怎麼做」的清單在規範那隻第十輪的回報裡，要點：開畫面時帶 `--settings`（`crossSessionInbound: accept`＋SessionStart／UserPromptSubmit／Stop 三個 hook）、`eca-llm` 畫面開著時投 socket 等回執與 Stop、照抄 proto8 的 `proto8/py/aos/agentlib/cli_a2a.py`、`cli_hook.py`、`cli_ask.py` 的 `live_a2a`、測試移植 `proto8/py/tests/test_cli_a2a.py`；先只做 Claude Code，codex、pi 照擋）。
2. **MaiGPT：等 Windows 那個 session 的回信。** Claude Code 的 Chrome 外掛不支援 WSL（官方文件明寫），所以他在 Windows 開了一個 Claude Code session（cwd `C:\code\mine\simple_tools\aos`＝`/mnt/c/code/mine/simple_tools/aos`，那份 repo 停在昨晚的 `0ee84caf5`）。我照 wf/inbox 協議寄了 `/mnt/c/code/mine/simple_tools/aos/wf/inbox/20261209T0940-eca-aos-wsl-REQUEST.md`（請它用外掛看 MaiGPT 頁面，回 11 樣的選擇器；不抄對話內容、不刪不改、不 commit）。回信會是同夾的 `…-claude-win-DONE.md`（`ls` 那個夾看；讀 `/mnt/c` 有時很慢，指令加 `timeout`）。收到 → 派 opus 把格子填進 `proto9/experiments/maigpt-1209/maigpt.user.js` 檔頭的 `CONFIG`（`input`、`sendButton`、`stopButton`、`answer`、`deleteChat`、`loginMark`、`errorBox`、`choicePanel`、`doneMark`、`@match`），重跑 `test.sh`（79 項）→ 帶他照 README 六步裝。只有他那邊試得出來的三件：Windows 的 Chrome 連不連得到 WSL 的 127.0.0.1（可先用假頁試）、背景分頁會不會被凍結、真的 Tampermonkey 認不認腳本（標頭前多了一行註解）。
3. **原型第十五輪交件**（通知會來）→ 派 sonnet 在乾淨複本上重驗 → 跟他講過之後把 `~/aos9` 換新版（裝到新夾例如 `home-20261209b` → `aos9-down` → `ln -sfn` → `aos9-up`；他可能正在用，先問）。

**今早定的（原話檔第 246～255 段）**
- **長出一個領域**（第 246 段）：幾種做法都可以，**正規做法是在自己的資料夾裡新增程式**。記錄檔 `proto8/thinking/2026-12/09/跑到一半多長出一個領域-1209.md`（記錄員線 `rec-domain-1209`，記到第四輪）。
- **找法預設從深的開始**（第 247、252 段）：基礎通用規範 **0.3.0** 第4條（`e627edb9e`）——深的先、叫不動的可讀檔最後才算、`.exec` 不另立規則、誰能寫資料夾誰自己承擔；`.aosm` 寫 `"lookup": "shallow"` 改回淺的先（他早上說的字是 top，沒要求改）；「往下走只認單純的名字」是 AI 補的、已講給他聽。實測報告 `proto8/thinking/2026-12/09/找法改deep實測-1209.md`。proc 0.4.1、eca 0.3.1 跟著改一句。
- **原始碼夾裡的撞名照甲**（第 255 段）：agent・原始碼 0.2.1 只加一句提醒（`73ef726d6`）；「有需要的話自己弄.aosm，我們這幾版規範先不管，aosm也不動」。原型自己出廠的原始碼夾撞到的，原型自己處理（已通知第十五輪）。
- **`agent ctl pause` 時 `X/state` 仍是 running**（第 249 段）：agent 領域的東西跟 proc 無關，agent 停下來不代表同物件的 kernel 功能也要停。條文沒動；建議加在 as-kernel 第1條末尾的那句（「X agent ctl pause 停住的只是agent的輪；kernel那部分照常」）他還沒點頭。
- **使用者專區拿掉，人類就當一隻普通的 agent**（第 250、251 段）：規範 `user.md` 標成已拿掉（`ed9bf9fd5`，檔留著）；llm介面 0.1.1、compact 0.1.2 跟著改。原型刪 `aos-user`、`user-brain` 兩個檔他點頭了（第 253 段）。「人怎麼當一隻 agent」還沒談、沒條文；llm 返回碼 3 與 agent 的擱著／`ctl retry` 先留著。
- **洞 164～168 與 12 項實作細節照推薦**（第 250 段，規範第七輪 `4ca4a4111`）：eca 0.3.0、新擴充 `aos-mcp` 0.1.0、安裝佈局 0.3.0、llm kernel 0.3.2、tooldef 0.3.0。洞 170～177 照推薦（第 253 段）。
- **eca 畫面開著時，llm 那條路直接擋掉；用 a2a 接進畫面的擴充要做**（第 254、255 段）：eca 0.4.0 第6條（`aaf141eaf`）。「畫面開著」＝tmux 裡那個 session 還在（已講給他、他沒反對）。
- **MaiGPT 開工**（第 248、250 段）：公司可以、Chrome 可以裝 Tampermonkey、對話留不留要有選項（預設留）、只讓指定的 agent 用。設計 `proto8/thinking/2026-12/09/MaiGPT網頁聊天最小版做法-1209.md`；程式 `proto9/experiments/maigpt-1209/`（`b65c826a9`，79 項全過）。
- **裝 `~/aos9` 試用**（第 248 段）：已裝在 `~/aos9/home-20261209`、`~/aos9/home` 連過去（HEAD `91474c4e9` 的版本）。**沒起任何東西**。要他自己做的已講：`~/.zshrc` 第 120～126 行、`~/.bashrc` 第 127～133 行 proto8 那段拿掉；加 `export AOS_HOME="$HOME/aos9/home"`、`export PATH="$AOS_HOME/bin:$PATH"`；新視窗 `AOS9_CWD=~/repo/aos aos9-up`。清單在 `proto9/install/README.md`「第 7 步照著裝」。他做了沒有不知道。

**今早交了的**
- `compact_reload.sh` 加 proto9 那條路（`b219669a0`）；最小工具包七支（`d4c1e4b73`）；`proto9/iface/tooldef`（`438d86ead`）；原型第十四輪（`2d42c5c297`、`7dabb52922`、`ec892efab0`，sonnet 重驗 `run.sh` 1358／0）；接手計劃第 6 步（`d3d1d86eb`）；MaiGPT 最小版（`b65c826a9`）。
- 規範五～十輪都交了，**現在規範夾沒人在改**。版號以 `proto9/spec/aos/README.md` 為準。

**還在跑的一條**
- **原型第十五輪 opus（線 `proto-r15-1209`，13:00 前）**：A 找法改成深的先；B 拿掉使用者專區（`--rm` 只准刪 `aos-user`、`user-brain`）；C 十來個小項（state 寫 running、llm kernel 名單相對路徑、`peek status` 前綴、tooldef 0.3.0 檢查、iface-check 3 秒、洞 173 `--`、洞 174 下屬用不帶筆記的原始碼夾、測試 4.0 改等條件）；D eca 畫面開著時擋掉。撞名那題的裁定（甲）已傳給它。**不做**：as-kernel 可選、a2a、重裝 `~/aos9`。洞從 178 起，洞檔 `proto8/thinking/2026-12/09/洞178起-第十五輪.md`。

**等他回的（不急）**
- a2a 五題（見上）。
- as-kernel 第1條末尾加 pause 那句（加了升 0.1.1）。
- 他沒回、不追問的：擴充是起的時候定死還是後來帶上（問過兩次；所以原型的 as-kernel 可選還沒法做）；timer 第9條字不改；昨晚的幾題（agent 要整份讀規範還是另給短用法、`ls` 樹狀檢視要哪種）。

**接下來排著的**
- 原型第十六輪：a2a（等五題）。
- 收尾：17:00 前推 main；規範穩了打 tag `spec-1209`（打與推 tag 先跟他講）→ 原型 README 改成照新 tag。
- 「人怎麼當一隻 agent」（等他想談）；iface／iface-check 照新規範重做（沒排）。
- 月索引 `proto8/thinking/2026-12/README.md` 12-09 那列的摘要有一句過時（「淺切法等他選」），現有的 `--op` 改不了，收工前手改或不管。
- Windows 那份 repo 的 `wf/inbox/` 裡我寄的信與之後的回信是未追蹤的檔，事情做完問他要不要收進 `done/`。
- 家機：`run.sh` 用 `LC_ALL=C` 重跑驗語系排序的假設；12-08 晚記錄檔（57 KB）還沒照主題拆。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；**不寫、不刪 `~/aos-home`（他自己刪），不動他的行程；`~/aos9` 起停與換版先跟他講**；不印環境變數；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；`~/.aos/scratch` 今天測試在用、不清；`~/.cache/aos-commit-queue` 要留；使用者的姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務。
