# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。


## 2026-12-22 13:30（公司，compact）——alt（窗口）

寫的人：公司 alt。回覆繁中，白話、短，先講結論，選項框一框一題。今天規矩：sol 代替 sonnet、opus 只指揮審 diff；設計題 fable、astra、argon 一起、opus 主持（argon 額度少，一輪短審）；他「都走正規調查與實作流程」；信標題不加開頭詞。公司 17:00 關機；17:00 前常設 push aos main（只 main、衝突停、不 force）。

### 換版已做（12:15）
- 活樹裝 6a1836288（main HEAD，含 cost-step2、iface→spec、ns-env、meweb）；12:15:14 停、12:15:16 起，保險 session 驗過（~/aos/scratch/reinstall-guard-1222/report.md），已關。ops（#415）、comp-wsl（#416）已寄。home-old 等三份備份他說刪、已刪。
- 已驗：llm-proxy 的 llm readings 上線；peer-setup 用新版重跑（.exec 換小程式、--eca-kernel 留著）；meweb 起在 user 底下、actions off、127.0.0.1:7311（他還沒說看過）。
- 剩：~/aos/mnt 沒重掛（他的殼在裡面 busy）；他離開後 aos-unmount、aos-mount。
- comp-wsl：Windows 排程 aos-autostart 已註冊（#417）；**以後換版前先建 C:\code\aos\autostart\pause、換完刪**（已寫進 dev-env/04，dc5f368e8）。它在做 Windows 跟上 6a1836288。

### 在跑的線（背景 Agent，交件會通知）
- cost-step3-1222：資源框架第 3 步（eca 用量當成本＋修 sec 並排相加的洞）。已轉給它 rf-talk 的裁定當前提，並告知 spec/claim 裁定：cost/claim/ 底下先別加東西、搬家不歸它。
- agent-ops-1222：做到第 7 步（aos-watch、aos-fork 已交 0a636c1cd 等），整套測試跑完就交。
- test-reg-1222：登記 blueprint-cli、blueprint-tree 進 test/run；fit 也跑 decl/ 底下的可執行檢查（cost 規範）。
- spec-words-1222：decl-base-1220:35 列的規範字句逐條查修；aos-private tg 假測試去掉 DONE/NEEDS-USER 開頭詞（私庫 commit 不 push）。
- win-eca-1222：他 13:2x「派一個正規調查流程(不用sol，直接sonnet)，去幫我想想windows上如何用eca」＋「如何讓eca在windows實現」：重點是 Windows 原生做 eca（ConPTY 代 tmux 等），只調查規劃，fable、astra 各一輪、argon 短審。
- rf-talk（alt 底下的 eca，claude opus high；他把它換成 fable 過）：13:10 他叫 clear 過；他現在去跟它談，已寄 #424 讓它讀 rf-talk-1222 與 rf-plan-1222 接上。

### 今天下午定的
- rf-plan-1222（edc81f430、433f90ac5）：rf-talk 談話的十步計畫。他裁：第 3 步交了先做 S1～S3（交了就派，照 thinking/2026-12/22/rf-plan-1222/plan.md）；宣稱、關係、風險、判定開新頂層 spec/claim/（fable 的，不是推薦；S4 第一件把 cost/claim/ 搬過去、不留舊路徑）；新名字照清單。
- wca 沙盒第二段：ops 回（b）現在不用，有公司工作才用。
- aos-private fe1fa90 已 push（他說）。

### 今天交的（aos 未 push）
6a1836288 cost-step2、dc5f368e8 換版筆記、cd8f59d2b handbook --once、452852787 新人第 10 站複查（K23、K24 消）、af9b298c6 手冊新人兩困惑、rf-talk 四筆、rf-plan 兩筆、agent-ops 第 2～7a 步多筆；上午的見 git log（iface→spec cf850ca3a、aos-top 414ce0c6f、ns-env、cost-step1、meweb 9e40633dc 等）。spec-zh 已 sync（剩 proc/kernel exec、readme、rename 三頁等 agent-ops 交了再 sync 一次）。

### 收工前（17:00 前）
- 各線收件；wf/tools/repo-check；寫 HANDOFF；thinking/quotes/aos-濃縮版原話/README.md 接百字總結；push aos main。
- 家機今晚：重起 chores-home、重做 butler 提示、重起 sol～sol3；家機換版之後再說。

