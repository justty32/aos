# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 午 12:40（公司 WSL，頂層，Fable 5.2，沒配 aos 的 Claude Code session）——今天排的整理全收了；他要 compact；沒有 agent 在跑

**13:30 補（compact 之後發生的，先讀這段）**
- 他說 `aoscall` 介面現在就做（第 283 段：跟著 `cd` 走、同名誰贏吃環境變數預設真指令贏、算工具包）；又說「aos9我停掉了，可以裝」（第 284 段）。原話檔記到第 284 段（尾檔約 9.1 KB，下一段多半要開新檔）。
- 一隊做完交了：`60d3476ec`（程式、測試、README、條文草稿）、`d0f155b1d`（回報 `wf/ws/eca-aos/p9-aoscall-shell/for-dispatcher.md`）。新檔 `proto9/experiments/agent-1207/aoscallsh.py`、`aoscall-shell.zsh`、`tests/shell.sh`（27/0，沒掛進 `run.sh`）；三套 1536/0、108/0、113/0。變數叫 `AOS_CALL_PREFER`（`command` 預設／`target`），不要 export。正式規範沒動，草稿在 `thinking/2026-12/09/aoscall介面-條文草稿-1209.md`。
- **`~/aos9/home` 現在指 `home-20261209d`**（含這個介面；沒起過）。舊三個 home 與 `run/` 沒動。
- 等他：試介面；看條文草稿要不要進規範；`AOS_CALL_PREFER` 要不要換掉 `AOS_` 前綴；沒在跑的 agent 補不出 `say`／`ask`（要補得改 agent 規範）。這些坑記在待辦清單尾巴。
- 沒有 agent 在跑，還沒 push（17:00 前照例推一次 `main`；`spec-1209` tag 先問他）。

**這個 session 怎麼做事**
- 使用者開場（逐字）：「老規矩，事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。我沒給你配aos體系，所以咱們走回傳統wf/規矩，agent做事前都得讀過wf/規矩再開始。然後用繁體中文跟我對話。」
- **派線流程**（已抄進 `wf/workflows/dispatch/aos-teams.md` 與規矩卡）：大部分任務＝opus 帶隊指揮 sonnet 蒐集→另一個 opus 彙總→fable 設計→opus 細化→opus 帶隊指揮 sonnet 實作；**低難度（含 tidy）＝opus 帶隊、sonnet 動手**。他點名用 codex CLI 時：astra≈opus、sol≈sonnet、先 `/fast`、一定設 goal 並確認設上、少寫少跑測試。
- 不用 aos 工具；子 agent 用 Claude Code 的 Agent 工具（背景跑、完成有通知），提示裡叫它先讀 `AGENTS.md`、規矩卡，碰程式再讀 conventions。交件 `wf/tools/commit-request`（檔名加引號、claim 一個檔一個檔）。接著同一隻講用 SendMessage（compact 後 schema 不在就 `ToolSearch select:SendMessage`）。不要去讀 agent 的 output 檔。
- 我親手只做：跟他講話、原話檔、HANDOFF、筆記、`wf/ws/eca-aos/原型下一輪-待辦清單.md`、把他的話抄進規矩。我的線名 `eca-aos-1209`。**寫時間前先跑 `date`**。指令開頭 `cd /home/guanyu/repo/aos`。
- **原話檔**：`proto9/spec/aos-原話.md` 只是入口。**記到第 282 段**，新段接在 `proto9/spec/aos-原話/第274段起.md` 尾巴（現在約 8.1 KB）；**寫前先 `wc -c`，超過 10240 就新開 `第<段號>段起.md`** 並改三處（入口表加一列、上一列「還在寫」改成最後一段、上一份導航補「下一份」）——下一段很可能就要開新檔。
- 他的習慣：題目要少、白話、一題一個具體例子、選項最多三個、附推薦（連不推薦那項的理由也要寫）；回來一條報一條。他改口很快：一答就先記原話、再派。
- **今天學到的做事細節**：①放行大筆搬動前自己跑 `commit-request claims`，過期佔位用 `release --line <線> "<檔>"` 放；②Bash 指令的字裡（連 heredoc 的文字）出現刪除指令的名字會被 Claude Code 的安全檢查擋——這類字用 Edit／Write 工具寫；③整夾搬的任務書要寫「git 沒追蹤的跟著搬、不刪」，不然舊夾空殼會掛著；④`wf/progress.json` 排隊只收 op，`_description` 改不到。
- 這台 17:00 關機：17:00 前推一次 main（常設）。`/tmp` 的 scratchpad 關機就沒了。

