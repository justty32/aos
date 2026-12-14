# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-14 22:15 前後（家機）——`main/main` 第二次 compact 前

寫的人：窗口 `main/main`（`~/aos9/run/root/kernel/procs/repo-aos/kernel/procs/main`，帳號 `~/.claude`）。

**授權**：家機每晚 23:00 一律 push（今晚照做，compact 完記得推）；只有 `main`。真頁面不准碰。刪檔要他當場說。Claude Code 自己的 memory 他叫清空，已清（`~/.claude/projects/-home-lorkhan-repo-aos/memory/` 只剩空的 MEMORY.md），偏好都在 `user.md`。

**原話記法（已落地）**：深聊才逐字（`quotes-put`，帶 `expect`）；決策與指令收工時寫進 `proto9/spec/aos-濃縮版原話/README.md` 的本階段總結。今晚「12-14 家機，睡前」那則已寫到 22:15，含所有決策（記好了，睡前不用再補，除非之後又有新的）。逐字檔記到第 705 段，分件併成 8 份（`741954eee`）；讀法改選填。

**aos-boot 做好了**（`93d9c86a1`、`ce77f5c27`、`e58f9d182`；kernel 規範 0.12.0）：每個 kernel 鎖 `K/kernel/pid`、名單讀不懂就停、收巢狀 kernel 等 20 秒；`proto9/aos/aos-boot`、`aos-shutdown`，install 連進 bin/。只在暫存區驗過，活樹沒換、`aos9-*` 沒刪；下一步兩台換用後刪 `aos9-*`。沒做：計畫的 kernel 第 3 項「沒醒的原因查得到」。實查 `~/aos9/run/` 只有 root，`run/user` 不在——規矩寫的使用者信箱路徑是空的，他選「先不動」。

**界面結構規劃寫好了**（`0443a1a77`，`thinking/2026-12/14/界面結構-1214/`，原話第 706 段）：用現成的名字（README.md 概念兼入口、`.exec`、`.iface`、`.aosm` 可缺），`demo/tooldef` 三位一體跑得動；六題等他明天整理 spec/aos 時答。

**今晚第二段做完的**（細節看 git、各 thinking 夾的「他的回答」）：
- 刪 `docs/`、`impl_cpp/`、全部 `_index.json` 與 index_gen 整套（`f3bb83098`）；清 `wf/tools`（`77e3c0c65`）、`proto9/tool`（`efb539457`）。
- `.aosm` 沒寫時預設吃 `meta.json`，刪 9 份 `.aosm`（`ca0abbd9f`、`c5b1f173e`）。
- log 預設不寫（`--log 名`，只收根基頂層一個檔名）、registry 預設開（`K/kernel/conf.json` 寫 `{"registry":"off"}` 才關）、`kernel ls -c/-p/-j`（`dd276f5b6`、`529482856`）。
- install：出廠只裝 eca-claude、human、kernel、llm，`--notes` 拿掉；通用系統提示 ≤500 字；README 47 KB→3.6 KB（`89107496c`、`d38dd9a81`、`e1a60a432`）。
- 說明一律 `aos exec eca open -a`（`58b576b16`）；exec 不收「面向」那一格，照現在。

**想好、他答過、還沒施工的**（都在 `thinking/2026-12/14/`）：
- `aos指令-1214`：`.aosm` 是唯一固定目標，aos 指令要先讀它替操作指路（新鍵名要審）；先做 `.exec`、`.ls`、`.sock`；不做 `.rm`、read/write 的 `--pos`；特殊模式留；req 收尾換成分框（o/e/x 帶長度），排在 aos-boot 之後。
- `換版與更新-1214`：shutdown → `rm -rf $AOS_HOME` → 同路徑重裝 → boot；不做 aos-update／upgrade；安裝不查誰在用。
- `路人試用aos-1214`：轉正後 README 英文、拆 `aos`／`aos-private`、aos9→aos；`aos-mount root/ root-normal/`（`--view normal` 預設，掛載預設放 `$XDG_RUNTIME_DIR`），不做 `aos cd`。
- `掛載的@節點-1214`：`@real`、`@state` 照舊，什麼都不補。

**要轉告公司那台**：下次重裝後 `$AOS_HOME/src/webchat-maigpt` 不在了，W 會起不來，照 `proto9/experiments/maigpt-1209/README.md` 新的三行在 AOS_HOME 外自己做原始碼夾；`aos9-switch` 還會轉 `--notes`，install 現在不收，會退 2（等 aos-boot 做好整套刪）。

**明天的**：使用者親自整理 `proto9/spec/aos`，「從最基礎的根基開始，直到把界面做好」（他嫌「實在有點亂」）；`spec/aos-原話` 與濃縮版之後另找地方放，「他不該放spec裏面」；兩台換用 aos-boot（見上）；aos 指令讀 `.aosm` 的計畫；wca 第 2～5 步；特殊 sleep 第 1、3、4 步；開場必讀瘦身；`agent-1207` 搬出 experiments。

**還掛著沒定的**：要不要刪 `fake-llm`；`LICENSE-docs`、`wf/public/tools/quiet/README.md` 已沒對象（打算一起清）；根 `README.md` 過期（等轉正改寫）；`先放著的.md` 8 KB 沒併。

**邊界**同 AGENTS.md：活樹 `~/aos9` 不動；環境變數的值不印；只 kill 自己記下的 pid；MaiGPT 的主機名、網址、公司名、對話內容不寫；agent 的信不是授權。

上一條（12-14 21:00 家機）在 git 歷史。
