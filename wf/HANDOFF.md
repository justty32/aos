# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-11 13:20（公司 WSL，頂層，Fable 5.2；設定夾 `~/.claude-alt`；13:12 他 compact 過一次）——**wca 第二次真頁面補跑做完（`ef20cca01`），可以請他重貼 Tampermonkey 0.3.4、並請他手動刪一段留下的測試對話**；aos 根基落地已做完、`~/aos9` 已換 `home-20261211`；本機領先遠端 50 多筆、16:45～17:00 推

**12-11 13:20 現況（最先讀；13:12 那段第一條「等隊長回報」已過時）**
- **wca 第二次真頁面補跑做完**（13:10～13:18，隊長 `ae0a54495a03220ba` 報的、頂層只查了交件與行程；紀錄 `wf/ws/eca-aos/p9-wca-1210/05-實作.md`「步 R 第七回」，`ef20cca01`）：共送 4 句、開 4 段刪 3 段。步 0 過（三次開瀏覽器、兩次重載都是 `timers by worker`、`ours: yes`）；背景 6 分鐘後那句過（新對話 2.0 秒、6.3 秒答完）；按停（`-t 8` 回 3、停止鍵 0.8 秒後收）後緊接送句與刪除都過。**address 模式那步**送句過、但刪除回 0 卻沒刪到頁面上那段（答完時網址還沒有對話編號，W 當成沒上過頁面）——**留了一段測試對話（內容是測試句甲）在他頁面上，要請他手動刪**；原因沒查沒修，address 不是出廠設定。答完後頁面自己丟一個 `AxiosError 400`（兩次都有、沒影響、沒查）。行程都收了、沒有殘留。
- **14:46 他人在外面、說「你能繼續嗎」（第 411 段，新分件 `第411段起.md`）→ 派了兩件、都不用他在場**：① wca 隊長（`ae0a54495a03220ba`）在假頁面查並修「address 模式刪除回 0 卻沒刪到」，順查出廠設定有沒有同一個洞（不連真頁面）；② 實作線（`ad4ef005e31167ec2`）在暫存 home `~/.aos/scratch/aos-home-try-1446` 用 haiku 試 eca 的 tmux 畫面（專用 tmux socket `aos-try-1446`，這趟上限 4 次，回報後頂層記帳）。兩條都講好 16:40 前交完。回報來了報給他。
- **14:48 新線 `p9-media-1211`（第 412 段：fsm agent 出新版規範、加給圖〔多媒體〕；准自己開 `~/repo/llm_proxy/start_litellm.sh`）**：帶隊 opus agentId `a014d5332cf2fe056`（本對話開的），走正規流程，**只到設計＋實作計劃＋給他的題目**，不改規範本文與程式；產出在 `wf/ws/eca-aos/p9-media-1211/`。LiteLLM 由它視需要起（只准 `chatgpt-gpt-6-luna`、量小），做完照 pid 收。回報來了把題目報給他，**實作等他點頭**。
- **14:5x eca 的 tmux 畫面用真 claude（haiku）驗過了**（實作線報的，`6687281a5`、`aa10a12e7`，紀錄在 `wf/ws/eca-aos/p9-impl-1211/進度.md`）：工作夾設 `~/repo/aos`（已信任）時五件都過——畫面直接到輸入框、外面 `agent ask` 9 秒回 0、畫面裡的 Bash `$AOS_KERNEL` 有值且 `aos req` 打得通、寄信收得到並回信、收掉無殘留；那隻沒改任何檔。**第一次在暫存夾跑時卡在 Claude Code 的「信任這個資料夾嗎」提示**（沒答）。**他答「乙」（第 413 段）、已派實作線加那一句**。原題：沒設 `AOS9_CWD` 時預設 `$HOME`、沒信任過會卡在提示、外面問話與信進不去——甲 程式讀畫面偵測並警告／乙 在 `aos9-up` 說明與指南加一句〔推薦〕／丙 不管。
- **15:01 wca 修「刪除回 0 卻沒刪到」（`4afc01253`，隊長報的，只用假頁面、版本號仍 0.3.4）**：原因＝腳本答完那刻照抄網址上的對話編號（address 模式那時還沒有）＋W 把沒編號當成沒上過頁面。修法只改腳本：只報這件工作自己的編號；新對話答完還沒編號再等最多 10 秒（`CONFIG.idWaitMs`）；等不到就報 `aos-no-id`，之後 `rm` 回 1 說「the chat may still be on the page」。**出廠 click 也有洞且更糟**：點新對話後網址若還停在前一段，舊腳本會把前一段的編號報給 W、之後 `rm` 刪到前一段（假頁面上重現了；真頁面 0.4 秒就換網址、兩次補跑沒遇到）——已補。測試（它報的）`test.sh --proto` 179／0、`run-webchat.sh` 288／0。AxiosError 400 從 log 看不出是哪個請求。沒驗到：真頁面 address 模式多久才帶編號。實作線另交 `0801c7989`（信任提示提醒三處，I 147／0）。
- **下一步等他**：重貼 Tampermonkey 0.3.4（`proto9/experiments/maigpt-1209/maigpt.user.js`）。重貼後要看 W/log 的 `up in this tab` 那行是不是 `timers by worker` 與 `ours: yes`（Tampermonkey 本身三點只能這樣驗）；要重起 41319 的 W（額度歸零、W 走新的 `aos`），**起之前先跟他講**。先別把 `newChatBy` 改成 `'address'`。沒走到的兩條退路：hidden 時不拿舊框、quiet() 之後的重查。再跑真頁面仍要他再放行。