**今天做完的（都已報給他）**
1. **原型第十七輪＋換版**：`9e64e6655`、`ed87a4cbc`；重驗 run.sh 1536／0、install 107、tool 113、eca.sh 70／0／0。`~/aos9/home` → `home-20261209c`（帶 `aos-directive`；`eca-claude` 的 llm 是 `eca-llm claude --dangerously-skip-permissions`）；舊的 `home-20261209`、`home-20261209b` 留著。
2. **thinking 整夾搬到 repo 頂層**（第 277、280 段）：`38840c400`（`proto8/thinking/` → `thinking/`，2346 檔；連結、程式與工具路徑、規矩句子、舊紀錄字樣、他地盤 38 處只換路徑都在這一筆）＋`4d712d12e`。**之後新紀錄一律寫 `thinking/<年-月>/<日>/`**。我管的檔也換完（`3488ea6e8`）。
3. **proto9 舊東西進 archive**（第 276、279 段）：`9c92b3472`、`e943c19c9`、`def4317ed`、`4cf4d7142`、紀錄 `9788d5a6e`（`thinking/2026-12/09/proto9整夾整理-結果.md`）。901 檔全認成改名。**現在 `proto9/` 頂層**：`README.md`、`spec/`（短入口 `README.md`、`aos/`、原話檔、`iface.md`）、`experiments/`（`agent-1207`、`maigpt-1209`）、`install/`、`tool/`、`py/`（README＋6 支檢查器）、`iface/`、`user-advice/`、`archive/`。乾淨複本重跑三套測試數字不變。
4. **aos9 使用指南**（第 281 段）：`68895febe`。Windows 桌面 `aos9-使用指南.html`＋repo `proto9/install/guide/aos9-使用指南.html`（兩份一樣；九節、11 張圖、細節摺疊）。之後指南有改，桌面那份要一起換。
5. **整理收尾**：`d9d446da5`（install README 連結、規範夾小項、索引說明）、`e3787447f`（`thinking/2026-12/09/規範夾tidy-報告.md`）。規範夾 tidy 到此全收：`proto9/spec/` 838→463 KB、`map/` 392→123 KB、壞連結 0；tag `spec-1209`（本機、沒推）是整理前的樣子。之後派原型、規範線的任務書要提：規範檔超過大小的已拆成入口＋分件，從入口找條號；`map/` 只記出處不記變更；規矩在 `proto9/spec/aos/README.md`。
6. **沒追蹤的建置產物刪了**（他 12:36 當場說「可以直接刪掉」，第 282 段）：`proto9/archive/` 底下 146 個沒追蹤的檔（三個 cpp `build/`、`aos-run-1130/build/`、六個 `__pycache__/`、pack-1129 的 `gate`、`drop`、空夾 `probes/`）全刪，清單留在 `~/.aos/scratch/p9-archive-untracked-1209/list-before.txt`；git 有追蹤的沒碰。archive 裡 pack-1129 有 7 條符號連結因此指不到東西（預期內，沒修）。已報給他。

