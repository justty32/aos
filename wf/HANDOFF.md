# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 與收工](workflows/common/user.md#compact-與收工)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-22 17:05（公司，收工）——alt（窗口）

寫的人：公司 alt。回覆繁中，白話、短，先講結論，選項框一框一題。規矩照舊：sol 代替 sonnet、opus 只指揮審 diff（sol 的系統提示 12-22 改成「照任務書做」，comp-wsl 也改了 fsm-sol 原始檔）；設計題 fable、astra、argon（argon 一輪短審）；「都走正規調查與實作流程」。全套測試一次只跑一條：`flock ~/aos/scratch/fulltest.lock`（他 12-22 選）。Duet 傳進畫面的話開頭「duet:」、不算授權。

### 明早先做
- **換版**：活樹還是 6a1836288；今天交的都要換版才生效（aos-watch 要的 kernel 停止事實與 round:、aos-fork 含 eca 7b、eca-kernel readings、孤兒 proc 1～4 步、ecascreen 縫、agy 插話、claim 搬家）。前置：建 Windows pause 檔；**保險 session 先 `systemd-run --user --scope` 包一層**（今天活樹落進 alt 的 eca 名額 4 的 cgroup，見 dev-env/04）。換完重起 eca-kernel（挑沒名額被拿著時）、驗 `eca-kernel readings` 退 2。
- **看門狗上線**：照 thinking/2026-12/22/watch-live-prep-1222/plan.md；他裁 D1 試跑沒問題直接 --act、D2 新開 ~/aos/watch/、D3 user 要自動重起、D4 六個服務。
- ~/aos/mnt 還沒重掛（他的殼在裡面）。
- fit 的 29 個 cost 不過已修（fit-cost-1222 85fc67eb8：kinds-cost.tsv 補概念列、tree-cost.sh 加 money stat 物件；fit 2500/0）。

### 今天交的（16:30 前；aos 下午 push 過一次，收工再推）
- agent-ops 7b 5389f2189（eca 也能 fork，要 --recap）；cost-step3 c7e7bcf6b（eca.scope/v1、eca.load/v1、`readings`；sec 改成工時相加）；rf S1～S3 e0d29dcd6（base/form、base/ref、cost/concept）；rf S4 5ff92595b、7f7601cb0（spec/claim/ 頂層＋function、relation、risk、write；他准 traits.idempotent、write_mode）。
- eca 縫 442ff64da、1643da964（只有 ecascreen.py 叫 tmux）；agy 中途插話 7321881d3（agy 1.6.0 第二個 session/prompt 會併進同一輪）。
- 孤兒 proc：調查 35d18e5a3；實作 a26ae93c4、fd9b74225、35326eee3、b37b5ecdb（他裁：認回來記 running、rm --kill 拒絕並列出、Windows 照舊寫平台差異）；剩邊緣測試、看門狗對「認回後自己結束」不重起、第 5 步 cgroup。
- test-flake 0ae585a8c（fit 逾時格單獨重跑一次、印 SLOW）；它留三點給他（要不要第二次重跑、不放寬時限、兩支重的 agent 檢查要變便宜），還沒問。
- 小尾巴 e73cc3b6b、59ad45c5a、dc11ab222；規範字句 034c45fb7（aos-private tg c443b05 沒 push）；測試登記 4564d2829、92ac74d41；K2 README 草稿 f13de0a75（他裁等公開 repo 開了再用）；看門狗準備 ed4c1c25f。
- tails3-1222（中文規範 sync、ref.md 加「新定義」兩條、孤兒邊緣測試）16:45 交，沒做完的看它 README。

### Windows（comp-wsl；aos-comp-wsl 17:02 他准推到 6df6168，aos-private 推到 c443b05）
- comp-wsl 明早（#473）：開機後第一次登入就是 Windows 自動開機的真測試（看 autostart\log.txt、兩棵樹與 llm-fwd、winhand 回來沒）；Windows 樹從 35d18e5a3 換到 main 等他說（先建 pause）；winhand 的 D9 唯讀路徑等 ops 說 D9 結束再收。
- Windows 活樹已換 6a1836288；helpers 沙盒子 kernel 上線；llm-fwd 是 Windows root 的 proc（4001→4000）；winhand（PowerShell＋Playwright 1.66.1 用現成 Chrome、sonnet）上線，給 ops 跑 vflow D9。他准：密碼不搬，winhand 提示禁碰；pip 裝 playwright。
- win-eca：無畫面版做好（全開權限，他裁）、Store pwsh 取消時殘留當已知；**等畫面那步（pywinpty holder）做完才上活樹**；Windows Claude Code 已准升級。第二次換版 35d18e5a3 在測。
- aos-autostart 10 分鐘那個觸發等下次登入（他裁）。

### 其他
- **Duet 夜班**（他 16:5x：關機時它照跑、一天 75 美元、「是我們自己的帳號，所以可以隨意用」，要善用）：已寄 #468（~/aos/scratch/alt-1222/duet-night.md）四件：乾淨機器跑全套測試、新人從零裝起（含藍圖）、審今天的 commit、繼承放哪的第二意見；長的放 aos-hub duet/reports/2026-12-22/、短的寄信；不推 justty32/aos。明早先收它的信。以後收工前照這樣排夜班。
- **fable 的 fsm 已拿掉**（16:58 他說，kernel rm --kill；走 claude API 燒了 137 美元）；以後要 fable 就開 eca 或用 Task 子 agent（model fable），設計三方改成 fable（eca/Task）、astra、argon。
- Duet 的 Claude API 金鑰：他要我放進 aos-hub `secret/duet/anthropic-api-key`（6326e0c，七天到期約 12-29），已寄 #470 告訴 Duet 路徑。
- Duet：港口 ~/aos/peer/duet 已架（peer-duet，每 30 分）；ops 用的是 ~/.claude 那個 Duet，港口接的是 ~/.claude-alt 的。
- rf-talk：同時、收拾、出錯、流程、新定義都談完（筆記 17449180b、0b3a98f4d）；「繼承只能加、收緊」還沒地方放（跟介面版號一起規劃）。
- 東元合約先放著（要 Gmail 登入）。
- 家機今晚：重起 chores-home、重做 butler 提示、重起 sol～sol3。