**12-11 13:12 現況（最先讀；再下面 08:17 那段是開工時的現況，多半已過時）**
- **compact 後第一件事**：等 wca 隊長（agentId `ae0a54495a03220ba`，本對話開的，SendMessage 叫得回來）回報第二次真頁面補跑的結果，報給他。通知若沒來：先看 `wf/ws/eca-aos/p9-wca-1210/05-實作.md` 最後一節與 `git log`，再用 SendMessage 問它；**不要自己重跑真頁面**（他只放行這一次，第 409 段）。13:11 時在跑的行程都是它的：`hl.mjs --real --headed`、專用 Chromium、暫存 W（埠 23157）、暫存 kernel（在 `~/.aos/scratch/p9-wca-1210-20261210/hl/` 底下）——**不要動**；跑完它會照 pid 收。這段期間這台不開別的測試。
- **wca 今天的經過**：0.3.4 假頁面做完（`5401608a6`）→ 他 12:3x 放行真頁面（第 408 段）→ 第一次補跑送 2 句：出廠設定那句過（新對話 1.9 秒、6.6 秒答完）、被停掉那句（V4）過、真頁面上 Worker 建得起、包到的是頁面的 rAF；**按停後馬上刪對話被自己擋下**（真頁面停止鍵會留一下），背景 6 分鐘與 address 模式（V3）沒跑（`c32a40364`）→ 修正 `676f47a01`（頂層給的方向：按停後等停止鍵消失才回報＋工作開頭看到殘留停止鍵先等幾秒；版本號仍 0.3.4）→ 他選「修好驗過就接著再跑一次、不用再問」（第 409 段）→ 13:10 起跑 `hl/v34.sh --go --long`（共 4 句）。**還不能請他重貼 Tampermonkey**：除了這次要過的，Tampermonkey 本身三點（`document-start` 時間點、沙盒裡建不建得起 Worker、包到的 rAF）要他重貼後看 W/log 才知道；到時要重起 41319 的 W（額度歸零、先跟他講；W 現在走新的 `aos`）。
- **真 claude 額度（第 406 段）**：只准 haiku、上限一百次、各線共用、頂層記帳——**已用 6 次**（14:5x 試 eca 的 tmux 畫面用 4 次）。
- **aos 根基這條線已收**：見下面各條。他還沒自己試 `aos`（第 404 段「之後再說」，試法：`A=~/aos9/home/bin/aos`，在某夾放可執行的 `.ls` 後 `$A ls 那夾` 跑它、`ls` 是普通的、`$A which ls 那夾` 只說會跑哪個）；他還沒 `aos9-up`。沒問過他的小事：`kernel` 把 `-h` 當夾名（原本就這樣）；fable 的三題照甲走他沒明答（9P 只借名單、概念那份不動、不附出廠 `.ls`）；設計與施工「替使用者定的事」（實作計劃第十節 69 條、進度檔 22 件）他只聽過重點；eca 的 tmux 畫面沒用真 claude 試。
- **16:45～17:00 推 `main`**（常設）：推之前 `commit-request claims` 空 → `git fetch` → 能 fast-forward 才 `git push origin main`。兩條線都講好 16:42 後不交件。
- **第 389 段 aos 根基落地：實作中。** 他 08:27 要求走正規流程（第 391～393 段，已抄進 `wf/workflows/dispatch/aos-teams/07`「fable 要資料、fable 審計劃」）：opus 帶隊 → sonnet 蒐集 → opus 彙總 → fable 設計 → opus 細化 → fable 審（最多三回）→ 另一隻 opus 帶 sonnet 實作。上下級可直接來回，所以由帶隊 opus 自己派 fable、頂層不轉話。
- **規劃線 `p9-root-1211` 做完**（帶隊 opus agentId `a98269db9b57ae83d`，本對話開的）：`wf/ws/eca-aos/p9-root-1211/` 有 `匯總.md`、`蒐集/`、`設計.md`（`a2e0b1b3c`）、`實作計劃.md`、`審查紀錄.md`（`9e1c4fd0e`）；fable 審三回、第三回說可以。`盤點.md` 是改流程前的舊版，只當材料。
- **他的裁決（第 394～398 段，`proto9/spec/aos-原話/第389段起.md`、`第395段起.md`）**：呼叫規範改名「請求規範」配 `aos req`；agent／kernel 通常用請求、寫 `.sock`，程式是給別人用的語法糖；寄信一律跑收件人附的投遞程式、對方停著先放好，**寄信是獨立規範**（不屬於請求也不屬於執行）；agent 登記的工具／hook／llm／timer 一律只跑程式；視角＝打 `aos ls` 由那一夾的 `.ls` 決定，直接打 `ls` 就是普通的。
- **實作線 `p9-impl-1211` 做完（11:38 回報，第 0～13 步全交）**（09:5x 他說「開實作吧」，第 399 段；帶隊 opus agentId `ad4ef005e31167ec2`）：commit `b4e9e4e38`（1～3 新 `proto9/aos/`）、`d897b5c4d`（4）、`c63395484`（5～7）、`481503b78`（8）、`15fdf1df5`（9）、`96f09dd56`（10）、`c080ba2a9`（11 規範，基礎通用規範 0.5.0）、`37825fe87`（12 `compact_reload.sh`）、`d50477315`（13）。它報的測試（頂層沒重跑）：A 108、E 1779（基準 1847，刪 72 加 4）、webchat 288、maigpt 128、T 197、PY 120、I 147、I-down 7、compact_reload 64，全 0 FAIL。進度與「施工時替使用者定的 22 件」在 `wf/ws/eca-aos/p9-impl-1211/進度.md`。試裝在 `~/.aos/scratch/aos-home-try-1128`（有 `bin/aos`、沒有 `aoscall`；起 kernel＋eca 那段沒做，會叫真的 claude）。**等他回來定的**：①刪 8 個已沒人用的檔（`proto9/experiments/agent-1207/` 的 `aoscall`、`aoscallsh.py`、`aoscall-shell.zsh`、`aosfind.py`、`aostrail.py`、`tests/shell.sh`、`tests/shell_pty.py`；`proto9/tool/lib/aostool/call.py`）②`proto9/spec/aos/base/02-呼叫.md` 現在是一行指路，刪了會讓他親手寫的 `01-概念.md` 第 2 行「下一份」斷掉——甲（推薦）留著當指路／乙 刪、並准改 `01-概念.md` 那條連結 ③試裝起 eca 叫真的 claude 要不要做 ④換 `~/aos9`（他本人；`bash wf/ws/eca-aos/p9-impl-1211/old-targets.sh` 唯讀查舊狀態，它報對 `~/aos9` 查出來沒有要重登記的）。**插曲（已報他）**：帶隊試裝時打 `bin/kernel -h`，kernel 把 `-h` 當夾名在 repo 根開夾起了真 kernel；它自己停掉並刪了那個剛開的未追蹤夾（踩了「刪檔要他確認」的線）。kernel 不認 `-h` 是原本的行為，沒改。
- **12:08 實作線收尾（第 402、404 段）**：他答「都按照推薦」→ `base/02-呼叫.md` 留著當指路；8 個沒人用的檔已刪（`409fc4e0e`，刪後整套測試數字與第 13 步相同、全 0 FAIL，它報的）。他 11:56 放行「試裝那版叫真的 claude 跑一次」→ 暫存 home `~/.aos/scratch/aos-home-try-1204`（從 `409fc4e0e` 裝、`AOS_HOME`／`AOS9_RUN`／`AOS9_CWD` 都指進去、`~/aos9` 沒碰）：eca 起得來，一次 `agent ask` 41 秒返回 0、約 10 個回合、9 條 Bash；`aos help`／`aos ls`／`aos req … agent tools ls`／`agent mail ls` 都 0；沒打 `aoscall`、沒走往下找；沒有登入或權限提示。**抓到說明寫錯**：`install/agent.md` 教它用 `$AOS_KERNEL` 找 kernel，但那個變數到不了 Claude Code 自己的 Bash → `aos req "$AOS_KERNEL" state` 回 127；已改成從自己的根切掉 `/kernel/procs/…`（`49b3ffcb2`，`I/test.sh` 147／0）。**留給他的題目**：要不要讓 Claude Code 自己的 Bash 也拿到 `AOS_KERNEL`（改行為）；`aos which` 返回 1＝「沒有 metatable、走預設」，eca 當成失敗，說明檔 3 KB 上限放不下解釋。更正：`~/aos9/run/` 沒有 `main.env`（實作線先前講錯、頂層也照轉了），eca 用的 Claude Code 設定夾是從帶隊的環境繼承的，就是他平常那個；那裡多一個這次 cwd 的專案夾與一段對話紀錄。**還等他的**：換 `~/aos9`（他本人）。上面那條「等他回來定的①～④」已處理完①②③。
- 設計與計劃「替使用者定的事」共 69 條（26 條看得見）在實作計劃第十節；已把六條重點講給他（`--from` 不再自動補、往下找才通的路徑要改打、`aos` 錯誤印 stderr、`kernel add` 只收能收請求的、殼包的 hook 連不上算擋下〔推定、待第 7 步驗〕、特殊模式用 alias），他沒表示意見。
- **12:30 `~/aos9` 已換新版（第 405～407 段）**：他選「eca 的 Claude Code 自己的 Bash 也拿到 `AOS_KERNEL`」→ `0756e5c58`（`agenttools.py`、`agenteca.py`；規範 llm-self 升 0.3.0；`install/agent.md` 改回 `$AOS_KERNEL` 並補 `aos which` 返回碼；E 1783／0、I 147／0、webchat 288／0，它報的）。12:09 他說已停掉 aos9、可隨意更新、**真 claude 可叫但只准 haiku、上限一百次**（各線共用、頂層記帳：**已用 2 次**，都確認是 `claude-haiku-5-5`；指定方式是只在暫存那隻的 llm 後加 `--model haiku`，沒動他的設定）；又說舊的各版 home 可刪。結果：`~/aos9/home` → **`home-20261211`**（從 `0756e5c58` 裝），舊的 10 個 home 夾已刪，`ls ~/aos9` 只剩 `home`、`home-20261211`、`run`；`run/` 沒動。haiku 試跑：`aos req "$AOS_KERNEL" state` 回 running、`aos which` 返回 1 它自己講得出不是失敗。**要告訴他的**：他 `run/main` 裡 eca 有三處還指著已刪的 `home-20261209d`（mail 的 `.exec` 連結、`eca/mcp.json`、`eca/a2a/settings.json`），程式起來時會自己重寫，他 `aos9-up` 之後就好；起來前寄信給那隻會送不進去。起法／確認／退法在 `wf/ws/eca-aos/p9-impl-1211/進度.md` 末節（退＝從舊 commit 如 `9e1c4fd0e` 重裝）。eca 的 tmux 畫面那條沒用真 claude 試過。實作線 `p9-impl-1211` 到此沒有在跑的東西（進度檔 `d1ebb62a6`）。
- **wca 線 `p9-wca-1211` 這一輪做完（12:35 回報，沒連真頁面）**（隊長 `ae0a54495a03220ba`，重開機後 SendMessage 叫得回來）：`maigpt.user.js` **0.3.4** 交件 `5401608a6`、紀錄 `25e0b4b4b`（`wf/ws/eca-aos/p9-wca-1210/05-實作.md`「步 5 六補」）。出廠預設：`frames: 'pump'`（`'timer'` 拿掉）、`@run-at document-start`、`newChatBy: 'click'`、Worker 計時；hidden 時不拿舊框填（回 notsent）；送出前重查輸入框與送出鍵。它報的：乾淨複本 `test.sh --proto` 141／0（原 128）、`run-webchat.sh` 288／0；看得到的 Chromium 裡分頁真的 hidden 6.5 分鐘後一格畫面 251 ms、送一句 4.1 秒答完（0.3.3 同條件 30 秒回 1）。**「等不到新框改走載入網址」不當出廠也不自動後備、只留開關**（V3 真頁面兩次沒過、原因不明）。**真頁面還沒驗、重貼 Tampermonkey 要等這些**：`document-start` 早於頁面程式、Worker 在 Tampermonkey 裡建得起、包到的是頁面的 rAF、真頁面 hidden 6 分鐘以上、hidden 不拿舊框、address 模式（V3）、被停掉那句（V4）。**補跑指令備好沒跑**：`~/.aos/scratch/p9-wca-1210-20261210/hl/v34.sh --go`（不加旗標只印計畫；自己起 W，埠 23000～23999、`max_sends` 3，`--long` 時 4 句且多等 6 分鐘；步 0 檢查 → A 出廠設定 1 句 → C＝V4 1 句 → B＝V3 1 句；任一步不對就停、先記頁面事實；這台有別的測試或 Chromium 在跑就拒跑）。`hl/tw.sh` 已改用 `aos req`；`hl.mjs` 要加 `--real` 才用 `url.txt` 與 `hl/prof`。**等他**：親口放行補跑、要不要加 `--long`（隊長推薦加）。他 11:56 說專用設定夾登入沒過期、頁面正常（第 404 段）。原話下一段是**第 411 段**：`proto9/spec/aos-原話/第395段起.md` 已 9.7 KB（上限 10240），下一段要開新分件 `第411段起.md`（入口表 `proto9/spec/aos-原話.md` 與上一份導航一起改）。commit 訊息結尾的 Claude-Session 行 09:5x 起是 `https://claude.ai/code/session_01EhnECbp2RKeSr1CMePZvFT`。他開了 remote-control。兩條線現在都沒有東西在跑。
- 「之後找時間把 aos 體系弄起來、多方來回直接用那邊的」（第 393 段）：方向，沒排時間。


