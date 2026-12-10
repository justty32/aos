# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-10 午 13:25（公司 WSL，頂層，Fable 5.2，使用者直接開的 Claude Code、設定夾 `~/.claude-alt`，**不是** `~/aos9` 裡的 `eca-claude`）——他說「整理一下我要compact」；**一條線在跑**（wca 第五站的接手隊長）；**webchat proc 開著等連真頁面**；**16:45～17:00 要 push**

**一句話**：他 07:55 開工（「事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。用繁體中文跟我對話」）。上午做完的見筆記；10:28 compact 之後做完：wca 第五站步 1～9 全交、腳本到 0.3.2、`real.sh` 用 luna 跑綠、打雜工探路、出廠工具補三支、寄信工具修了。**卡在 wca 步 R（連真的 MaiGPT）第一句沒送出去，原因已查明，腳本 0.3.3 在定稿。** 流水帳在 `wf/ws/eca-aos/notes.md`。

**compact 後第一件事**：等接手隊長的通知（不輪詢）；他回話先記原話（**下一段是第 365 段**，寫在 `proto9/spec/aos-原話/第363段起.md`，13:25 約 2 KB，上限 10240，寫前跑 `date` 與 `wc -c`）。

**還在跑的（通知會回來；SendMessage 要先 `ToolSearch("select:SendMessage")`）**
- **wca 第五站接手隊長**（opus，agentId `ae0a54495a03220ba`，線名照舊 `p9-wca-1210`，13:06 開的）。前一任隊長 `a2ab9b20351a34b93` 12:40 前後被停掉（通知寫使用者停的）、**叫不回來**，不要再對它 SendMessage。
  - 它在做：定稿腳本 **0.3.3**、乾淨複本測完**可以直接交**（我 13:13 已准），交了回我 commit、版號、測試數字。13:24 它在等測試結果（含跟 0.3.2 的對照）。repo 工作樹裡 `proto9/experiments/maigpt-1209/` 的 7 個檔與 `wf/ws/eca-aos/p9-wca-1210/05-實作.md` 是它改到一半沒交的，**不要動**。
  - **0.3.3 交了之後我要做**：(1) 對 commit 與版號；(2) 寄信給 claude-win 請它備一份填好主機名的 0.3.3（寄法見下），請使用者跟它說「看看信箱」、重貼、重新整理 `#aos` 分頁；(3) **使用者親口再說一次「好了」，我才 SendMessage 回隊長「他準備好了」**；在那之前它不派任何工作、不送任何一句到真頁面。
  - **步 R 的現況**：R0 過；R1 `new` 回 0、`send` 回 1（notsent，腳本原話 `the send button stayed disabled after typing: the page did not take the text`），一個字都沒到 MaiGPT，輸入框已清空。**20 句額度用掉 1、剩 19**（收進隊伍就算一句，是前任定的，記在 `05-實作.md` 步 2 第 5 條）。放行後從 R1 接著跑、用剩的 19 句。
  - **原因已查明（claude-win 13:07、13:09 兩封）**：頁面是 Vue。點「新對話」後網址約 0.4 秒就換成新 id，但**舊輸入框還留在頁面上、是空的**，0.4～0.8 秒才被拿掉，新框 1～1.6 秒才出現、時間不固定。0.3.2 點完等 0.4 秒檢查「有輸入框、空的」對舊框成立，字填進舊框。填法本身沒問題（新框上 setter＋input，送出鍵 11 毫秒就亮；只 setter 不發 input 不亮）；備案 `focus()`＋`execCommand('insertText')` 有效。當時 `#aos` 分頁在最前面（他親口）。點「新對話」不會在側欄多出空對話。
  - **webchat proc（W）開著，不准停、不准重起**（重起會讓 max_sends 歸零）：暫存樹 `~/.aos/scratch/p9-wca-1210-20261210/real/`（`tree/`、`S/`、`K/`、`r.sh`、`verdicts.txt`、`out/`），kernel pid 1339054、W pid 1339072、聽 `127.0.0.1:41319`、max_sends 20；W 的 log 在 `real/K/kernel/procs/S/log`。他分頁裡的腳本連著它（`script: online`），所以 **Windows 的 Chrome 連得到 WSL 已證實**（這台 WSL 是 mirrored 網路）。
  - 真頁面的界線（原話第 352 段）：只經他已登入的 `#aos` 分頁；只送無害固定測試句；整輪最多 20 句、不重試轟炸、不壓力測試；只刪測試自己開的對話，他原有的不碰不開不讀；主機名、網址、對話內容不寫進 repo 與回報；要登入、跳驗證、看不懂就停下回報；不為了引出反問面板去叫它畫圖或用工具；約 20 分鐘、期間這台不跑別的測試。
  - 步 R 跑完後：報他 R0～R12 各項、送了幾句、開了又刪了幾段、要他本人看的 P1～P7；claude-win 對 0.3.2 提的另兩點（有正文時晚到的反問會丟；只有工具步驟的那則 doneMark 會不會出現）等真頁面碰到再評；W 等我說才停。
  - 第五站全部結束後：對 commit、行數、數字 → 報「替使用者定的事」（`05-實作.md` 各步都有）→ 對不上規範的轉規範線（續 agentId `aab084743a0497a28`，線 `p9-wca-spec-1210`；已知要轉的：`proto9/spec/aos/map/wca.md` 第 24 行出處還寫已刪的 `maigpt-llm`、出廠埠改成 41319、`tests/30-ext.sh` 已知子領域多了 wca、寄信工具多了 `re_id`）→ **照第 364 段裝一版新 home（只裝不換）並附「怎麼起一隻 luna 打雜工」的說明**。

