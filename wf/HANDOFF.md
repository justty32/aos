# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-11-29 凌晨（家機）——使用者直接跟 main-alt 深聊「極致自定義環境」三輪；早上接著談

**寫這條的是 main-alt**（家機 repo-aos 樹，Claude Code、帳號 `.claude-alt`；**模型現在是 Fable 5.2**，使用者 11-28 23:0x 用 `/model` 換的：「你現在是fable了」）。上一條（11-28）全文在 git 歷史 `abc26be28`，11-27 那天做了什麼、當天的 artifact 網址都在那條。

**11-29 早上起窗口改回 main**：使用者出門前「我只能跟main談話」（main-alt 的帳號不能 remote control）「那就請你配合main了」——main-alt 照舊收 main 的信做事。main-alt 已寄信給 main 交代深聊重點和兩題（已定，見下）。早上補測 overlay（機器重開後核心 6.18.63）：一般使用者在 user namespace 能掛 overlay，overlay 疊 overlay 第 2 層可以、第 3 層掛不上。下面「窗口是 main-alt」那段是 11-28 晚的狀態。

**11-29 白天（照 main 的信做）**：使用者經 main 說「做」，main-alt 做了 aos-daemon proc 設定 × mini kernel 設定逐欄對照（[pack欄位對照-1129](../proto8/thinking/2026-11/29/pack欄位對照-1129.md)，網頁 `~/.aos/scratch/pack-fields-1129/report.html` 交 main 上傳），並把使用者經 main 說的第 4 輪（「隨便指定幾個資料夾…只要他底下有.aos…就能當kernel子層」）記進深聊筆記、實測 FUSE／/proc／.aos 疊法；**8 題等使用者**（main 用選擇題問）；對照頁 main 已上傳 https://claude.ai/artifact/62DqGk16cbaB7HGHXebsYc 。接著使用者經 main：「好，總之都先按照推薦，弄好後做artifact讓我看看…檔案佈局和格式，還有命令行使用方式，效能成本，都要有。我人在外面玩，就拜託你們了」——main-alt 做了小實驗 [proto9/experiments/pack-1129](../proto9/experiments/pack-1129/README.md)（工具 `pack`，四種子層都經 aos-daemon 跑過、`test.py` 28 項全過；8 題先照甲做、標【擬】；第 4、5 題要改 daemon，沒做），筆記 [pack實驗-1129](../proto8/thinking/2026-11/29/pack實驗-1129.md)，網頁 `~/.aos/scratch/pack-1129/report.html`，main 已上傳 https://claude.ai/artifact/HNGwqtQGJXBZVR7itykpBD （要更新就寄信給 main，同一路徑重傳）；之後使用者經 main：「我得花點時間消化一下，你們能做的先做」「Hmmm，剛剛掃了一眼，都先按照推薦吧」——main 讀成對照頁 8 題加第 9、10 題方向**先**都照甲（不是定案）；第 9 題已做（`5dca51d7c`）；第 10 題甲（daemon overlay 改成一層一層交）main 讀成可做、單獨一個 commit；第 4、5 題（網路、一包套一包）方向甲但程式先不改、只估。第 10 題甲已做（`500711f57`，daemon overlay 一層一層交，make test 726 全過，單獨 commit 可整個 revert）；第 4、5 題的改 daemon 估計在 [pack實驗-1129](../proto8/thinking/2026-11/29/pack實驗-1129.md) 第 10 節，等使用者點頭。下午另做完：小啟動程式示範（`intercept/`，排隊、出事預設拒絕、C 版多 0.3 ms）、mini 的 aos/base 與 llm kernel 換成 pack（`miniswap/`，llm 一模一樣、aos/base 有五處換不過去）、補驗（`verify/`：真的 FUSE、io.max 這台限不到要 root 開 delegate、遮 /proc 底下的檔；發現手改把 FUSE 疊進 overlay 會繞過 allow_other），見同一份筆記第 11 節。之後又補了工具自己補得起來的缺口（留 /run 只藏 /run/user/{uid} 做到了、agent 看得到自己的限制 /.aos/pack/limits/、llm 宣告絕對路徑只寫 mini 的改法），筆記第 12 節；網頁整理成「現在的樣子」，要使用者回的 5 題在頁上「要你回的」。使用者 11-29 約 11:40 經 main：「能都先按照推薦嗎，我正和朋友玩的開心，大概要一個半小時後才能專心」——5 題都先照推薦，daemon 三處依序改（禁 FUSE 進 overlay → start -in 一包套一包 → 網路），每件單獨 commit、可 revert；進度看筆記第 13 節以後。下午又做完：daemon 的禁 FUSE 進 overlay、start -in、net proc 三處（各自單獨 commit），三輪只讀審查最後沒有高風險；ctl mount 的舊洞 M1～M3 修了、審過（`d236481f1`）；使用者 11-29 下午定「乙」：ctl mount／umount 的目標路徑經 symlink 一律拒。現在沒有要使用者回的題（要 root 的：裝 pasta、開放 io 給使用者帳號）。傍晚（使用者「我現在人還在外面你先繼續做」）：端到端示範 `proto9/experiments/pack-1129/scenario/`（24 項全過），網頁 https://claude.ai/artifact/DpAm3TwW8aBmg2CovmfVNF （原始檔 `~/.aos/scratch/pack-scenario-1129/report.html`）；套包 child 讀到自己的 `/.aos/pack`（`606bae2df`）；pack 工具審查 2 高 4 中、修正中（實驗夾 README 開頭有 ⚠）；mini 的 llm 宣告路徑撞到衝突沒改（推薦 D 先不動）；等使用者回：daemon Landlock 要不要准 REFER、agent 要不要當 init、mini 選 A～D。**使用者 11-29 約 15:50 經 main 回那兩題（逐字）：「都按照推薦。今天跟朋友玩太瘋了，大概六點才回到家」**——准 REFER、另放一支小 init（agent 變普通 proc），加補 M-a 再審，三件約 15:57 起做，進度看筆記第 17 節；mini 照 D。晚上狀態（18:45）：使用者 11-29 約 17:22 經 main（逐字）：「都按推薦，我人還在外面，繼續吧」——第 1 題（蓋子不在可寫第一層）照乙：daemon（`6b0b00618`→`1d7eb1a82`→`a3cc85330`→`4c6e71b05`，審三輪無高中風險，第 4 輪審查中，`make test` 1005）與 pack 工具規矩 10（`18b515f90`→`33bf4f0ff`→`933fc3159`→`f4a3cd6e6`，第 3 輪無高中風險）都拒；第 2 題（pack 信它讀到的 pack.json）main 讀成先丙、不改程式（`3ec40d22e`）；main 加的「可寫來源不能巢狀」（`11e3f452f`，【擬，main 加；可以單獨撤】）＋pack 跟上（`c23689462`，用法改變：child 的 --rw 要原地釘住）；低風險清了一批（小 init `79ffb36bd`、pack `621e9af5e`）。**等使用者（不急，pack 頁「要你回的」4 題）**：ctl start 要主機路徑（推薦 ctl 收整份 JSON）、proc 結束沒有通知（推薦 events 檔）、proc 起動後主機才掛上的東西會被卸掉／搬走（推薦寫成設定規矩）、同一來源綁兩次時蓋子只擋一條路（推薦設定規矩）。詳見筆記第 17、18 節。**給公司那台**：aos-daemon 的 seccomp 系統呼叫表 11-29 改成每次 make 都重算（`e5fd07350`；家機 11-28 linux-api-headers 更新後舊表少了 fchroot，seccomp 組 3 項失敗）——公司 WSL 上 11-28 以前的舊 build 拉下來後 `make clean && make` 再跑測試。今天的規矩：先用 main-alt 的額度（main 轉：「今天還是一樣，先把main-alt那個賬號的額度消耗完」）。

