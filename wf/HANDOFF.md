# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-01 晚 家機（使用者跟 main 談，main-alt 代交）——只討論：全都選配、三層、v1 規範草稿、agent

**授權**：push 公司 16:50、家機 23:00（不變）。今晚使用者 22:5x「好，今天先這樣，你整理一下，我要compact」。子 agent：普通工作 opus、想事情 fable。窗口：今晚使用者跟 main 講（main 中途換 Fable），main-alt 記原話、代交、push。

**今晚做的**（只討論；沒寫程式、沒改 `spec/` 與 `proto9/spec/` 條文）：
- [全都選配與三層架構-1201](../proto8/thinking/2026-12/01/全都選配與三層架構-1201.md)：aos 全都選配、連最核心的也是，沒配的漏給 Linux；執行單位就是 Linux proc；放棄 aos inst 格式；越權靠 Linux 權限；cpu／mem／net 自己準備；**三層：概念（固定）→ 規範（參考）→ 實作（各家）**，aos-daemon 是其中一種現成做法。列了 spec 要改的 16 處（只列沒改）與拆檔三選項。
- [v1規範草稿-1201](../proto8/thinking/2026-12/01/v1規範草稿-1201.md)（main 寫的九條版，全【擬】）：decl 是主觀宣稱，別人驗過記在自己那邊（以 aos index 為前例）；目標場景 `~/aos/procs/bob`、`./say`、看能不能當 kernel、寫一行進控制檔；**agent 後半**：agent＝宣稱能說話的 proc、四樣基本工具、看與停兩樣參考介面、傳訊格式可選宣告（A2A 可參考，先做機械回「收到」的）。
- 網頁 https://claude.ai/artifact/WrSXg5UDTcqnBYQwyEmyYf 第 3 版（使用者 12-02 車上看；原始檔 `~/.aos/scratch/v1-1201/report.html`）。

**使用者回了、還沒開工（等他說做）**：第一個 bob 先用甲——現有 aos agent 補 `.aos/decl`＋一支包住 aos-agent 子指令的小執行檔。記著：使用者「現有的aos agent……頻繁往資料夾寫檔，我其實一直想改很久了」。

**等使用者的**：網頁頁尾第 2～6 題（核心是哪幾句、kernel 看 `decl/kernel` 還是 `.aos/kernel`、控制檔名 `.aos/kernel/ctl` 或 `procs_ctl`、187be1796 那四題、v1 寫進哪）；公司那條留下的【擬】清單、決策審查第 4～10 題、照新方向要重問的；家機要 root 的（pasta、io）、公司要 sudo 的（libfuse3-dev、rofiles-fuse、sshfs、語系）。

**下次開工先做**（公司 12-01 那條排的，照舊）：
1. 派 opus 把程式跟上 proto9/spec：`.aos/interfaces`→`.aos/decl`、入口 `.aos/exec`→`.aos/kernel/exec`（aos-daemon 含入口與測試、pack-1129、aos-boot、pi-pack、kernel-exec、aos-run、pi-sandbox、mini-sandbox；daemon 先新舊名都認一版；單獨 commit）→ fable 審。
2. **家機跑一次 aos-daemon 整套**（公司補的新測試只在 6.6 跑過）。
3. core 位子（線 eca-aos-core-1201）收尾 idle-polling 第 2 刀；工作樹的 proto8/cpp/aos-idle 等檔是它的，別動。
4. 記著：`~/.aos` 照頂層第 1 條會變成「家目錄的描述」，實作時要搬；commit-request 沒有「開新月份」的 op。

公司那條（proto9 補驗、頂層 spec/ 與 proto9/spec/ 開張）的細節看 git 歷史 2527ad4ca 與 eca-aos 筆記〈2026-12-01〉。
