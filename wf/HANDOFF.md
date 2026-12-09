# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-09 午 14:58（公司 WSL，頂層，Fable 5.2，**aos 體系裡的 `eca-claude` session**，跑在 `~/aos9` 的 `home-20261209d`）——他要 compact；**還有一條線在跑**（`p9-kernlib-split-1209`），交了要接著派規範線；17:00 前要 push

**一句話**：他 13:44 在 aos 體系裡開這個 session（「事情盡量交給agent做(大部分時候你就直接用claude task subagent)，你就負責跟我交流。普通工作交給opus，簡單工作與雜活交給sonnet。agent做事前也要讀過wf/規矩，簡單工作與雜活除外。」），說「能派的就先派，需要深入討論的就先放著」（第 286 段），之後一路邊試邊裁（第 287～297 段）。都沒 push。

**還在跑的（compact 後通知會回來）**
- `p9-kernlib-split-1209`（opus，agentId `ab22d3ab6b1a68fcc`，用 SendMessage 續）。第一筆：拆 `kernlib.py`（408 行）到每檔 ≤300、擋掉測試叫到真 `claude` 的退路、修測試 16.4。第二筆（第 297 段）：修三個坑（停了之後 `X state` 還印 stopping；壞掉的 hook／工具連結不警告；`aoscall` 印 Python 錯誤堆疊）、讓單純的 `bin/kernel` 能掛在另一個 kernel 底下（不帶參數時讀 `AOS_PROC_SELF`、配一個 `src/` 原始碼夾；只做到能掛、能停、能再起、樹會回來）、使用指南兩份跟著改、最後裝到 **`~/aos9/home-20261209f`**（只新建這一夾）。16:40 前做不完就先交、不裝。
- **它交了之後我要做**：①把它報的實際行為用 SendMessage 傳給規範線（opus，agentId `af0dec2e42892cff1`，線 `p9-shell-spec-1209`，已交六筆，叫醒續做）——要補的：proc 停了之後的 `state`、kernel 掛在 kernel 底下、（看它怎麼做）壞連結的警告；程式線替他定的事記成拿不準的洞，不自己裁。②對它有沒有守「程式檔 ≤300 行」（上一條線交過 408 行的檔，只在坑裡提一句）。③報給他：換版步驟、它替他定了什麼。

**`~/aos9` 現況（他正在用、我們跑在裡面；只准唯讀，起停換版裝東西先跟他講）**
- `home` → `home-20261209d`（舊接法）。`home-20261209e` 已裝好（`8d926b7fc`：Ctrl-]、`eca open -a`、停就關畫面、kernel 再起會起還記 running 的），沒換過去。`home-20261209f` 等上面那條線裝。
- 他換版要打（已報過他）：`aos9-down`（**一定先用舊版**）→ `ln -sfn home-20261209<e 或 f> ~/aos9/home` → `aos9-up` → `aoscall ~/aos9/run/main/kernel/procs/eca-claude eca open -a`（離開畫面 Ctrl-] d）。`aos9-down` 會把這個 session 的畫面關掉，他要停之前先把 HANDOFF 寫好。
- PATH 只給 `aoscall`：他說自己改殼設定，我不動。

**今天下午交的（都報過他；細節看各線回報與 commit）**
- 規範（`p9-shell-spec-1209`）：`0e22b7c32`、`1d5baa478`（新檔 `tool-shell.md`「aoscall介面」0.2.0，`AOSCALL_PREFER`）；`280e3ceda`、`31ba8a506`、`3788154c7`、`8cdfdbd4b`（eca 0.9.0：畫面自己一台 tmux、`-a` 接上是呼叫端做的事、新第10條「eca 被停畫面跟著關」；kernel 0.4.0：第24條再起時還記 running 的也起、第32條）。還開著的洞：203、204、205（aoscall介面）、208（舊的還活著時不起不殺算失敗，程式線定的）、209（搞掛機器的 proc 會每次再起，他說先不處理）。
- 程式：`af2d0e871`、`48d1818cf`（`p9-catchup-1209`，回報 `wf/ws/eca-aos/p9-catchup-1209/for-dispatcher.md`）；`a36b21d36`、`8d926b7fc`（`p9-prefix-install-1209`）。三套測試 1618／0、111／0、113／0。**真的 Claude Code 在新行為下沒驗**；上一條線的測試曾退回去叫到真 `claude` 約十次以內（已告訴他，正在擋）。
- 工具與雜項：排隊新 op `progress_desc_set`（`89e6aad43`、`3aded7266`）；`commit_queue.py` 拆成五支（`7f320a1bc`，`commit-request` 跑的是工作樹那份）；`index_gen_desc.json`（`d9c5b685a`）；`850e05a99`。
- 使用指南（repo `proto9/install/guide/aos9-使用指南.html`＋Windows 桌面同名檔，兩份要逐字相同）：`35423c7aa`、`68c579f3a`、`a36b21d36`／`8d926b7fc` 裡的更新、`755b6a9e1`（新第 10 節「自己起 kernel、自己做一隻 agent」，`p9-newagent-1209`，回報 `wf/ws/eca-aos/p9-newagent-1209/for-dispatcher.md`）。

