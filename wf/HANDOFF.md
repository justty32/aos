# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-04 晚（家機，main，Fable 5.2）——重看公司當天交的；fable 重新設計介面寫法，使用者回了第 30、31 段（schema 題定；表名由介面自己在 `.aos` 裡說）；原型第三版與一頁；修了原型小毛病、resume 修法的洞、install.py 換檔；22:2x 起聊：第 32～34 段（aos 整個建立在檔案體系之上；物件只有檔案，介面可以用資料夾或 JSON 寫，Lua 拿掉）

**狀態**：家機 12-04 22:04 收工時寫，22:57 使用者去睡前補過，23:xx 原型第四版交了之後再補（**23:xx 這一版只在家機，12-05 晚 23:00 才會推上去；公司 12-05 白天看到的是 22:57 那一版**）。23:01 的 push 推了 15 個 commit（`92bd97833..33aaf46b5`，main-alt 的鐘做的，fast-forward、沒 force）；**之後家機又交了、還沒推的**：原型第四版 `fd469b0d9` 與它後面收尾的 commit。使用者 23:0x「先停在這邊吧」，main 停手；那時還有一隻改頁的 opus 在跑（停不掉，跑完不發佈、不交，見下面講頁的那一條）。信箱沒有欠的信（main-alt 推完寄的那封讀掉了）。家機 main 自己的細節在 [wf/ws/main/notes.md](ws/main/notes.md)。

**session 內授權**
- 使用者今晚（逐字）：「剛compact完成，先看看剛剛git pull下來的東西。事情盡量交給agent做，開多少agent都可以。你就負責跟我交流」；19:5x 對三件事（派 fable 重新設計介面寫法、補 resume 修法的洞後在這台跑 `install.py`、只修三個原型小毛病）「都好，我在忙別的，你先隨意」；20:4x 對「`install.py` 原地寫 C++ 執行檔的毛病要不要現在修」答「修」。今晚是 main 自己開子 agent 做（普通 opus、規劃 fable），沒經 main-alt。
- push：家機 23:00、公司 16:50（16:45～17:00 不交件）。寫時間先 `date`。
- 公司那條仍有效的：他講想法→逐字續記（12-04 的檔 [aos底下與元表-1204](../proto8/thinking/2026-12/04/aos底下與元表-1204.md) 現在到第 34 段），只記不評；題目給法是大題一次一題、小【擬】三條一批；他很忙，不催；「**重點在於極輕量、單純，KISS原則**」每份派工書都寫進去。