**12-11 早上的現況（先讀這段）**
- 他 08:11 開機。08:12 先在**另一個對話**（接 12-09 的那個，設定夾 `~/.claude`）說「早安，新的一天，先git pull然後我要compact」，那邊做了 `git pull --ff-only`：本機原在 `5e7b5a00f`，拉進家機昨晚的 21 筆（合併 `447da001a`、p9ft warning `8f90bf691`、`aos9-down` `544d3bafa`、aos 根基三份備忘 `2d68508b7`、原話第 375～389 段），並交了一筆交接 `4310ad2ce`。08:14 他改到**這個對話**（12-10 公司那個）說「早安，新的一天，整理一下，我要compact」；我查過這台現在沒有別的 Claude 對話在跑。本機比遠端多 `4310ad2ce` 與這筆，還沒推。
- **讀這份交接的是哪個對話要先分清**：這一版是 **12-10 公司那個對話**寫的（昨天整天的 wca、打雜工、工具線都是它派的；下面的 agentId——wca 隊長 `ae0a54495a03220ba`、規範線 `aab084743a0497a28`——是它開的，**機器重開過，還能不能用 SendMessage 續沒試過：先試一次，回「不能恢復」就重派並叫新的先讀各線回報檔**；`ListAgents` 08:15 看不到任何 agent）。昨晚家機那 21 筆（第 375～389 段、aos 根基裁決）它沒經手，**以這份交接、`wf/ws/eca-aos/notes.md` 與原話檔為準**。若是接 12-09 的那個對話讀到這裡：你的細節停在 12-09 16:58，之後的事全以檔案為準，上面那些 agentId 你續不了。這個殼裡 `AOS_AGENT_SELF` 沒設；`~/aos9/run/main/kernel/procs/` 底下只有 `eca-claude`（08:13 另一個對話看的）。
- **機器昨晚關過機**：下面寫「W 開著、不准停」的那隻 webchat proc（pid 1339054／1339072）**已經不在了**，暫存樹 `~/.aos/scratch/p9-wca-1210-20261210/` 還在；要再跑真頁面得重起 W（max_sends 會歸零，重起前跟他講），headless 的登入多半也過期。
- **今天等他開口的兩大塊（都要他點頭才派）**：①第 374 段三件（請他用 `login.sh` 看一眼頁面 → 補跑 V3、V4 → 0.3.4 收尾）；②第 389 段 aos 根基裁決落到規範與程式（`aoscall` 拿掉、套 9P、呼叫規範改名、不顧舊版相容）。原話下一段是**第 390 段**，接在 `proto9/spec/aos-原話/第389段起.md`（08:12 約 5.4 KB）。
- `~/aos9`：`home` → `home-20261209d`（沒變）；已裝沒換到 `home-20261210b`。
- 他今天還沒重講分工；照 12-10 早上那句（事情交給 agent、普通工作 opus、簡單工作與雜活 sonnet、繁體中文）。