**跟 claude-win（公司 Windows 的 Claude session，能看 Chrome）通信**（第 356 段准的）
- 信放 `/mnt/c/code/mine/simple_tools/aos/wf/inbox/`，檔名 `<YYYYMMDDTHHMM>-eca-aos-wsl-REQUEST.md`（先寫 `.tmp` 再 `mv`），回信在同一個夾 `…-claude-win-DONE.md`；格式照夾裡今天的信。那份 repo 停在 12-09，**新腳本要 `cp` 一份放信旁邊**（`…-eca-aos-wsl-maigpt.user.js`）。它只在使用者跟它說「看看信箱」時讀信；他對我說「收信」＝我去 `ls` 那個夾讀新的 `claude-win` 信。
- 它的限制：進不了 `chrome://` 與擴充功能頁（Tampermonkey 控制台、Chrome 設定都要使用者手動）、碰不到不是它開的分頁（`#aos` 分頁它看不到），但能在自己開的 MaiGPT 分頁量東西、能讀 Tampermonkey 的資料檔確認腳本版本。它會備「填好主機名」的腳本給使用者貼。
- 今天寄的：10:34（換腳本、開分頁）、11:02（0.3.1）、11:37（0.3.2）、12:36（分辨沒送出的原因）；它的回信都讀過、都轉了。

**今天他裁的（compact 後新增；原話第 356～362 段在 `第352段起.md`、363 起在 `第363段起.md`；341～355 見上午的交接，git 歷史 `c9c257c5b`）**
- 356：瀏覽器那幾步可寄信請 claude-win 代做；「可以開real.sh」我讀成打雜工探路選甲（他沒糾正）。
- 357：**webchat proc 出廠的埠 47319 → 41319**（47319 落在這台 WSL 的臨時埠範圍 44620–48715）。
- 358：打雜工探路配合 FUSE 樹、起一棵比較深的樹來測。
- 359：「1.補。2.不給。3.都不要步數上限。」——出廠工具補讀文字檔、列夾、寫檔三支；不給跑指令的工具；一輪不設步數上限。
- 360：「都按推薦。」——沒給工作夾的 agent `write_file` 一律擋；eca 照舊拿 `write_file`；寄信工具補上帶收件人同時帶回哪一封。361：「算了，還是不擋好了。甲」——讀與列不擋祕密檔、不限地方。
- 362：「好了」（放行步 R，12:28）。363：「最前面」「繼續」「甲」（開新隊長接手）。
- 364：fsm agent 打雜工——**等 wca 連真頁面跑完，一起裝一版新 home（只裝不換），附「怎麼起一隻 luna 打雜工」的說明。**

**10:28 之後交完的線（都報過他）**
- wca 第五站前任：步 3 `353caa87f`、步 6 `98df44faa`、步 7 `092a0c043`、步 8 `6c54cbfa1`、步 9 `7fa234bad`（刪了 `maigpt-1209/bridge`、`maigpt-llm`、`fake-script`）；腳本 0.3.1 `d738e26c7`（埠 41319、反問面板 `.ask-tray`）、0.3.2 `4bd218f8b`（反問那則沒正文也處理）。它回報的數字：`run.sh` 1847／0、`run-webchat.sh` 288／0、`py/test.sh` 115／0、`tool/test.sh` 189／0、`maigpt-1209/test.sh --proto` 107／0（我沒自己重跑）。
- `chores-1210b`（sonnet，`af465a77433af60f7`，結束）：`214dcf70c`（tool/README）、`dea9ecd98`（dev-env 補 luna 一句）、`4b46d901b`（`real.sh` 預設 luna、補兩處 `agent ext add`，luna 36／0、45 秒；luna 一次回話 2～7 秒）。第一次沒綠是 proxy 的 ChatGPT 權杖過期（401），他 11:04 重新登入了。
- `p9-chore-probe-1210`（opus，`add508507b8c3d207`，結束）：報告 `82eb6a38c`（`wf/ws/eca-aos/p9-chore-probe-1210/報告.md`）——luna 普通 agent 5 件雜活全對、29 次請求；p9ft 在三層九隻的真樹上跟說明只差一處（路徑裡規則名打錯不印提醒）。沒測的：`say`＋`listen` 非同步交活、模型亂叫不存在的工具。暫存 `~/.aos/scratch/chore1210/` 留著。
- `p9-tools-1210`（opus，`a0e2b641fac9ee79f`，結束）：`83220d97c`（`read_file`、`list_dir`、`write_file`，在 `proto9/tool/base/`、共用 `proto9/tool/lib/aostool/`）、`ac97eca09`（安裝跟上，十支）、`e0aa8a0a1`（`mail_send` 加 `re_id`：信讀完被刪後用 `to`＋`re_id` 回；沒照字面做 `to`＋`re`，理由報過他、他沒反對）。回報 `wf/ws/eca-aos/p9-tools-1210/for-dispatcher.md`。留意：eca 的 system 說明合計 3058 bytes，上限只剩 14 bytes。