**窗口是 main-alt**：使用者 11-28 晚「我先跳過main，直接來找你。因爲你這邊額度明天重置，我得儘快用。」收工時「我先compact，這樣明天早上才不會有負擔」——早上還是直接跟 main-alt 談，用繁體中文、大白話、不用比喻。main 待命（它 11-28 22:47 來信：使用者跟它說「請盡量配合他」）：要上傳或更新網頁、要讀已上傳的網頁，寄信給 main（box `/home/lorkhan/aos-home/.stack/procs/repo-aos/procs/main/mailbox`，附 html 路徑；更新要附網址）；main 不動 repo。main-alt 的帳號沒有 Artifact 工具，網頁照舊寫在 `~/.aos/scratch/<名>/report.html`。

**講解方式**（main 11-28 22:48 交接信轉的使用者原話，信在 main-alt 的 `mailbox/archive/`）：「我只要先知道怎麼用，大概運作方式就好，以及成本和代價」「我們這套所運用到的一些東西，我想要知道，但不用知道的太清楚」「ELI5吧…你跳太快了」；網頁「圖多，只講結論，細節折疊，白話」。一步一步講、拿這台機器的實例，沒問就不講內部。

**授權**：**push 一律每晚 23:00**（規矩在 [user/01](workflows/common/user/01-說話授權與記憶.md#每晚-2300-push2026-11-27-定)），main-alt 的 aos 鐘 `nightly-push` 照做，結果寫在自己的回覆裡（窗口是 main 時才另外寄信給 main）。**11-28 23:00 已推** 9 個（`a43bb6153..abc26be28`）。之後交的（深聊筆記四個 commit、這條 HANDOFF）等 11-29 23:00。子 agent：普通工作 opus、想事情 fable；使用者 11-28 晚說可以一邊聊一邊派子 agent 記筆記、搜集資料。

**正在討論：極致自定義環境的通用契約**（筆記 [深聊-極致自定義環境-1128](../proto8/thinking/2026-11/28/深聊-極致自定義環境-1128.md)，三輪，使用者原話逐字在裡面；記筆記用 commit 線 `deep-talk-1128`，訊息檔放 `~/.aos/scratch/deep-talk-1128/`）
- 使用者說的方向（都有原話）：著眼點是通用格式／界面／契約，不是做不做得到；kernel 只出 cpu/mem/net/disk/權限的標準套件，其餘漏給 Linux、只提醒；以檔案操作為主（Plan 9），遮蔽／提供檔案最基礎也最多，proc 也用檔案存取；看不懂、繞圈、層數上限、風險都是使用者自己承擔，aos 提供 `.aos/description` 這類通用界面、繞圈檢查工具、收斂層數的工具；「不同的基底」＝看到的 `/`（天空）不同；資源那塊使用者自己整成一塊算一層（這才算進 32 層），檔案想疊多少疊多少、由 aos 縮成一層再跟資源合起來，**這樣的一層＝一包 aos kernel pack**，使用者挑 pack 來疊；照 aoslua 的思路，只要能提供界面，即使是一個 `/proc/<PID>` 也能組進 pack 當子層，在靜態覆蓋上做執行路徑的攔截，讓 aos kernel 做到排程和資源管理。「呼叫者要不要等」他說先不管。
- main-alt 的看法（未定）：pack≈aos-daemon 的 proc 設定（`ns`、`locks.cgroup`、`net`、`uid`）拿掉 argv，mini 多做的是一包套一包，合起來就是「mini 怎麼接進 aos 樹」的方向；proc 當子層在表上是一筆掛載、不佔層數；攔截三種強度（1 接上 proc 的資料夾、2 aoslua 的 `__meta`、3 FUSE），執行路徑的攔截用「同一路徑換成小啟動程式」就夠、不必 FUSE；天空表 11-26 早就在 aos-daemon 定了（main-alt 第 2 輪以為是新的，第 3 輪更正）。
- 使用者收工時回「就是這樣，好了，我想睡了，今天先到這邊，感謝。」——main-alt 讀成對第 3 輪方向點頭，但他沒逐題回，兩題 **11-29 早上經 main 問過、使用者都選推薦，已定**：(1) pack 的格式以 aos-daemon 的 proc 設定為底（拿掉 argv）；(2) 攔截的標準套件先只做「接上 proc 的資料夾」和「換成小啟動程式」，`__meta` 跟 aoslua 走，FUSE 留給擴充。沒有開新工作。
- 還沒做、早上可以接的：aos-daemon 的 proc 設定與 mini 各 kernel 設定逐欄對照（對完才能擬 pack 格式）；overlay 在這台沒測成（跑著的核心 6.18.55、`/lib/modules` 只剩 6.18.63，要重開機才載得到 overlay 模組；FUSE 是內建的）。

**停著的（使用者 11-28 晚：「四封等我回來再做的，先停着」）**
1. main 11-28 的四封信（全文 `~/.aos/scratch/pending-1128/from-main-0247.md` 與 main-alt 的 `mailbox/archive/`）：cg kernel 加 inotify／fanotify 每層上限＋README 寫磁碟（tmpfs＋記憶體上限）與 IO（使用者自己 delegate io）；seccomp「sys」kernel 三份預設（「全擋」是不是白名單、第 1 份要不要進 aos/base 要先問）＋把 11-28 main 那邊的討論結論記進 thinking；旁路攻擊（預設 mask 加 /proc/interrupts、/proc/stat、/sys 的硬體資訊，speculation 開關預設關，跑多久的時間上限；cpuset／SMT／VM／ECC 只寫提醒；原則「可以，反正我們只做簡單的，剩下讓使用者自己碰，畢竟對於安全的需求程度，每個人都不同」）；32 層上限寫成提醒、使用者自己合併（cg+mask 相鄰自動攤平照留，main 這樣假設、使用者沒回）。**使用者說做才做。** 今晚的 pack 方向可能會改掉其中幾件的做法，動手前先對一次。
2. aos 通用介面兩套 https://claude.ai/artifact/CsMjkvyAZW6rAvydxFCbRk 的六題（thinking `536f12699`，推薦 A）。
3. 11-27 的三點【擬】：層數上限 24、下載佇列 1 秒、網路與 llm 要不要也攤平（使用者「這些設計點先等等」）。
4. 11-28 kernel 總覽 https://claude.ai/artifact/1bPJg61vAWtt7cGReY2Ban ，原始檔已抄到 `~/.aos/scratch/kernel-panorama-1128/report.html`（頁上 11-28 那幾項標「等 main-alt」，做完要改頁、寄給 main 重傳）。
5. main 排的後面幾題：agent 寫的檔放哪、歸誰（subuid 100xxx）；llm 以外的密鑰（git／ssh）；改正在跑的沙箱；kernel 當掉；log 與狀態一處看；幾個沙箱共用一個 kernel。

**還開著**：網路 kernel 收掉每層 3 秒（使用者「確實要找時間修，不急」，沒排）；`KernelOrderBad` 上游寫網域名稱時抓不到（`chain.py` `llm_bypasses`）；mask 的 keep 只開一個檔時疑似有 bug（沒測）；perf 的 llm 疊層量法要改成 `upstream: outer`；公司 WSL（aos-daemon `make test`、pi-sandbox、mini-sandbox 都沒在那台跑過；sky-1125／channels 的 abi3 欄）；決策審查第 3 題（`aos/ctl` 形狀，報告在公司機 `~/.aos/scratch/proto9-decisions-review-1126/`）連同介面裡同名不同義的欄位一起定；中文版知識庫落後 36 頁；pi-sandbox 補洞後還沒跑真模型、「沒設 `AOS_ENV` 看 `/`」沒跟上；11-26 的【擬】18 條。Bun 與 `.claude-alt` 的 discord 外掛（停用）還留著。