**以下是家機 12-10 晚 23:05 那條的原文（標題原為：2026-12-10 晚 23:05（家機，頂層 Opus 5.5）——**aos 根基他已裁決（第 389 段：aoscall 拿掉、套 9P、呼叫規範改名、不顧舊版相容、誠信記下）；改規範要他點頭**；家機 12-09 晚沒推的 11 筆已跟公司 12-10 的 95 筆合併（`447da001a`）；23:00 照常推（還沒推）。以下主體沿用公司 16:42 那條：下午 16:42（公司 WSL，頂層，Fable 5.2，使用者直接開的 Claude Code、設定夾 `~/.claude-alt`，**不是** `~/aos9` 裡的 `eca-claude`）——他說「好，明天再說」（第 374 段）；**原因找到了：分頁看不到時頁面等不到「下一格畫面」；腳本補畫面在真頁面上驗過有效**；**沒有線在跑、工作樹乾淨**；`main` 他 16:41 自己推了（到 `d1100034e`），之後本機又多 3 筆沒推）**

**一句話**：他 07:55 開工（「事情盡量交給agent做，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。用繁體中文跟我對話」）。上午做完的見筆記；10:28 之後：wca 第五站步 1～9 全交、腳本到 0.3.3、`real.sh` 用 luna 跑綠、打雜工探路、出廠工具補三支。**下午 wca 連真的 MaiGPT：`#aos` 分頁在背景或最小化就卡在「新對話」（四回裡只有視窗在前景那回過）；他不接受視窗要留在桌面上（第 371 段），並准用 headless chrome 直接連真頁面（第 372 段）；claude-win 與隊長都在真頁面上量到「腳本替頁面補畫面」就能在看不到時開新對話、送句、讀回答。** 流水帳在 `wf/ws/eca-aos/notes.md`。