**等他回的**
- 0.3.3 交了之後：重貼、重新整理、說「好了」。
- 不急、不追問的：洞那一頁另外 30 題；新洞 253、255～288；namespace 七件事、「可以帶哪些擴充」的指令、洞 232；換新版 home 後拿真的 Claude Code 驗；eca 當 kernel 等他把家裡沒推的推上來；FUSE 樹他自己試、試過才寫規範（`P=~/repo/aos/proto9/tool/p9ft; $P/p9ft.sh up` → `cd ~/.aos/scratch/p9ft/mnt/have=agent,nohave=kernel` → `$P/p9ft.sh down`）。
- 我提過、他沒回的可開項（沒說就不開）：`aos9-down` 漏列孤兒 eca；整理 proto9 過時字樣；p9ft 那一處說明對不上；打雜工沒測的兩項。

**`~/aos9` 現況（只准唯讀，起停換版裝東西先跟他講）**
- `home` → `home-20261209d`（沒變）。已裝沒換：`home-20261210`、`home-20261210b`（都沒有今天的出廠工具三支與 wca）。畫面 `aos-eca-107aa3c2f0` 是我早上替他開的，他說先不用，不碰。換版他自己打：`aos9-down`（先用舊版）→ `ln -sfn home-<版> ~/aos9/home` → `aos9-up`。

**這個 session 怎麼做事**
- 子 agent 用 Agent 工具（背景跑、通知回來再看）：普通 opus、簡單與雜活 sonnet、設計用 fable。**同一批檔不同時給兩條線改**；並行的線在 `git archive HEAD` 的乾淨複本做（`~/.aos/scratch/<短名>/`）、全綠才交。
- 任務書必寫：`~/aos9`、`~/aos-home` 只准唯讀；真模型只准 `chatgpt-gpt-6-luna`（LiteLLM `http://localhost:4000`、不用金鑰）、量要小、401／429 就停；走 `commit-request`、不 push、不刪檔；程式檔 ≤300 行；程式輸出英文；不做舊相容；不准 `pkill`／`killall`、不要 `pgrep -f` 接 kill；不綁 41319、47319；FUSE 只掛自己的暫存樹、不掛 `~/aos9/run/main`、不碰 `~/.aos/scratch/p9ft/`；16:42～17:00 不 claim 不 submit。子 agent 的回報我自己再對關鍵的（commit 在不在、`claims`、殘留掛載）。
- **被使用者停掉的 agent 叫不回來**；要接著做得開新的，開之前跟他確認（第 363 段）。
- `commit-request`：`claim --line <線> <路徑…>` → `submit --line <線> --files <路徑…> --msg-file <檔>`；zsh 路徑一個個寫。頂層線名 `eca-aos-1210`，訊息檔放 `~/.aos/scratch/top1210/`。13:24 時 `claims` 是空的。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、進度、寄給 claude-win 的信。**寫時刻前一定跑 `date`**。殼指令寫簡單一點。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦（**同一題不要擺兩個推薦**，第 360 段吃過一次虧）；一答就先記原話、再派；做到一個段落提醒 `/compact`、提醒前先寫交接。

**push**：公司 16:45～17:00 推一次 `main`（常設例外）。13:24 領先 `origin/main` 74 筆。推之前：`commit-request claims` 是空的 → `git fetch` → 能 fast-forward 才 `git push origin main`，不 force。**家裡那台有沒推的 commit**，fetch 後不能 fast-forward 就停下問他。

**不變的規矩**：未經確認不 push（上面的常設例外除外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；`proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；不寫他的 Claude Code 設定、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；不寫 Claude Code 自動記憶；只有 `main` 一個分支；**使用者的 email、姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務**（`thinking/2026-12/08/網頁聊天接llm介面評估-1208.md` 第 1、8 行有真主機名，不要引）；`~/.aos/scratch` 不清、`~/.cache/aos-commit-queue` 要留；打與推 tag 先跟他講；`/tmp/tmux-1000/` 的 socket 檔不清；不碰不是自己開的 tmux。
