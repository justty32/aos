# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 早 09:35（公司 WSL，頂層，Fable 5.2，沒配 aos 的 Claude Code session）——今早第二次整理；討論告一段落，等三條線交件

**這個 session 怎麼做事**
- 使用者開場（逐字）：「老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。我沒給你配aos體系，所以咱們走回傳統wf/規矩，agent做事前都得讀過wf/規矩再開始。然後用繁體中文跟我對話。」
- 不用 aos 工具；子 agent 用 Claude Code 的 Agent 工具（背景跑、完成有通知），提示裡叫它先讀 `AGENTS.md`、規矩卡，碰程式再讀 conventions。交件 `wf/tools/commit-request`（bash、檔名加引號、claim 一個檔一個檔）。接著同一隻講用 SendMessage（**傳之前對一下 id 是哪一隻——今早傳錯過一次**）。
- 我親手只做：跟他講話、原話檔（`proto9/spec/aos-原話.md`，**記到第 254 段**）、HANDOFF、筆記、`wf/ws/eca-aos/原型下一輪-待辦清單.md`。我的線名 `eca-aos-1209`。**寫時間前先跑 `date`**（今早寫錯三次）。
- 他今早說過「你問的這些，我都不太懂」：題目要少、白話、一題一個具體例子，選項最多兩三個、附推薦。回來一條報一條。
- 同時只放一隻改規範夾、一隻改原型／安裝／工具夾。這台 17:00 關機：17:00 前推一次 main（常設）。`/tmp` 的 scratchpad 關機就沒了。

**今早定的（原話檔第 246～254 段）**
- **長出一個領域**（第 246 段）：幾種做法都可以，**正規做法是在自己的資料夾裡新增程式**。記錄檔 `proto8/thinking/2026-12/09/跑到一半多長出一個領域-1209.md`（記錄員線 `rec-domain-1209`，記到第四輪；之後這題再談就 SendMessage 給它）。
- **找法預設從深的開始**（第 247、252 段）：基礎通用規範 **0.3.0** 第4條（`e627edb9e`）——深的先、叫不動的可讀檔最後才算、`.exec` 不另立規則、誰能寫資料夾誰自己承擔；`.aosm` 寫 `"lookup": "shallow"` 改回淺的先；「往下走只認單純的名字」是 AI 補的、已講給他聽。實測報告 `proto8/thinking/2026-12/09/找法改deep實測-1209.md`。proc 0.4.1、eca 0.3.1 跟著改一句。
- **`agent ctl pause` 時 `X/state` 仍是 running**（第 249 段）：agent 領域的東西跟 proc 無關，agent 停下來不代表同物件的 kernel 功能也要停。條文沒動；建議加在 as-kernel 第1條末尾的那句他還沒點頭。
- **使用者專區拿掉，人類就當一隻普通的 agent**（第 250、251 段）：規範 `user.md` 標成已拿掉（`ed9bf9fd5`，檔留著）；llm介面 0.1.1、compact 0.1.2 跟著改。原型刪 `aos-user`、`user-brain` 兩個檔他點頭了（第 253 段）。「人怎麼當一隻 agent」還沒談、沒條文；llm 返回碼 3 與 agent 的擱著／`ctl retry` 先留著。
- **洞 164～168 與 12 項實作細節照推薦**（第 250 段，規範第七輪 `4ca4a4111`）：eca 0.3.0、新擴充 `aos-mcp` 0.1.0、安裝佈局 0.3.0、llm kernel 0.3.2、tooldef 0.3.0。洞 170～177（第 6 步的）照推薦（第 253 段，他沒逐項回）。
- **eca 畫面開著時，llm 那條路直接擋掉；以後出擴充用 a2a 接進畫面**（第 254 段）：eca **0.4.0** 第6條（`aaf141eaf`）。「畫面開著」＝tmux 裡那個 session 還在（規範那隻推薦的甲，**還沒問他**）。我的讀法「只在畫面開著時擋」已講給他、他沒說讀錯。proto8 的 a2a 做法在 `proto8/thinking/2026-11/13/eca-a2a-notify.md`。我問過他 a2a 那版要不要排在原型這輪之後馬上做，他還沒回。
- **MaiGPT 開工**（第 248、250 段）：公司可以、Chrome 可以裝 Tampermonkey、對話留不留要有選項（預設留）、只讓指定的 agent 用。設計 `proto8/thinking/2026-12/09/MaiGPT網頁聊天最小版做法-1209.md`。**還缺他在 MaiGPT 頁按 F12 給的六樣截圖**（輸入框、送出鍵、停止鍵、回答外框與複製鍵、新對話鍵與網址有沒有對話編號、登出／超長／問太快的反應）。
- **裝 `~/aos9` 試用**（第 248 段）：已裝在 `~/aos9/home-20261209`、`~/aos9/home` 連過去（HEAD `91474c4e9` 的版本：找法還沒改、使用者專區只是預設不裝）。**沒起任何東西**。要他自己做的已講：`~/.zshrc` 第 120～126 行、`~/.bashrc` 第 127～133 行 proto8 那段拿掉；加 `export AOS_HOME="$HOME/aos9/home"`、`export PATH="$AOS_HOME/bin:$PATH"`；新視窗 `AOS9_CWD=~/repo/aos aos9-up`。清單在 `proto9/install/README.md`「第 7 步照著裝」。他做了沒有不知道。