**接下來第一件事（家機今晚）**：他 23:0x 答了 aos 根基（**第 389 段**，`第389段起.md`）：主觀他觀與介面宣稱 cut；aoslua＝語意模型、自由貫穿、**誠信是重點**（記進待辦清單末節）；視角直接用 `ls`；「看」只建議不花錢不改東西；請求走 `.sock`，**現行通用呼叫規範改名**（其實只 kernel／agent 在用）；**`aoscall` 拿掉**、改 `aos exec`／`echo … >> .sock`；metatable 放基礎操作層、**直接套 9P**；`aos rm X/a` 找 X 的不找 a 的；`AOS_MTPP` 全照推薦；**不考慮舊版相容**（`~/aos9` 可輕鬆移除重裝）。**照這些改規範、刪 aoscall 是開新工作，要他點頭才派**（公司明天另有第 374 段三件）。三份 thinking 在 `thinking/2026-12/10/aos根基-1210/`（`2d68508b7`）。

**今晚他說的（第 385～388 段，`proto9/spec/aos-原話/第385段起.md`，`ae81b93ad`；全是純討論）**：385 藍圖五步：①aoslua（unix 路徑尋址、接近 lua、一切可尋址物件受 metatable 影響）＝地基 ②基礎介面規範＝蓋樓原則、自由 ③kernel／proc＝樑柱 ④agent／llm＝初始小屋 ⑤地位等同 C／gcc／gdb 的蓋屋工具；aos 底下物件各有怪行為、成本千奇百怪，沒有統一的「aos C」，提供的是選視角、挑符合介面的物件、自己設計抽象的工具。386 客觀／主觀／他觀（proc 看到的世界＝namespace、bwrap＝主觀；`./decl/` 自稱、`./other_decl/` 他觀、參考別人觀點＝信任；namespace 讓讀 decl 先找 other_decl；很久用不到）；**現在的呼叫規範是錯棋：把原始碼（跑對方 `.exec`＝自己在跑）與請求（寫對方 `.sock`／`.in`／`.out`）混為一談，aoscall 應刪**；改 `aos` 指令（`aos ls X` 找 X 的 `.ls`、沒有跑普通 ls；`aos exec X` 一定給目標；只打 `aos` 進特殊模式蓋掉 ls／rm／mv／exec）與 `AOS_MTPP`（前綴直接接、預設 `.`、`./.aos` 先找 `./.aosls` 再補 `/`）。387：`aos ls X` 找 X 的 metatable（沒給＝cwd）；跑 `./.ls` 算原始碼；基礎規範只認 plan9 那幾個檔案操作。388：`cd` 不進；傾向直接用 9P 那層；`.aosm` 留 archive。

**公司明天**照第 374 段三件：①請他用 `~/.aos/scratch/p9-wca-1210-20261210/hl/login.sh` 開視窗看一眼頁面（16:38 headless 重載後頁面沒有輸入框也沒有側欄、只有一小段字；登入過期就重登），看完把視窗關掉 ②補跑 V3（hidden＋載入網址＋補畫面）與 V4（被停掉的那句），額度剩 7 ③0.3.4 收尾、真頁面驗過才請他重貼 Tampermonkey。跑真頁面前照舊要他親口放行。他回話先記原話（**下一段是第 389 段**，接在 `proto9/spec/aos-原話/第385段起.md`，22:10 約 9.6 KB，上限 10240——**下一段前先看 `wc -c`，超過就開 `第389段起.md` 並補入口表與導航**）。

