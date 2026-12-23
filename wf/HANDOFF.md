# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-23 11:00（公司，上午）——alt（窗口）

寫的人：公司 alt。回覆繁中，白話、短，先講結論；**他要選項用選項框問（「跳選項給我」），一框一題**。每一步的細節、各線的 agent 代號在 `~/aos/scratch/alt-1223/state.md`，compact 後先讀它。

### 他今天定的規矩
- 今天不用 sol；opus 帶隊、sonnet 做事；fable 只走子 agent。「能多派就多派」「可以多花額度，反正12/25前會重置」「重點是你這邊」。
- 重活交 duet（任務書寫正規流程、模型、思考程度）；duet 那邊派不出 sonnet，他准用大模型。
- 「cpu/mem管理一下」：吃 CPU 的一律走 `~/aos/scratch/alt-1223/heavy <指令>`（兩個位子、空的 stdin、單件 900 秒上限）；規則在同夾 `load-rules.md`；全套測試不在這台跑。
- 「以後都不要寫死，就用預設」（conventions/01）。
- push：09:55 他說「現在推」推到 15e5d2e8e；之後約 40 筆沒推，要他說。

### 活樹（公司 WSL）
- 安裝仍是 **1b5ec4bac**；今天交的程式都還沒裝。樹根：guanyu、llms、peer、repo-aos、user。
- **peer/comp-duet 架好了**（10:12，用審過的 repo 版 peer-setup）：`~/aos/peer/comp-duet`，hub `~/aos/peer/.hub/comp-duet.git`（本機），帳號 `~/.claude`（他定），回報給 ops，每 10 分；ops 還要做橋接才通。沒進看門狗名單。
- 看門狗在跑（`~/aos/watch`）；兩個港口原始碼夾的 eca-kernel 路徑已改新位置。`~/aos/mnt` 還沒重掛。
- attention：他裁先不換中文標準；我每在畫面上問他一題就 `attention record ask` 記一筆（讀數 12-30 看，讀法在 `~/aos/scratch/live-steps-1223/runbook.md` 第 5 節）。

### 今天交完的（都沒裝）
- csv-trial 95d48aac6：`thinking/2026-12/23/csv-trial-1223/csv-trial` 他可自己跑（luna，約 48 次呼叫）；留著的版本在 `~/aos/scratch/csv-trial-1223/results/`，清暫存別掃到。
- tree-tools 138b8f9c4、f32431b0e、5a035ffea：`wf/tools/aos-refs`、`aos-mv`，說明 `wf/workflows/dev-env/09-整理活樹.md`。
- leftovers 992f6437b、ce317a3af；他「六題都甲」→ rulings 0f2eab6e0、0c1b72844、a9d7bbd83、d2e432492；code-tails 5fa27b9ef、e05713286、78a495e29（看門狗、aos-top WATCH 欄、正常停不被拉起）。
- review-1223：30 個問題修了 23 個，第二輪 ad0dd6087、7eb38b974、b578c0dd3；`aos req ""` 與不認得的選項改成拒絕（照慣例定的，已報備）；R25 他選只寄信。
- tails f5551e5f4（dev-env/07-換版、08-看門狗）、blueprint-trial d7873b237、eca-bg 調查 2967f9563；eca-bg-fix 第一段 e08e379af、94476fa01、2f9a5d076 加一筆看門狗提醒。
- 調查結果頁（桌面 `aos-待裁/`）：direction-1223、leftovers-1223、me-hu-1223。

### 還在跑
- eca-bg-fix-1223 第二段（他「三題都甲」：只剩背景工作時答案先交、信照進；fable 設計中）。
- me-fix-1223（me／hu 的錯先修）。**它交了之後要派 me-merge-1223**，照他裁的：只打 me、底下兩套留；修完就合；`hu` 馬上拿掉；加 `me mode`；佇列外擱著的題裝時補進來一次、之後報數。
- tree-links-1223（他裁：連結放樹裡 `<根>/kernel/srv/`、驗過就把 26 隻的 llm 行改成連結；活樹步驟由我照它的 runbook 做；`srv` 這名字他可改）。
- fixed-addr-1223（他：「派正規線去調查這套有沒有搞頭」，我解讀成用固定 mount 或軟連結當位址；三方）。
- duet：全套測試（824846cf6）、sockpath 修正、他在那邊另開的三件（成本盤點、小模型七條補丁、隨手寫編譯器）；我跟它說換版前的全套測試最急，等我推了給 commit。
- comp-wsl：Windows 樹換到 1b5ec4bac、win-eca 畫面那步、之後做 Windows 版免重貼（wca 舊線 1、2、4 他裁收掉）。Windows 的 wca 已連上（#aoswin）。
- ops：comp-duet 的橋接；「wca claude duet」的調查他改交給 ops（痛點是 `~/.claude` 每次用 Gmail／Drive 要他手按同意），資料 `~/aos/scratch/wca-duet-1223/wca-facts.md` 已給它。

### 接下來我該做的
1. 各線交完 → 開一隻新的 opus 冷讀還沒被審的 commit（5a035ffea、rulings 四筆、eca-bg-fix、me-fix、tree-links）。
2. 問他推不推 → 把 commit 寄給 duet 跑全套 → 換版（照 dev-env/07，保險 session；提醒他 `hu` 會消失、開著的畫面要重開）。
3. 換版後：建 srv 連結並改 llm 行（先跟 ops 說）、看 aos-top 的 WATCH 欄、把 comp-duet 與做事的 agent 加進看門狗名單（後者他還沒答）。
4. 收工：repo-check、交接、原話階段總結、duet 夜班。

### 等他的
- direction-1223 七題（還沒用選項框問）。
- 防火牆 8 條：要他在系統管理員 PowerShell 貼那一行（我試過，沒權限）。
- 要不要把 ops、comp-wsl、alt 加進看門狗名單（只提醒）。
- eca-bg-1223、review 的結論他都裁完了；家機收攏等他在家說。