**今早交了的（都驗過或有測試數字）**
- `compact_reload.sh` 加 proto9 那條路（`b219669a0`）；最小工具包七支（`d4c1e4b73`）；`proto9/iface/tooldef`（`438d86ead`）；原型第十四輪（aos mcp、eca 接真 CLI、安裝程式；`2d42c5c297`、`7dabb52922`、`ec892efab0`，sonnet 重驗 `run.sh` 1358／0、安裝 62、工具包 102、`eca.sh` 47）；接手計劃第 6 步（`d3d1d86eb`：安裝程式補齊、`src/eca-claude`、短文件 `doc/agent.md`、`aos9-up`／`aos9-down`；安裝測試 102、真 Claude Code haiku 試過派下屬與 `kill -9` 後叫回來）。
- 規範五～九輪都交了，現在規範夾沒人在改。版號以 `proto9/spec/aos/README.md` 為準。

**09:35 還在跑的（完成會有通知）**
1. **原型第十五輪 opus（線 `proto-r15-1209`，13:00 前）**：A 找法改成深的先；B 拿掉使用者專區（`--rm` 只准刪 `aos-user`、`user-brain`）；C 十來個小項（state 寫 running、llm kernel 名單相對路徑、`peek status` 前綴、tooldef 0.3.0 檢查、iface-check 3 秒、洞 173 `--`、洞 174 下屬用不帶筆記的原始碼夾、測試 4.0 改等條件）；D eca 畫面開著時擋掉（條文已傳給它）。**不做**：as-kernel 可選、a2a、重裝 `~/aos9`。洞從 178 起。**它在等一題**：定義夾 S 裡的撞名（測試 4.2、4.3）——我問了他、還沒回（甲 條文加提醒；乙 定義夾放 `S/.aosm` 寫 `"lookup": "shallow"`，推薦乙加甲那句）；他答了要傳給它，並請規範那隻（上一隻規範 agent，SendMessage 可續）改 agent-src。
   回來要做：派 sonnet 在乾淨複本上重驗 → 跟他講過之後把 `~/aos9` 換新版（裝到新夾例如 `home-20261209b` → `aos9-down` → `ln -sfn` → `aos9-up`；他可能正在用，先問）。
2. **MaiGPT opus（線 `maigpt-build-1209`，11:30 前）**：做在新夾 `proto9/experiments/maigpt-1209/`（橋、小殼 `maigpt-llm`、Tampermonkey 腳本骨架、假聊天頁、`test.sh`）；網頁長相的東西集中在腳本檔頭設定區，等截圖再填。回來：報給他、提醒截圖。

**等他回的**
- 定義夾撞名：甲或乙（見上）。
- `.aosm` 的值叫 `shallow` 還是他早上說的 `top`（不回就 `shallow`）。
- 「畫面開著」怎麼算（不回就照甲：tmux 裡還在就算）。
- a2a 那版擴充要不要緊接著做（他整天開著畫面的話，下屬的信不會把 eca 叫起來）。
- as-kernel 第1條末尾加 pause 那句（加了升 0.1.1）。
- MaiGPT 的六樣截圖。
- 他沒回、不追問的：擴充是起的時候定死還是後來帶上（問過兩次；所以原型的 as-kernel 可選還沒法做）；timer 第9條字不改；昨晚的幾題（agent 要整份讀規範還是另給短用法、`ls` 樹狀檢視要哪種）。

**接下來排著的**
- 收尾：17:00 前推 main；規範穩了打 tag `spec-1209`（打與推 tag 先跟他講）→ 原型 README 改成照新 tag。
- a2a 擴充（等他說）；「人怎麼當一隻 agent」（等他想談）；iface／iface-check 照新規範重做（沒排）。
- 月索引 `proto8/thinking/2026-12/README.md` 12-09 那列的摘要有一句過時（「淺切法等他選」），現有的 `--op` 改不了，收工前手改或不管。
- 家機：`run.sh` 用 `LC_ALL=C` 重跑驗語系排序的假設；12-08 晚記錄檔（57 KB）還沒照主題拆。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認；`wf/user/` 只讀；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；**不寫、不刪 `~/aos-home`（他自己刪），不動他的行程；`~/aos9` 起停與換版先跟他講**；不印環境變數；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；`~/.aos/scratch` 今天測試在用、不清；`~/.cache/aos-commit-queue` 要留。