**wca 第五站（現在沒有在跑的 agent；SendMessage 要先 `ToolSearch("select:SendMessage")`）**
- **wca 第五站接手隊長**（opus，agentId `ae0a54495a03220ba`，線名照舊 `p9-wca-1210`，13:06 開的；**現在停著、可以用 SendMessage 續**）。前一任隊長 `a2ab9b20351a34b93` 12:40 前後被停掉、**叫不回來**，不要再對它 SendMessage。
  - 它交了：腳本 **0.3.3** `05a4fa806`（點新對話前記下舊框、等到換成另一個且穩定 0.3 秒才填；填字前一刻重抓；四種填法依序試、不疊字；失敗訊息寫明細節；假頁面照 claude-win 的時間軸加情境）、步 R 第二回的紀錄 `ae5e5d6e3`。它回報 `maigpt-1209/test.sh --proto` 119／0、`run-webchat.sh` 288／0（我沒自己重跑）；拿 0.3.2 跑新假頁面會回跟真頁面一字不差的錯。工作樹乾淨。
  - **第三回（15:50，第 367 段「好了」放行；紀錄 `7f9cafdc1`）**：`#aos` 是獨立視窗放前景。**R1 過**（新對話 4.7 秒換了新框、setter 一次收下，14.7 秒有回答）、**R2 過**（同一段再送，97.1 秒才回；「頁面編號沒換」那項沒比到）。15:52 他貼來公司公告：公司的 AI 平台 12-10 12:00～17:00 停機維護（平台名與公告原文不抄進 repo），說「我想我知道為啥了」；我先叫隊長停手，他選「甲。之後明天再說。」（第 368 段）。R3 沒送。R1 開的那段對話已用 `webchat rm c1` 刪掉、`webchat ls` 空的。我自己對過 W 的 log：兩句都 `-> 0`。
  - **第四回（15:58，第 369 段「喔齁，那可以繼續」放行；紀錄 `8516335cd`）**：他那時把視窗最小化了（第 370 段），點新對話 15 秒等不到新框，沒送出。**四回對照：13:31 背景卡、15:50 前景過、15:58 最小化卡——跟平台維護關係不大。**
  - **claude-win 16:10、16:16 兩封（真頁面、hidden 與最小化都量了）**：點新對話後頁面叫 rAF 1 次、回呼 0 次，舊框不走；頁面環境把 rAF 換成計時器版就 3～4 秒換好、填字鍵會亮；卡住才補不夠（已排進原生 rAF 的那格要自己放出來）；載入 `/maigpt` 也出得來框但網址沒對話編號；頁面沒有 CSP；hidden 超過 5 分鐘計時器會被壓到每分鐘一次（它推測），建議等待改用 Worker 計時。
  - **headless（第 372 段准的；隊長備的東西在 `~/.aos/scratch/p9-wca-1210-20261210/hl/`：`login.sh`、`hl.mjs`、`tw.sh`、專用設定夾 `prof`、`url.txt`）**：用 WSL 的 Playwright chromium；`login.sh` 開看得到的視窗給他自己登入（16:23 登了、16:28 關了），`hl.mjs` 用同一設定夾起 headless、注入 repo 的 `maigpt.user.js`、對 W 的請求由 node 代發。**16:29～16:38 在真頁面跑的結果**：V0 過（headless 裡頁面自認 visible、畫面照發）；**V1 過**（headless、出廠設定：新對話 1.3 秒、兩句、頁面編號沒換）；**V2 過**（看得到的視窗、分頁切背景、`frames: pump`＋接手：新對話 2.3 秒、兩句、1～50 全在、判得出答完、hidden 時刪對話成功）；**V3 沒過兩次**（hidden＋載入網址不補畫面：15 秒沒有輸入框；加補畫面那次頁面沒輸入框也沒側欄、腳本當成登入頁沒輪詢，看不懂就停）；V4 沒跑。WSLg 的視窗用程式最小化後頁面仍是 visible（這台 WSL 視窗最小化不等於 hidden，要用切分頁來藏）。隊長自己做的兩件已報他：從專用設定夾的瀏覽紀錄取出主機寫進 `url.txt`（他貼指令時沒換掉 `<主機>`）、把專用設定夾的頁面語系改成中文。
  - **步 R／額度現況**：W 的 20 句**累計用掉 13、剩 7**（真的送到 MaiGPT 8 句）。測試開的對話都刪了。隊長 16:5x 收尾交了：程式 `6dbdb15cb`（hidden 前一刻沒跑的畫面由 `pump` 接手、用網址開的新對話答完再記一次編號、假頁 `?raf=1`；**版本號仍 0.3.3、開關出廠關著、還不是完整的 0.3.4**）、紀錄 `d4eb20a1c`（`05-實作.md`「步 R 第五回」）；它回報 `test.sh --proto` 128／0、`run-webchat.sh` 288／0（我沒自己重跑）。他 16:38 直接傳給隊長一句「那是我手動把他最小化的」（記在第 374 段補）。R6、R11 要重起 W，沒排。
  - **第一回的原因（claude-win 13:07、13:09 兩封，已在 0.3.3 修掉）**：頁面是 Vue。點「新對話」後網址約 0.4 秒就換成新 id，但舊輸入框還留在頁面上、是空的，0.4～0.8 秒才被拿掉，新框 1～1.6 秒才出現、時間不固定（都是在前景量的）。填法本身沒問題（新框上 setter＋input，送出鍵 11 毫秒就亮）；備案 `focus()`＋`execCommand('insertText')` 有效。點「新對話」不會在側欄多出空對話。
  - **0.3.4 的方向（隊長與 claude-win 一致，我轉了、他沒反對）**：補畫面當出廠預設（頁面一載入就包 rAF、只在 hidden 時代跑、分頁一變 hidden 把沒跑的接過來），等不到新框改走載入網址（也要補畫面才行）、hidden 時不再拿舊框填；`@run-at document-start`；確認換到的是頁面在用的那支 rAF；背景超過 5 分鐘的計時器要實測 6 分鐘以上。先前的開關 `CONFIG.frames`、`CONFIG.newChatBy` 在 `ebe8748f3`（出廠都關）。**兩條路都要通之後再問他平常用哪條**：他 Windows 的 `#aos` 分頁（0.3.4，最小化也能用）或 WSL 的 headless（不佔桌面、要他偶爾重登）。claude-win 另外幾點（`quiet()`、晚到的反問、只有工具步驟那則的 doneMark）還沒評。他 Windows 的 `#aos` 分頁 15:58 後沒再輪詢（可能被 Chrome 暫停；要不要加進「一律保持啟用」名單，明天一起看）。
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
- 365：「先push」（我去 fetch 時遠端已跟本機同在 `05a4fa806`，是從這台推的、不是我那一輪推的，已照實報他）；「好了」（放行步 R 第二回，13:31）。366：「甲」——`#aos` 分頁放前景重試一次，過了接著跑。367：「好了」（15:50，放行第三回）。368：貼維護公告、「我想我知道為啥了」、「甲。之後明天再說。」——**今天不再連真頁面，明天平台正常時從第一句重跑，照舊要他說「好了」。**
- 369：「喔齁，那可以繼續」（得知第三回前兩句過，改回當天接著跑）。370：第四回時他把視窗最小化了。**371：「不行，我不能接受要要讓它保持在桌面頂部。」「這樣根本不可用。你再想想辦法吧」——wca 不准要求視窗留在桌面上，背景、最小化都要能用。** **372：「假頁面？我允許你使用headless chrome。直接用真的」——准用 headless chrome 連真的 MaiGPT（我的讀法：只放寬「只經 `#aos` 分頁」這條，其餘界線照舊；登入他自己在專用設定夾的視窗裡登，我們不碰帳密、不碰他 Windows Chrome 的登入狀態）。** 373：「收信」「我登入了」。374：「關掉了」「好，明天再說」。

