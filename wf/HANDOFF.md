# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-10 早 10:28（公司 WSL，頂層，Fable 5.2，使用者直接開的 Claude Code、設定夾 `~/.claude-alt`，**不是** `~/aos9` 裡的 `eca-claude`）——他說「整理一下吧，我先compact後繼續」；**兩條線在跑**（wca 第五站、`chores-1210b`）；**16:45～17:00 要 push**

**一句話**：他 07:55 開工（「事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。用繁體中文跟我對話」）。今天做完：ext 第四、五筆、規範跟上、iface-check 重做、洞清單 35 題、拆檔、雜活、p9ft（FUSE 樹）九項修正；**wca（webchat agent）走完設計與細化、實作做到步 5**；LiteLLM proxy 10:20 前後他開了。詳細流水帳在 `wf/ws/eca-aos/notes.md`（現況段＋12-10 流水帳，`f9240d7ed`）。

**compact 後第一件事**：等兩條線的通知（不輪詢）；他回話先記原話（第 356 段起，寫在 `proto9/spec/aos-原話/第352段起.md`，現在 4018 bytes，上限 10240，寫前跑 `date` 與 `wc -c`）。

**還在跑的（通知會回來；agentId 在同一個 session 裡 compact 後仍可用 SendMessage 續，SendMessage 要先 `ToolSearch("select:SendMessage")`）**
- **wca 第五站 `p9-wca-1210`**（opus 隊長，agentId `a2ab9b20351a34b93`，它自己派 sonnet）：照 `wf/ws/eca-aos/p9-wca-1210/04c-施工計劃.md` 做十一步（S、1～9、R）。已交：步 1 `d1b058973`（webchat proc 核心）、步 2 `8bf3966c6`、步 4 `633a797be`（`proto9/py/kinds/wca.json`、`webchat.json`）、步 5 `7b15fc2a3`（油猴腳本 0.3.0「aos webchat MaiGPT」、假頁面、`maigpt-1209/test.sh --proto` 87／0）。步 3 驗完待交、步 6 在做、步 8 接線寫好了。回報檔 `wf/ws/eca-aos/p9-wca-1210/05-實作.md`。它回報的數字：`run-webchat.sh` 115／0、`run.sh` 1847／0、`py/test.sh` 115／0。
  - **步 R（連真的 MaiGPT）的閘**：順序是 {5, 8} → 9 → R。**我回它「他準備好了」之前，它不起 W、不碰真頁面。** 流程：步 9 交了 → 它在暫存樹起好 W（埠 47319、`max_sends` 20）跟我說「W 起好了」→ 我請使用者做 U1（`ss -ltnp | grep 47319` 只該有一行；有 12-09 的舊 `bridge` 請他自己 kill）、U3（Chrome 開 `http://127.0.0.1:47319/status` 該看到 `{"error": "missing or wrong X-Aos-Bridge header"}`）、U5（跟我說好了、約 20 分鐘不在 `#aos` 分頁打字）→ 他說好了我才 SendMessage 放行。**U2（Tampermonkey 停用舊的「aos MaiGPT bridge」、貼新的 `proto9/experiments/maigpt-1209/maigpt.user.js`、把 `@match` 的 `MAIGPT-HOST-FILL-ME` 換成主機名——只改他貼進去的那份）與 U4（開 `https://<主機>/maigpt#aos` 分頁、固定、Chrome 效能設定把主機加進「一律保持活動」）10:27 已轉給他，他可以先做**；他做了沒還沒說。之後 P1～P7 要他本人看（原有對話沒少、他打字時不被蓋掉、登入過期他處理）。
  - 真頁面的界線（原話第 352 段，我的讀法、已告訴他、他沒糾正）：經他已登入的分頁；真網址只放不進 git 的本機設定檔，log 放 `~/.aos/scratch/`；只送無害固定測試句；每回最多 20 句、不迴圈重試、不壓力測試；只刪測試自己開的對話；要登入、跳驗證、看不懂就停下回報。
  - 刪檔：步 9 用 `--rm` 拿掉 `proto9/experiments/maigpt-1209/bridge`、`maigpt-llm`、`fake-script` 他准了（第 353 段「甲」），**只准這三個**；步 3 的 `llmkhook.py` → `prochook.py` 是改名。
  - 它全部交完後我要做：對 commit 在、行數 ≤300、各套數字 → 報他「替使用者定的事」→ 定稿與程式對不上的轉規範線（續 agentId `aab084743a0497a28`，線 `p9-wca-spec-1210`）→ 問他要不要再裝一版 home（`~/aos9/home-2026121x`，只裝不換）。
- **`chores-1210b`**（sonnet，agentId `af465a77433af60f7`）：甲＝在 HEAD 乾淨複本用 `chatgpt-gpt-6-luna` 重跑 `proto9/experiments/agent-1207/real.sh`（最多兩次；綠了把 `real.sh` 預設模型 sol→luna、更新 `real-out.txt`、`wf/workflows/dev-env/02-模型端點.md` 補一句只有 luna 能用）；乙＝`proto9/tool/README.md` 講 p9ft 那一節改短、指到 `p9ft/README.md`。回來報他數字。

