# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-23 14:25（公司，下午）——alt（窗口）

寫的人：公司 alt。回覆繁中、白話、短、先講結論。每一步的細節與各線的代號在 `~/aos/scratch/alt-1223/state.md`（compact 後先讀最後幾段；13:33 之後我記的時刻是估的，偏快約 15 分鐘）；換版要做的檢查在 `~/aos/scratch/alt-1223/swap-checks.md`。

### 他現在要做的事（最重要）
- 14:05 他說：「aos-C這塊，我們直接上手實操。」把兩個 repo 抓下來、引入 `wf/` 規矩（非侵入式）、活樹掛 kernel `navbot` 與 eca opus `main`。compact 前最後一句：「然後我就要用navbot這塊來印證我的aos-C想法，需要你密切關注」。
- **我的工作：密切看著 navbot／main**。他自己去跟 main 講要做什麼。我這邊：定時看 main 的狀態與畫面（`aos req <main> eca peek status`、`eca peek`），aos 本身出毛病（盒子擋到、信寄不出、名額、上限被殺）馬上處理並跟他說；他講到 aos-C 的想法逐字記下（進 state.md，收工進 `thinking/quotes`）。**不替 main 定任務、不插手它的工作、不自己猜 aos-C 該長怎樣**。
- 中午那句仍有效：「aos-C和那個不量化比對，現在的東西都是他媽的垃圾，通通停掉」。舊的 aos-C 設計、compare-noq、tree-text 都不再派、不拿來套；aos-c1-1223 沒交的檔留在工作目錄，不 commit。

### navbot 現況
- 位置 `~/repo/navbot`（他先說 `/mnt/c/code/mine/navbot`，後改：「不要開在/mnt/c啦。把它放回~/repo/navbot」；舊夾他准刪，已刪）。裡面：`NavBot-EG01`（原作者 fuwei007，只讀）、`NavBot-EG01-C-Firmware`（他的）、外層一個只在本機的 git 放規矩（`AGENTS.md`、`CLAUDE.md`、`wf/`、`.claude/settings.json`；d218227）。沒有替 main 寫任何任務。
- 規矩裡的預設：C repo 做完可 commit、push 要他開口；燒錄與讓伺服馬達動要他開口；原作者 repo 只讀。
- 活樹：`~/aos/run/root/kernel/procs/navbot`（kernel，cwd `~/repo/navbot`）底下 `main`（eca-claude，`--env CLAUDE_CONFIG_DIR=/home/guanyu/.claude-alt`，llm 行帶 `--eca-kernel …/srv/eca-kernel --model claude-opus-5-6 --dangerously-skip-permissions`）。
- **關起來了**（他說「藏路徑那塊好了就套上去」）：`navbot/kernel/ns.json`＝`rest: hidden`；唯讀給 claude 執行檔、`/mnt/wsl/resolv.conf`、`~/.gitconfig`、eca 名額的門牌、`~/.claude-alt` 的 settings／plugins／skills、我的信箱三條；可寫 `~/.claude-alt`；`ps: own`；`mem 2G`；`cpu 2`（他定：2GB、200%）。查過：main 在自己的 scope，上限生效。
- 退回：把 `~/aos/scratch/alt-1223/navbot-ns-caps-only.json` 放回（只限量）或刪掉清單檔，再 `kernel kill main`、`kernel start main`。
- 用起來的差別：`eca open` 正常，但它印的 `tmux -L` 從外面接不上（要 `tmux -S <main>/ns/tmp/tmux-1000/<名字> attach`）；第一次開會問信任，預設停在 No；`~/.ssh` 看不到所以不能 push；main 只寄得到我；它碰不到自己的 kernel（之後要它自己長出別的 agent，得另給權限：這跟 aos-C 直接有關，他提了再處理）。
- 還開著的洞：網路；共用 `~/.claude-alt`（他選「乙 先共用」，不再問）；碰得到名額服務的接口。
- 超過 2G：殺最大的行程；若是 CLI 自己被殺，畫面關掉、agent 在背景重跑一輪，再被殺就 idle 留著訊息。
- 紀錄：`thinking/2026-12/23/ns-eca-1223/README.md`（f7e548bb5）、`thinking/2026-12/23/navbot-wf-1223/README.md`（ff7f0b88d）。

### 換版（安裝仍是 1b5ec4bac；候選 453a78ef1）
- duet 全套過了（5870 過，11 項都是它沒有 systemd）；四份冷讀沒有非修不可的。**他定：下班前換**，他要走之前說一聲我才動手。動手前約 10 分鐘先寫信給 ops（forum 可能在忙，要先存檔）與 comp-wsl；先 `touch /mnt/c/code/aos/autostart/pause`。
- 照 `wf/workflows/dev-env/07-換版.md`（已加 src merge 那步）加 swap-checks.md。保險的 scope 名要換新的（`aos-guard-1223` 還住著活樹）。開機後每隻 eca `src diff`、`src merge`（guanyu 底下的 ops 自己做；repo-aos 與 navbot 的我做）；navbot 的 main 是關著起來的，換完要確認它還在盒子裡、上限還在。
- 換版前不交任何 `proto9/`、`wf/tools/` 的改動。Windows 那邊不跟著換。

### 換版後要派（清單在 swap-checks.md 與 state.md）
- duet 小模型補丁第二版（`all-8-v2.patch`，名字 `openai-step` 他准了）。
- llm 沒送出的記法、門牌與搬移的幾個洞、eca 背景工作的幾個洞、attention 的後續。
- 這次試出來的三個小改：只設上限時也要藏 session（`nsbwrap.py:140`）、關著時印 `tmux -S`（`ecascreen.py:23`、`:40`）、`eca/.exec` 要由 kernel 保護（`kernmailguard.py:15`）。
- 上限表做進 aos（duet 的稿第 5 版；讀數要由管理者在輪到時判）。

### 其他狀態
- push：他下班前推一次，duet 要用就先推。現在 origin/main＝1fd9dce6b，本機多 3 筆（文件）。
- qwen4：同事那台的 8080 連得上但馬上斷（3000 的網頁正常），是他那邊服務的事，已跟他說，等同事。
- MaiGPT 腳本免重貼做好了（comp-wsl，真的試過）。
- CSV 試驗有一題在等他自己跑 `./csv-decider show`（`thinking/2026-12/23/csv-decider-1223/`）。
- ops 來信：`guanyu` 底下多一隻 eca `firmware`；forum 又在工作。
- 沒有子 agent 在跑。

### 收工要做
換版、repo-check、重寫交接、原話階段總結（今天 aos-C、navbot 的原話還沒進 `thinking/quotes`）、推三個 repo、duet 夜班。