**12-09 晚家機（已合併；段號都是合併後的新號）**
- 那晚他在家機開 aos 體系裡的 `eca-claude`（`~/aos9`），說「咱們今天先不要做正事」，只想了解體系；沒派線、沒動程式。原話記了 9 段，原號 341～349 跟公司 12-10 撞號，**合併時照順序改成第 375～383 段**（341→375 … 349→383），放在新分件 `proto9/spec/aos-原話/第375段起.md`（內容逐字、只改段號，每段括號註原號）；`第333段起.md` 以公司版為準。家機原本開的 `第345段起.md` 他 20:0x 說可以刪（第 384 段），已刪。
- **llm kernel 怎麼運作、agent 怎麼接**（第 379 段，問句）：照 llm kernel 0.3.2 講了 call、排隊、返回碼、金鑰、用量、before_call hook；agent 接法三步：`S/llm/conf.json` 登記模型與 preset → `kernel exec S` → `X agent llm set /abs/L llm call <preset> --from X`。aos9 的 `src/llm` 只登記假模型、沒有 agent 接它。
- **eca 不要 llm**（第 380 段，純討論、沒說要做、不是待辦）：他說沒有 llm 這一層、CLI 本身就是那隻的才叫 eca；現在吃 llm 格式的（agent 迴圈每輪叫 `eca-llm`）其實是普通 agent，嚴格說應轉去「llm eca」規範。記在 `thinking/2026-12/09/eca不要llm-討論-1209.md`。
- **普通程式接進 aos 三層**（第 381 段）：通用呼叫（可執行檔或 `.exec`，argv＋stdin→stdout＋返回碼；子指令靠呼叫第4條往下找；空呼叫印 `usage:` 給補全；常駐開 `.sock` 或交 kernel 起成 proc）→ 領域（加入現有的照該領域規範；自己開放 `X/<領域>/`，meta.json 登記只是結果）→ tooldef（`tooldef.json` 或檔案答 `X tooldef`；`X agent tools add /abs/…` 或放 `S/agent/tools/`）。
- **tooldef 想法**（第 381～383 段，沒改規範）：之後可加規範讓任何叫得動的物件答 tooldef；**寫法定了是 `X tooldef`，不帶 `--`**（第 382 段）；**`tooldef.json` 與 `tooldef` 要共存**、不改名併掉（第 383 段）；兩個都在時誰先、內容不一樣怎麼辦，還沒談（待辦清單「12-09 22:06 補」）。
- **審核 kernel 思想實驗**（第 378 段，純討論）：收開新 kernel 的申請、判准了才掛到上一層；他說像 llm kernel／程式執行或全走信、申請先累積、給判的類似 mail ls／show 的工具；kernel 的一秒規則以後可能拿掉（沒定）。記在 `thinking/2026-12/09/審核kernel-討論-1209.md`。
- **cleanup hook**（第 377 段）：之後要有一個 hook，發現東西累積太多時把舊的清掉（例：`X/eca/a2a/events.jsonl` 沒截斷）；掛哪、多少算多、清還是封存都沒定（待辦清單「12-09 21:25 補」）。
- **eca 畫面關著時中途插話：「這個功能必須有」**（第 376 段）：怎麼做還沒談；proto8 做過 `proto8/py/aos/agentlib/cli_stream.py`（stream-json、stdin 不關），實測 `thinking/2026-11/14/wake-1114/02-實測.md`；搬到 proto9 要談的四件在待辦清單「12-09 21:20 補」。可跟「eca 不要 llm」一起看。
- 另：補全不寫死（第 375 段，現況已是，他放心了）。這幾件（中途插話、tooldef、cleanup hook）12-10 公司那邊都還沒談到。

**10:28 之後交完的線（都報過他）**
- wca 第五站前任：步 3 `353caa87f`、步 6 `98df44faa`、步 7 `092a0c043`、步 8 `6c54cbfa1`、步 9 `7fa234bad`（刪了 `maigpt-1209/bridge`、`maigpt-llm`、`fake-script`）；腳本 0.3.1 `d738e26c7`（埠 41319、反問面板 `.ask-tray`）、0.3.2 `4bd218f8b`（反問那則沒正文也處理）。它回報的數字：`run.sh` 1847／0、`run-webchat.sh` 288／0、`py/test.sh` 115／0、`tool/test.sh` 189／0、`maigpt-1209/test.sh --proto` 107／0（我沒自己重跑）。
- `chores-1210b`（sonnet，`af465a77433af60f7`，結束）：`214dcf70c`（tool/README）、`dea9ecd98`（dev-env 補 luna 一句）、`4b46d901b`（`real.sh` 預設 luna、補兩處 `agent ext add`，luna 36／0、45 秒；luna 一次回話 2～7 秒）。第一次沒綠是 proxy 的 ChatGPT 權杖過期（401），他 11:04 重新登入了。
- `p9-chore-probe-1210`（opus，`add508507b8c3d207`，結束）：報告 `82eb6a38c`（`wf/ws/eca-aos/p9-chore-probe-1210/報告.md`）——luna 普通 agent 5 件雜活全對、29 次請求；p9ft 在三層九隻的真樹上跟說明只差一處（路徑裡規則名打錯不印提醒）。沒測的：`say`＋`listen` 非同步交活、模型亂叫不存在的工具。暫存 `~/.aos/scratch/chore1210/` 留著。
- `p9-tools-1210`（opus，`a0e2b641fac9ee79f`，結束）：`83220d97c`（`read_file`、`list_dir`、`write_file`，在 `proto9/tool/base/`、共用 `proto9/tool/lib/aostool/`）、`ac97eca09`（安裝跟上，十支）、`e0aa8a0a1`（`mail_send` 加 `re_id`：信讀完被刪後用 `to`＋`re_id` 回；沒照字面做 `to`＋`re`，理由報過他、他沒反對）。回報 `wf/ws/eca-aos/p9-tools-1210/for-dispatcher.md`。留意：eca 的 system 說明合計 3058 bytes，上限只剩 14 bytes。