**今晚定的（原話第 30、31 段）**
- 第 30 段「1. 不要用xxx/.aos/kernel-01，這太醜了，想辦法。2.好」：**題 2 定**——介面樹取代 12-03 的 `schema.json`，東西叫回「介面」，位置與變數 `spec/iface/<名>/`、`AOS_IFACE`，JSON Schema 退成葉子內容的格式之一（main 轉述時漏了「可選的 `check` 換成介面可以被 call」，那一項仍【擬】）；題 1 的全名表 `X/.aos/kernel-a01/` 被否決。
- 第 31 段「還是太醜...就不能kernel-a01的定義那邊，kernel-a01/.aos內說，他要用kernel當那個嗎」（否決 main 提的「表名＝介面名去掉編號」）：**表還是 `X/.aos/kernel/`，用哪個名字由介面自己在它的 `.aos` 裡說**。方向是他的；細節【擬】：資料夾寫的介面是 `kernel-a01/.aos/table`，內容一行 `kernel`（`table` 這個字是 main 先起的，跟他說了可以換，**他還沒回**）；沒說的介面沒有表。
- 第 32、33 段（22:2x～22:4x，compact 後他說要聊；**方向是他自己講的，不是答題**）。第 32 段：read／write／exec（讀寫一串 byte、丟一串 byte 給它執行）配上對樹的操作（新增／移除／改名／列出節點）與 cd／pwd，是「一套元界面，.aos/.meta/中的」；節點能不能繼續往下是節點本身的屬性（drwx）。第 33 段（逐字）：「唉，所以搞到最後，就是發現aos體系，其實就應該完全，整個，全部都建立於plan9的這些檔案體系之上。至於我一直很想要的json,lua table,c++ class通用這些，看起來終究是不太適合，不過這樣也好，aos體系也算是有這樣的特色在了，如果需要這些的話就後續我們自己再去做界面規範，和相應的掛載程式，現在就先不管了。」第 34 段（22:5x，回 main 問的「原型的 Lua、JSON 兩種載體拿掉可以嗎」，逐字）：「先拿掉吧。只是在界面設計這塊，我會希望我能用json去描述，不然每種界面我都要用資料夾，inode...」。三段合起來，**main 的讀法**（在終端講了）：被檢查的物件只有檔案系統上的東西（Lua table、JSON 當物件拿掉）；介面可以寫成資料夾，也可以寫成一個 JSON 檔；Lua 寫的介面拿掉（兩份設計檔檔頭有補記，正文沒動）；小【擬】第 10、11 條只有 Lua 那一半不用回；JSON 寫的介面沒有連結、放不了程式（「先滿足 a01」與介面自己的檢查怎麼寫還沒設計，main 要帶選項給他）；基礎操作在檔案系統上 Linux 本來就有，`.aos/.meta/` 只放跟檔案預設不一樣的（現在是 `call`、`index`）；proto9 已定已做的「用 `檔.json#/…` 讀設定檔裡的值」main 讀成不算在「先不管」裡，**等他糾正**。原型**第四版做完、交在家機了**（`fd469b0d9`，12-04 23:0x；**沒推**——使用者 22:57「我要去睡覺了，今天先這樣」，main 跟他說了「做完交在這台、不推，想先推就回一個『推』」，他沒回，所以最晚 12-05 晚家機 23:00 才推上來）：照第 33、34 段拿掉 Lua 與「JSON 當物件」；介面可以寫成資料夾或一個 JSON 檔（`iface/kernel-a01.json`、`kernel-a02.json`；只寫名字時先找資料夾、再 `.json`、最後 `.aif`【擬】）；刪 `iface.lua`、留 `iface.json`；`fits.lua` 40 行沒動、`aos-fits` 160 行；兩批測試 127、33 全過（main 重跑）。README 列了 JSON 寫的介面做不到的（沒有連結、放不了程式）與其他實跑出來的限制。**公司 12-05 白天 pull 到的原型還是第三版；不要在公司重做第四版**，要動 `proto9/experiments/iface-tree-1204/` 先等家機推上來。報告在家機 `~/.aos/scratch/pull-1204/proto-fourth-files-json.md`。
- fable 設計的其餘部分（保留字只剩 `.aos`、照第 7 段查找順序只看在不在、`.aif`、「先滿足 a01」＝把葉子連進來、名字不固定的另立介面 `procs-a01`、decl 就是物件自己寫的介面樹、12 條小【擬】）**都還是【擬】，他沒逐條回**。

**今晚的產出**
- 設計：[介面寫法-1204](../proto8/thinking/2026-12/04/介面寫法-1204.md)、[介面寫法待定-1204](../proto8/thinking/2026-12/04/介面寫法待定-1204.md)（`21c4277e7`；兩份檔頭有 main 的補記，講哪幾處被第 30、31 段取代）。
- 原型 [iface-tree-1204](../proto9/experiments/iface-tree-1204/README.md) **第三版**（`d5f52474e`、`96f625ee7`）：fable 的設計加第 31 段的表名做法（介面在自己最上層的 `.aos/table` 說表名；物件有擺 `X/.aos/<表名>/` 就去那裡找成員，沒擺看物件本身；沒說表名的介面沒有表）。`tests/run.sh` 兩批在家機全過（不用 kernel 115 項、接 kernel-first-1204 的真 kernel 32 項）。實跑後看到的（已在終端跟使用者講過，也寫在 README「洞」與頁第 3 節）：擺了表就要擺全，所以成員在最上層、`.aos/kernel/` 只放 `exec` 的物件（aos-daemon 現在這樣）不合 kernel-a02——早上題 1 甲、題 2 甲已裁的後果；表名取成 `proc`、`description` 這種已有意思的名字，會把那個東西當成表（程式只擋 `.aos`）；`.aos/table.aif` 也算數；表名裡夾空白照收。
- 給使用者看的一頁「介面寫法重新設計」：https://claude.ai/artifact/9QcQYUanNVMVnYrPFyds1f （12-04 21:24 發佈，網址已給使用者；第 3 節是照第 31 段做出來的樣子與實跑結果；源檔與網址在 `proto9/docs/pages/iface-writing-1204/`；**從家機的個人帳號發的**，公司帳號改不了，要改請改源檔、家機重發，或公司另發一頁）。**線上這一版還停在 21:24，沒有跟上第 32～34 段與原型第四版**（還在講三種載體）：12-04 23:0x main 派 opus 改源檔，使用者接著說「先停在這邊吧」，所以改完的結果不發佈、不交，留在家機工作樹，等他說要不要。
- 重看的紀錄 [家機重看-1204](../proto8/thinking/2026-12/04/家機重看-1204.md)（`afafb867c`；**不是使用者的裁定**，寫「定」的都附段數）：四個原型在家機重跑的數字、重現的洞、跟原話對不上的地方、今晚修掉的、預演查到的。**第 4、7 節是請公司（eca-aos）動手的**，下面「請公司做的」只列標題。
- 修掉的：原型三個小毛病 `f1ba2474b`；resume 修法的洞 `b615210e2`（行為改變：「通知＋沒有 `result` 鍵的錯誤」不再一律重試，照錯誤本身分；低 3 條還開著）；`install.py` 換檔 `3da53d91f`（`cpp/Makefile` 把十支執行檔與 `libaos-inst.so` 先連結成同夾的 `.名字.行程號.tmp`、同一行改名換上，不再原地寫；唯讀審找到的退步〔暫存名固定時兩個 make 同時建會留下權限 644 的壞檔〕已用帶行程號的名字補掉，160 輪 0 壞；還有的限制寫在 commit 訊息與「家機重看-1204」第 5 節，其中 `/bin/sh` 是 dash 的環境沒驗過）；中文版知識庫跟上三頁 `736973037`；start-eca 的 system.txt 抄本 `ccb1d3ce5`。
- **這台 20:32 裝了新程式**（含 `3dd6edaf2`、`b615210e2`）。這台所有的樹（repo-aos、mod_skyrim、narr-amber、repo-vc、llm）共用同一份 `proto8/bin`，所以全部一起換；安裝中 Skyrim 樹的 `main-room-112911` 因 `LaunchFailed cannot start: aos-fsm (Permission denied)` 停掉，已用 `aos-agent ctl start` 起回來（這就是換檔修法的起因）。舊的 `bin`／`lib`／`include` 備份在這台的 `~/.aos/scratch/install-backup-1204/`。換檔修法交了之後**沒有**在活樹重跑 `install.py`（C++ 原始碼沒變，下次安裝才用得到新的 Makefile）。
- **commit-request 的一個限制（沒修工具）**：`--rm` 會把路徑上層的連結解開（`commit_queue.py` 的 `norm` 對上層資料夾做 realpath）。工作樹裡某個資料夾已經換成連結時，要刪它底下舊檔的 `--rm` 會回「--rm but not in HEAD」，所以「資料夾換成同名連結」沒辦法一次交。今晚的做法：先把連結拿掉、單獨交刪除（`d5f52474e`），再把連結放回去交其餘的（`96f625ee7`）。