**今天他裁的（原話第 341～355 段；341、342 在 `第333段起.md`，343～351 在 `第343段起.md`，352～355 在 `第352段起.md`）**
- 341：規範夾 README「改既有的條不動 map/」改成出處表可加列。342：iface 四題（2 丙、4 丙、其餘推薦）。343：洞那一頁先答的五題都按推薦（我只算 1、2、3、5、17）。
- 344～351：wca＝webchat agent，基於 MaiGPT 聊天頁面、符合 agent 規範、不是 eca；先寫聊天頁面的領域介面再寫 agent 規範；一隻 wca 對著頁面上同一段對話、每次只送新的、前文留在頁面；history 對不上時開新對話整段貼一次；舊的不留；超過上限強制 compact，連 compact 都超出就截斷前面；**領域 `webchat`、轉接 `webchat-llm`、wca＝webchat agent、eca＝external coding agent**；題 1 甲不經過 llm kernel、題 2 乙一次性問答答完就刪加 `--keep` 才留；「可以去做了，上吧」。
- 352：「可以連真的」。353：三個舊檔刪掉。
- 354：FUSE 樹五題都按推薦——認領域先看登記、沒登記再看夾、不發呼叫；`;` 與逗號兩種合寫都留、逗號擺前面；掛著時改全域 have／nohave 先不做；安裝先不帶 p9ft；規範等他試過再寫。
- 355：LiteLLM proxy 開了（`localhost:4000`，不用金鑰）；**gpt 訂閱到期、免費版，gpt 系只有 luna 能用**，真模型一律指名 `chatgpt-gpt-6-luna`。

**今天交完的線（都報過他；細節在各線 `for-dispatcher.md` 與筆記）**
- `p9-ext-switch-1209` 第四筆 `1e6c88634`、第五筆 `499453fd9`；`p9-shell-spec-1209` 到 `b99c52c77`；`kb-path-1210` `ea215c940`；`p9-iface-redo-1210`（`59c4e7524`、`7b6cb2455`、`4d8656f1e`、`8803a19c6`；它沒問就把 `proto9/iface/tool`、`tools-cases` 搬進 archive、`aos-directive` 不再裝，報過他、他沒反對）；`p9-holes-1210`（`wf/ws/eca-aos/p9-holes-1210/題目.md` 35 題）；`p9-split-tool-1210` `7862555b1`；`chores-1210`；`p9-tails-1210`（到 `47c44bfc1`）。
- wca：第一站 `572d38351`、第二站 `5ec224120`、第三站 fable 設計 `1e1d1aa39`、第四站細化 `d3e7bbab6`（`04-細化.md`、`04a-定稿-webchat介面.md`、`04b-定稿-wca.md`、`04c-施工計劃.md`）。
- `p9-wca-spec-1210`：`3773c5f31`（`proto9/spec/aos/webchat.md` 0.1.0、`wca.md` 0.1.0、兩份 map；eca 0.14.3、llm介面 0.1.2、agent 0.6.1；**新洞 261～288**，設計與細化推的都標暫定）、`0b2a96ec2`（洞 258 改成現在五種）。
- `p9-fuse-fix-1210`：`88eb746b5`（九項＋小項；新檔 `disk.py`、`rules.py`、`test-more.sh`、`p9ft/README.md`；`p9ft/test.sh` 107／0、`tool/test.sh` 113／0；`@state` 唯讀、`@real` 過去寫了就是真的寫；快取預設 1 秒 `--cache 秒`；pid／log 改放 `<掛載點>.pid`、`.log`）。他要試：`P=~/repo/aos/proto9/tool/p9ft; $P/p9ft.sh up` → `cd ~/.aos/scratch/p9ft/mnt/have=agent,nohave=kernel` → `$P/p9ft.sh down`；卡住 `fusermount3 -u ~/.aos/scratch/p9ft/mnt`。
- 規範現在的版號：擴充通用規範 0.8.0、eca 0.14.3、agent 0.6.1、agent・原始碼 0.4.2、kernel 0.5.1、llm kernel 0.3.3、llm介面 0.1.2、介面檢查程式 0.3.0、安裝佈局 0.3.1、webchat介面 0.1.0、wca agent 0.1.0。

