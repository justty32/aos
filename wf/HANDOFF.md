# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-01 公司（eca-aos，Opus 5.5）——proto9 補驗修好、頂層 spec/ 與 proto9/spec/ 開張

**授權**：push 在公司 16:50（下班前），家機 23:00（12-01「在公司這邊，是下午五點下班前push。回到家後才是23:00」，已寫進 user/01、user.md）；早上「同步好狀況、準備好html後，就都先按照推薦做」。子 agent：普通工作 opus、想事情 fable。

**今天做的**（細節 eca-aos 筆記〈2026-12-01〉）：
- 公司 WSL（6.6、Landlock ABI 3）補驗 proto9，修了 daemon 兩個真毛病（overlay 退路、入口訊號卡 pending）、aos-boot／pi-pack 的 lib64 與 node 路徑；aos/ctl 宣告改形狀（決策審查第 3 題【擬】）；fable 審兩輪沒有高。這台 daemon 整套 1212/0。**家機下次要跑一次 aos-daemon 整套**（新測試只在 6.6 跑過）。
- 使用者想法串：不要 inst 格式 → 共存 → aos-run／aos-exec 先放著、根基是一般 `#!` 腳本與執行檔（[不要inst格式-1201](../proto8/thinking/2026-12/01/不要inst格式-1201.md)）。
- 作業系統本質頁（artifact https://claude.ai/artifact/9mW41K8oT5kjXNtfKT37ug ，tmux `alt-os` 的 alt claude 發的，還開著）→ 使用者：aos 獨特在「自由」；**頂層 `spec/`**：概念「以 unix 路徑為核心」、總原則「規範沒寫的，就是允許」、第 1 條「`X/.aos` 是 X 的 aos 屬性描述（手段不限）」（[以unix路徑為核心-1201](../proto8/thinking/2026-12/01/以unix路徑為核心-1201.md)）。
- **`proto9/spec/`**（proto9 自己的概念 7 條＋規範 40 條，開發中斟酌擢升到頂層）；下午定：kernel＝有 `.aos/kernel`、入口 `.aos/kernel/exec`、可選 `.aos/kernel/decl/cmd`；`.aos/interfaces` 改名 `.aos/decl`、宣告可選；`.aos/exec` 不再定義；Inferno 不試、借 v9fs（[proto9-kernel與decl-1201](../proto8/thinking/2026-12/01/proto9-kernel與decl-1201.md)）。

**下次開工先做**：
1. 派 opus 把程式跟上 proto9/spec：`.aos/interfaces`→`.aos/decl`、入口 `.aos/exec`→`.aos/kernel/exec`（aos-daemon 含入口與測試、pack-1129、aos-boot、pi-pack、kernel-exec、aos-run、pi-sandbox、mini-sandbox；daemon 先新舊名都認一版；單獨 commit）→ fable 審。
2. core 位子（線 eca-aos-core-1201）收尾 idle-polling 第 2 刀，還沒回信；工作樹的 proto8/cpp/aos-idle 等檔是它的，別動。
3. 等使用者的：【擬】清單、決策審查第 4～10 題、照新方向要重問的；家機要 root 的（pasta、io）、公司要 sudo 的（libfuse3-dev、rofiles-fuse、sshfs、語系）。
4. 記著：`~/.aos` 照頂層第 1 條會變成「家目錄的描述」，實作時要搬；commit-request 沒有「開新月份」的 op。
