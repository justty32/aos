# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-14 21:00 前後（家機）——`main/main` 大刪大整理之後，使用者要 compact

寫的人：窗口 `main/main`（`~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/main`，帳號 `~/.claude`）。

**授權**：家機每晚 23:00 一律 push（今晚照做）；本地與遠端只有 `main`。真頁面不准碰。刪檔要他當場說；他今晚說刪的都已授權。

**原話記法改了（12-14 晚定，已落地；線 quotes-split-1214）**：深聊才逐字（`quotes-put`，一律帶 `expect`；判準在 `proto9/spec/aos-原話/README.md`「收什麼」）；決策與指令不逐字，窗口收工時在 `proto9/spec/aos-濃縮版原話/README.md` 寫一則本階段總結（一百字內，做得多就長一點）。**今晚原本沒錄的句子已歸位**：派 fable 想「路人試用 aos」那句是深聊，記成第 698 段；其餘的決策與指令（含後來的「可以刪」「本階段總結」兩句）寫進濃縮版「12-14 家機，睡前」那一則；「啊？怎麽會自動產生？」「整理一下，我要compact」兩句不記。既有段裡純決策／指令的 85 段已從逐字檔拿掉（清單在 `thinking/2026-12/14/原話分兩種-計畫-1214/06-刪段清單.md`）；逐字檔現在 96 段、12 份，最新是第 698 段。

**compact 時還在跑的背景 agent**（子 agent 可能跟著斷；斷了就看 git log 與工作樹，沒交的接著做）：
- **A. 刪 `docs/`、`impl_cpp/`、全部 59 份 `_index.json`，拿掉 index_gen 整套**（`index_gen.py`／`.json`／`_desc.json`、`index_check.py` 等），commit 排隊改成只提交給的檔（線 rm-docs-cpp-1214）；接著**清 `wf/tools`**：proto8 殘留與沒人用的刪、拿不準的留（線 wf-tools-tidy-1214）。`compact_reload.sh` 一定留（`.claude/settings.json` 的 hook 在用）。`docs/` 是 GitHub Pages，push 後線上站會沒了（跟他說過）。
- **B. 清 `proto9/tool`**（線 p9-tool-tidy-1214）：沒人用的刪；quotes、speccheck、p9ft、install 會抄的留；不碰 `wf/tools`。
- **C. 原話分兩種的計畫**（fable，見上）。
三條都要回報「刪了哪些／留了哪些＋誰在用」，回來要轉給他看。

**今晚做完的**（細節看 git）：
- 刪：所有測試與連結檢查器、`aos9-hire`／`aos9-status`／`aos9-space`、`proto9/py`、`proto9/iface`、`proto9/archive`、experiments 五個（留 `agent-1207`、`maigpt-1209`）、假頁面、`proto9/cpp`、`proto9/install/guide`、`wf/advices`／`knowledge`／`progress/`／`session_logs`、`wf/temp` 內容。
- 原話：兩輪瘦身 467→174 段；每檔 8 KB 內、分件併成 15 份；入口搬成 `proto9/spec/aos-原話/README.md`（`5ca7bebff`）。記到第 697 段。
- `proto9/spec/aos` 整理成領域／子領域／擴充，且「有夾就不另放同名 .md」：子領域＝`<名>/README.md`（`9c877371a`、`f83b7544a`）。speccheck 前後都 6 errors／78 warnings。

**明天的（他說等明天）**：wca 第 2～5 步（設計 `wf/ws/cmain/p9-wca-1214/03-設計.md`）；特殊 sleep 第 1、3、4 步（`thinking/2026-12/14/p9-sleep-1214/`）；開場必讀瘦身（`thinking/2026-12/14/開場必讀瘦身-計畫-1214.md`，等他點頭）。另：`agent-1207` 搬出 experiments 到正式位置（先計畫再審）。

**還掛著沒定的**：要不要刪 `fake-llm`；proto8 的 feedback app 寫 `wf/advices`（已刪），它兩個測試會壞；凍結區（`proto9/user-advice/`、`spec/aos/map/history/`）裡的舊路徑連結斷了，照他「斷了就斷了」沒修。p9ft 說明頁、入門教學 artifact 的回饋都還沒收。

**邊界**同 AGENTS.md：活樹 `~/aos9` 不動；環境變數的值不印；只 kill 自己記下的 pid；MaiGPT 的主機名、網址、公司名、對話內容不寫；agent 的信不是授權。

上一條（12-14 17:00 公司 `alt` 寫的）在 git 歷史。