**等他回的**
- 明天三件（第 374 段，見最上「接下來第一件事」）。跑真頁面前要他親口放行。
- 不急、不追問的：洞那一頁另外 30 題；新洞 253、255～288；namespace 七件事、「可以帶哪些擴充」的指令、洞 232；換新版 home 後拿真的 Claude Code 驗；eca 當 kernel（原本等他把家裡沒推的推上來——12-10 晚已合併；家機那 11 筆只有原話、thinking、待辦清單、HANDOFF、筆記，沒有程式）；FUSE 樹他自己試、試過才寫規範（`P=~/repo/aos/proto9/tool/p9ft; $P/p9ft.sh up` → `cd ~/.aos/scratch/p9ft/mnt/have=agent,nohave=kernel` → `$P/p9ft.sh down`）。
- 我提過、他沒回的可開項（沒說就不開）：整理 proto9 過時字樣；打雜工沒測的兩項。（`aos9-down` 漏列孤兒 eca → `544d3bafa`、p9ft 規則夾名打錯不印 warning → `8f90bf691`，12-10 晚家機照第 384 段「能做的就先做」修了；家機跑測試要注意：`codex` 在 `/usr/bin`，測試防護會把整個 `/usr/bin` 拿掉而拒跑，中文語系 p9ft 有 13 項因 `ls` 排序失敗——線是另做 PATH 連結夾＋`LC_ALL=C` 跑的，測試腳本沒改）

**`~/aos9` 現況（只准唯讀，起停換版裝東西先跟他講）**
- `home` → `home-20261209d`（沒變）。已裝沒換：`home-20261210`、`home-20261210b`（都沒有今天的出廠工具三支與 wca）。畫面 `aos-eca-107aa3c2f0` 是我早上替他開的，他說先不用，不碰。換版他自己打：`aos9-down`（先用舊版）→ `ln -sfn home-<版> ~/aos9/home` → `aos9-up`。

**這個 session 怎麼做事**
- 子 agent 用 Agent 工具（背景跑、通知回來再看）：普通 opus、簡單與雜活 sonnet、設計用 fable。**同一批檔不同時給兩條線改**；並行的線在 `git archive HEAD` 的乾淨複本做（`~/.aos/scratch/<短名>/`）、全綠才交。
- 任務書必寫：`~/aos9`、`~/aos-home` 只准唯讀；真模型只准 `chatgpt-gpt-6-luna`（LiteLLM `http://localhost:4000`、不用金鑰）、量要小、401／429 就停；走 `commit-request`、不 push、不刪檔；程式檔 ≤300 行；程式輸出英文；不做舊相容；不准 `pkill`／`killall`、不要 `pgrep -f` 接 kill；不綁 41319、47319；FUSE 只掛自己的暫存樹、不掛 `~/aos9/run/main`、不碰 `~/.aos/scratch/p9ft/`；16:42～17:00 不 claim 不 submit。子 agent 的回報我自己再對關鍵的（commit 在不在、`claims`、殘留掛載）。
- **被使用者停掉的 agent 叫不回來**；要接著做得開新的，開之前跟他確認（第 363 段）。
- `commit-request`：`claim --line <線> <路徑…>` → `submit --line <線> --files <路徑…> --msg-file <檔>`；zsh 路徑一個個寫。頂層線名 `eca-aos-1210`，訊息檔放 `~/.aos/scratch/top1210/`。13:24 時 `claims` 是空的。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、進度、寄給 claude-win 的信。**寫時刻前一定跑 `date`**。殼指令寫簡單一點。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦（**同一題不要擺兩個推薦**，第 360 段吃過一次虧）；一答就先記原話、再派；做到一個段落提醒 `/compact`、提醒前先寫交接。

**push**：公司 16:45～17:00 推一次 `main`（常設例外）。**12-10 他 16:41 自己推了**（遠端到 `d1100034e`）；之後公司又多了 `6dbdb15cb`、`d4eb20a1c` 與 16:42 那筆交接，也都推上去了（家機 20:00 fetch 時遠端在 `5e7b5a00f`）。**家機 12-10 晚已合併**（家機 12-09 晚沒推的 11 筆＋公司 12-10 的 95 筆，`git merge origin/main`、不 rebase；段號衝突的處理見上面「12-09 晚家機（已合併）」）；**家機 23:00 推**（先 `commit-request claims` 看沒有線在交件 → `git fetch` → 能 fast-forward 才推，不 force）。

**不變的規矩**：未經確認不 push（上面的常設例外除外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；`proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；不寫他的 Claude Code 設定、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；不寫 Claude Code 自動記憶；只有 `main` 一個分支；**使用者的 email、姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務**（`thinking/2026-12/08/網頁聊天接llm介面評估-1208.md` 第 1、8 行有真主機名，不要引）；`~/.aos/scratch` 不清、`~/.cache/aos-commit-queue` 要留；打與推 tag 先跟他講；`/tmp/tmux-1000/` 的 socket 檔不清；不碰不是自己開的 tmux。