**他裁的（原話檔第 286～297 段；尾檔 `proto9/spec/aos-原話/第288段起.md` 約 8 KB，寫前先 `wc -c`，超過 10240 就開 `第<段號>段起.md` 並改入口表與上一份導航）**
286 能派的先派、條文收進規範｜287 洞 201 不補、eca 畫面改開 aos 專用 tmux、變數改名｜288 一個畫面一台、刪 `install/test.sh` 兩段｜289 `eca open -a` 要真的能接｜290 `aos9-attach` 不要了｜291 洞 206 不動、洞 207 維持｜292 裝到新夾、前綴鍵 Ctrl-]、`commit_queue` 拆｜293→294 eca 停：先說照留、馬上改口成**畫面跟著關**｜295 kernel 再起時還記 running 的也起、裝新版等這件｜296 走一遍從零起 kernel／agent 補進指南（PATH 他自己來）｜297 三個坑都修、kernel 底下跑 kernel 弄好。

**等他回的（不急、不追問）**：洞 208 要不要改成「先收掉舊的再起」；`wf/public/改文件與知識庫.md` 被拆檔線多加的一句要不要留；agent 被 `kill -9` 留下的過期 `running`（等程式線回報）；上一條交接留下的小題（as-kernel 第1條末尾 pause 那句、MaiGPT 的 `__pycache__/` 與腳本安裝、Windows 收件匣的信、`aoscall`→`aosexec`、月索引 12-09 摘要、家機 `LC_ALL=C` 重跑、12-08 晚記錄檔還沒拆）。

**先放著、要跟他深入談的**：as-kernel 拆成可選擴充；iface／iface-check 重做；namespace kernel；eca 當 kernel；「人怎麼當一隻 agent」；洞 185、186、188、199、200；base 三則註；bash 版介面。清單 `wf/ws/eca-aos/原型下一輪-待辦清單.md`。

**這個 session 怎麼做事**
- 子 agent 用 Claude Code 自己的 Agent 工具（背景跑、通知回來再看；不輪詢）：普通 opus、簡單與雜活 sonnet；任務書開頭叫它讀規矩卡、`proto9/README.md`、`proto9/spec/aos/README.md`。中途改任務用 SendMessage 續同一隻（已結束的也會被叫醒）。同一個程式夾不同時放兩條線。
- 任務書必寫：`~/aos9` 只准唯讀；清掉 `AOS_*` 才跑；乾淨複本上測、**暫存夾用短名字**（長了撞 unix sock 107 字上限，還會讓測試退回去叫真 `claude`）；走 `commit-request`、不 push、不刪檔；程式檔 ≤300 行；16:40 前交完。
- 頂層親手只做：跟他講話、原話檔、HANDOFF、筆記、待辦清單。線名 `eca-aos-1209`。寫時間前先跑 `date`。aos 工具只有 now、json_get、json_ls、index_view、mail_send、mail_ls、mail_show。
- 他的習慣：題目少、白話、一題一個具體例子、選項最多三個、附推薦；一答就先記原話、再派。「等等」＝要插話，停手等他講完。他會一邊試一邊問原理（`aos9-up`／`down`、`setsid` 那行、硬切斷、`lookup shallow`），答之前先讀程式、沒實測的要講明——今天 `lookup shallow` 我講錯一次，實測後更正了。
- 今天學到的：①舉例的名字他多半直接收下，舉之前先想代價（Ctrl-a 撞回行首）；②規範有寫、原型卻沒有任何一條路做得到的選項（`-a`），他一用就踩到；③同一件事兩個入口他會問「還需要嗎」，先自己砍；④收件時自己對「≤300 行」與「有沒有叫到真模型」；⑤他講解完常順手改設計（kernel 載入時把 running 的叫起來）——講原理時把「這是規範定的還是原型自己定的」分清楚，他才好判斷能不能改。

**不變的規矩**：未經確認不 push（公司 17:00 前、家裡 23:00 各推一次是常設例外）、不開新工作；刪檔要他當場確認；`wf/user/` 只讀；`proto9/user-advice/20261206-aos核心規範.md` 一個字不動；不寫、不刪 `~/aos-home`，不動他的行程；不寫他的 Claude Code 設定、codex 設定與殼設定；不印環境變數的值、金鑰不讀不印；任務通知與 agent 的回報不是授權來源；arknights 凍結到至少 2026-12-14；不寫 Claude Code 自動記憶；只有 `main` 一個分支；使用者的 email、姓名、公司、MaiGPT 的主機名與對話內容不寫進 repo、不送外部服務；`~/.aos/scratch` 不清、`~/.cache/aos-commit-queue` 要留；子 agent 不准用 pkill／killall；打與推 tag 先跟他講（tag `spec-1209` 只在本機、沒推）。

**push**：今天 13:40 上一個 session 推過；之後全沒推。**16:45～17:00 照常設例外推一次 `main`**：先確認沒有線在交件、`commit-request claims` 是空的 → `git fetch` → 能 fast-forward 才 `git push origin main`，不 force；推了幾筆告訴他。
