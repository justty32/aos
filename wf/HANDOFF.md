# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-19 下午（家機）——main（窗口）第二次 compact 前（他出門到晚上，用 remote control）

寫的人：家機的 main。回覆繁中，白話、短。**他今天火氣大**：有前例可循的題（C、Unix、plan9）自己照慣例定，不拿去問；舉例站在「宣告＋程式＋規範三位一體」那一層，不拿程式逐函數的例子（dup/dup2 被罵）。規矩已寫進 user.md。

### 授權與額度
- 不用省額度；我額度用完由 fsm `repo-aos/opus` 接手。
- 他准：起 Claude Code 的 eca 可用另一帳號 `~/.claude-alt`（`kernel exec … --env CLAUDE_CONFIG_DIR=/home/lorkhan/.claude-alt`），寫進 user.md。
- 順序，一件做完才開下一件：① eca 覆寫（在跑）→ ② 插話 haiku 實測（用 ~/.claude-alt 起 eca）→ ③ tooldef 規範那句改成 X tooldef 優先 → ④ fable 規劃 eca-kernel。telegram 專線並行。
- 不換版、不 push（家機 23:00 例行照舊）。litellm 歸 llm-proxy，我們不碰。

### 在跑的背景 agent（完成時通知窗口）
1. **eca-override-1219**：fable 指揮官先回了一次「等五個 opus 工人」就停了（工人 p1a、p1b、p1c、b1、b2 還在跑，通知會到窗口）。工人都回報後，要用 SendMessage 叫醒 fable 指揮官接著整合、送審、交件。
2. **tg-line-1219**（fable 指揮，工人 A 橋、B 工具與 mailcopy、C 管家與設定）：交回上活樹的步驟後窗口照做（建 user、起管家、起 tg serve、他按 Start、`tg setup`）。細節見上一版交接（git show c2aa7d543:wf/HANDOFF.md）。
3. **think-1219 第三輪簡報**（opus 帶 sonnet 收 thinking/、spec、程式裡的 .decl、相關進度）→ 寫 `thinking/2026-12/19/think-1219/brief-3.md` 並 commit。已補兩次更正給它：別問有慣例答案的題；改意思＝整份介面換名字／新版號，站在三位一體那層。**收到後窗口寄信給 fable、astra**（`repo-aos/fable`、`repo-aos/astra`）請讀 brief-3 與 README 裁決想第三輪，寫 `<名>-3.md`、回信 DONE；收到再 commit、更新 README、跟他講要點。

### 這段做完的（都 commit 了）
- argon-old 已 `kernel rm --kill`。
- fable、astra 第二輪收進 think-1219（9062860f5）。
- 他對 .decl 的裁決記在 think-1219 README 末節，進度 decl-as-header 改成已裁、待排下一步：$lua 第一版不做；基礎操作仍是 plan9 那幾個、不加 walk；json 裡一段當介面看宣稱支不支援；include 像 C、include 了就算宣稱；沒做到用的人自擔風險；portable 只標記（另可標「用某支 exec 搬」），特殊物件各自宣稱；改意思＝整份介面換名字（新版號）；.iface 全退，比佈局當一種實作留著借。

### 等他的
- 兩條 fable 線取的新名字；llm-iface-3 能否結；agy 測試對話要不要刪；公司機還要跑 llm-setup。