**他最後說的（第 282 段，12:36；都記進原話檔與待辦清單了）**
- 安裝程式裝完印帶日期的 `AOS_HOME` 路徑：**是 feature，不修**。
- 退回舊版沒測過：**不用管**，舊版他沒用過。
- **要記的待辦**：`aos9-down` 之後 tmux 伺服器還留著這件事，找時間做（eca 的畫面開在他平常那個 tmux 伺服器；不能整台關）。
- **新想法（還沒定）**：`aoscall` 不帶參數→進一個像 repl／ssh 的介面，目標是 cwd，裡面直接打 `agent say "hello"`；**介面要還是 zsh**；打 `agent`、空白、tab 要跳出能做什麼。我的想法（已講給他聽，全文在待辦清單尾巴）：不帶參數時起一個**子 zsh**（暫時的 `ZDOTDIR` 先讀他原本的設定，不改他的 `~/.zshrc`），加三樣——提示字多一段、zsh 不認得的第一個字整行轉給 `aoscall <cwd>`（`command_not_found_handler`）、掛一支補全函式去問目標資料夾的介面。等他定三小題：目標跟不跟著 `cd` 走（推薦跟著走）、跟真的指令同名時誰贏（推薦真的指令贏）、算哪一份規範的事。**他沒說要現在做；照第 278 段，等體系裡做，除非他改口。**

**方向（第 278 段）**：「這些還沒排的，都可以先起aos體系，然後在體系內做，做完後在體系內做更新。」——新的原型輪、規範輪不從這個 session 開。清單全在 `wf/ws/eca-aos/原型下一輪-待辦清單.md` 尾巴幾節（洞 185、186、188、199、200、201；base 三則註裡還成立的三件；iface／iface-check 重做；namespace kernel；eca 當 kernel；「人怎麼當一隻 agent」；thinking 搬家的尾巴；指南挖到的坑；整理收尾列的五個舊路徑；tmux 伺服器；`aoscall` 介面）。

**`~/aos9` 現況**
- `~/aos9/home` → `home-20261209c`。**`~/aos9/run` 12:02 起就存在＝他已經起了 aos9**：任何 agent 對 `~/aos9` 只准唯讀、不准起停、不准碰不是自己起的 tmux。之後再換版前請他先 `aos9-down`。
- **他還沒進 `eca-claude` 畫面**（說等指南好了再說；指南已在桌面）。他進去後會回報：「信任這個資料夾」按掉後正不正常、artifact 在不在（畫面裡打 `/mcp` 看）。artifact 不在就派人查（第十七輪交件時在預設帳號下沒看到；我猜是他平常用另一份設定，沒讀他的設定檔）。

**等他回的／不急、不追問**
- `aoscall` 介面的三小題（上面）。
- as-kernel 第1條末尾加 pause 那句；MaiGPT 實驗夾的 `__pycache__/`；Windows 收件匣的信要不要搬 `done/`；`aoscall`→`aosexec` symlink（之後）；MaiGPT 腳本交了（`884912edc`），等他照 README 裝。
- 搬 thinking 那兩筆 commit 署名寫的是 Opus 5.5（實際動手的模型），已跟他講，沒重寫。

**收尾**
- **17:00 前推 main**（常設）；tag `spec-1209` 要不要一起推先問他。
- 月索引 12-09 那列摘要有一句過時；家機 `LC_ALL=C` 重跑；12-08 晚記錄檔還沒拆。

**不變的規矩**：未經確認不 push（公司 17:00、家裡 23:00 例外）、不開新工作；刪檔要當場確認（今天的刪都是他親口說的：第 270～272、275、282 段）；`wf/user/` 只讀（今天換路徑那次是他點頭的，第 280 段，只此一次）；他親手寫的 `proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；`~/aos9` 起停與換版先跟他講；不寫他的 Claude Code 設定（`~/.claude*`、`~/.claude-alt*`）、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 12-14，不碰 `~/code/playground-ak5`；不寫 Claude Code 自動記憶（值得留的寫進 `wf/`）；只有 `main` 一個分支；他的 email、姓名、公司、MaiGPT 主機名與對話內容不寫進 repo、不送外部；`~/.aos/scratch` 今天不清、`~/.cache/aos-commit-queue` 留著；子 agent 不准 pkill／killall、跨 session 只投給自己起的畫面；打與推 tag 先跟他講。