**請公司做的（細節在「家機重看-1204」第 4、7 節）**
1. 改並重發 `iface.html`（公司帳號發的那頁）：三列標「定」過頭、六列沒標、過時的字、「還等你的」補依 cwd 找的三題。
2. 查公司 12-04 13:51 那次（樹跑著跑 `install.py`）有沒有 proc 因 `LaunchFailed … Permission denied` 停掉沒人發現；下次在活樹安裝前先 pull 到含換檔修法的版本（`3da53d91f` 之後）；公司的 `/bin/sh` 若是 dash，先跑一次 `proto8/py/tests/test_install_swap.py`。
3. 規格與筆記的幾處改字（namespace 那句的「定」、`依cwd找-1204` 引 10-27 的 `AOS_CLAUDE_CODE_CLI_HUB`、agent 規劃跟上第 19 段）。
4. 把「被 `add` 進來的 kernel 被 kill，它起的照活」（跟第 21 段衝突）與六條方向級的小【擬】擺給使用者。
5. 還停在 `1456e74ec` 之前的兩份 system.txt 要不要跟：`proto8/templates/agents/eca-pi/system.txt`、`wf/ws/main/def/system.txt`。

**還開著（等使用者；他說會慢慢看，不催）**
1. `table` 這個字要不要換；介面寫法的 12 條小【擬】（第 10、11 條在第 33 段之後不用回）；「`check` 換成介面可以被 call」；JSON 寫的介面怎麼表達「先滿足 a01」與介面自己的檢查（第 34 段之後冒出來的，main 要帶選項給他）。
2. 公司那條的第 1～4 項照舊（他看「aos 第一版：介面與行為」那頁之後的意見與頁上的洞；agent 三題；依 cwd 找三題；kernel 與 proc 小【擬】25 條與早上那批）——其中頁上的洞「每次 exec 多約 33～38 ms」要改成看起的節奏（見家機重看第 2 節）。
3. 公司那條的第 5、6 項（第 29 段還沒照改、累積後派 fable）**已做**：就是今晚的設計與原型第三版。

**仍開著（照舊，見 git 歷史 12-03 那條）**
- 第十一輪 agent-sock-1202 剩的、改名 7 條【擬】、core 的兩題、12-01 thinking 的 16 處 spec 改動、`proto8/kernels/README.md:12` 的舊名——使用者說過去的會整個重寫，先不追。
- 信箱沒有欠的信（22:04 看過，沒有信）。沒有還在跑的子 agent。