**等他回的**
- **打雜工探路開不開**（10:27 問的）：另起一棵測試樹、掛一隻 luna 的 fsm agent、交一件真的雜活，看這條路在 proto9 上通不通。甲（推薦）`real.sh` 綠了就開、量控制在幾十次請求內；乙先不開。**他沒答之前不開**（免費版額度不知道）。
- U2、U4 做了沒。
- 不急、不追問的：洞那一頁另外 30 題（問過「是不是 35 題全照推薦」沒答）；新洞 253、255～288；namespace 七件事（`wf/ws/eca-aos/p9-ns-probe-1209/for-dispatcher.md`）與「可以帶哪些擴充」的指令、洞 232（他說等一下討論）；他換到新版 home 後拿真的 Claude Code 驗 e 版以後的新行為；eca 當 kernel 等他把家裡沒推的推上來；FUSE 樹他自己試、試過才寫規範。
- 我提過、他沒回的可開項（沒說就不開）：`aos9-down` 漏列孤兒 eca；整理 proto9 過時字樣；`proto9/experiments/agent-1207/README.md` 還寫 sol 的地方（等 wca 線交完再改）。

**`~/aos9` 現況（只准唯讀，起停換版裝東西先跟他講）**
- `home` → `home-20261209d`（沒變）。kernel 與 `eca-claude` 07:52 起來；畫面 `aos-eca-107aa3c2f0` 是我 08:03 替他開的（他叫的），他說「畫面那個先不用」，不碰。已裝沒換：`home-20261210`（`499453fd9`）、`home-20261210b`（`12afc2391`，有 `iface-check`）。
- `-a` 是 e 版起才有：d 版打 `aoscall ~/aos9/run/main/kernel/procs/eca-claude eca open` 再 `tmux attach -t <名字>`；換到新版後打 `… eca open -a`（新版每個畫面自己一台 `tmux -L`，不能用 `tmux attach -t`）。換版他自己打：`aos9-down`（先用舊版）→ `ln -sfn home-<版> ~/aos9/home` → `aos9-up`。

**這個 session 怎麼做事**
- 子 agent 用 Agent 工具（背景跑、通知回來再看）：普通 opus、簡單與雜活 sonnet、設計用 fable；任務書開頭叫它讀 `wf/workflows/common/rules-card.md`、`proto9/README.md`、`proto9/spec/aos/README.md`，知識庫入口寫 `proto8/knowledge/aos/_description.md`（`$AOS_HOME` 指到 `~/aos9/home`，那裡沒有 `knowledge/`）。**同一批檔不同時給兩條線改**；並行的線在 `git archive HEAD` 的乾淨複本做（`~/.aos/scratch/<短名>/`）、全綠才搬進來、搬之前對齊 HEAD。
- 任務書必寫：`~/aos9`、`~/aos-home` 只准唯讀；清 `AOS_*` 才跑；不叫真模型（要叫的只准 `chatgpt-gpt-6-luna`、量要小）；走 `commit-request`、不 push、不刪檔（准的三個除外）；程式檔 ≤300 行；程式輸出英文；不做舊相容；種類不寫死；稱呼不用比喻；不准 `pkill`／`killall`、不要 `pgrep -f` 接 kill；測試用的 tmux 一律 `tmux -L`；FUSE 只掛自己的暫存假樹、不掛 `~/aos9/run/main`、不碰 `~/.aos/scratch/p9ft/`；16:42～17:00 不 claim 不 submit。子 agent 的回報我自己再對關鍵的（commit 在不在、行數、`readlink ~/aos9/home`）。
- `commit-request`：`claim --line <線> <路徑…>` → `submit --line <線> --files <路徑…> --msg-file <檔>`；zsh 路徑一個個寫；`wf/progress.json`、日／月索引只收 `--ops-file`（鍵 `"op"`），用 ops 交件後 claim 要手動 `release`。頂層線名 `eca-aos-1210`，訊息檔放 `~/.aos/scratch/top1210/`。10:28 時 `claims` 是空的。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、進度。**寫時刻前一定跑 `date`**。殼指令寫簡單一點（一串帶 `$(…)`、`${…/…/…}` 的長指令被安全檢查擋過一次）。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦；一答就先記原話、再派；每句都記成一段、最後一句為準；做到一個段落提醒 `/compact`、提醒前先寫交接。

**不變的規矩**：未經確認不 push（公司 16:45～17:00、家裡 23:00 各推一次是常設例外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；`proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；不寫他的 Claude Code 設定、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；不寫 Claude Code 自動記憶；只有 `main` 一個分支；**使用者的 email、姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務**（`thinking/2026-12/08/網頁聊天接llm介面評估-1208.md` 第 1、8 行有真主機名，不要引）；`~/.aos/scratch` 不清、`~/.cache/aos-commit-queue` 要留；打與推 tag 先跟他講；`/tmp/tmux-1000/` 的 socket 檔不清；不碰不是自己開的 tmux。

**push**：今天還沒推；10:28 時領先 `origin/main` 49 筆。**16:45～17:00 照常設例外推一次 `main`**：確認 `commit-request claims` 是空的、沒有線正在交件 → `git fetch` → 能 fast-forward 才 `git push origin main`，不 force；推了幾筆告訴他。**家裡那台有沒推的 commit**（他昨晚忘了推），提醒過他晚上要先拉再推；fetch 發現遠端有新東西、不能 fast-forward 就停下問他。
