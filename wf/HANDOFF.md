# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

## 2026-12-19 12:10（家機）——main（窗口）compact 前（他出門到晚上，用 remote control）

寫的人：家機的 main。回覆繁中，白話、短。他出門，晚上回來；用 remote control 跟我說話，專線通了以後也用 telegram。

### 授權與額度
- 他說「這邊就不用省額度了，直接用完沒關係」（晚上回來就重置）。我的額度用完時由 fsm `repo-aos/opus` 接手（走 llm-proxy 的 anthropic-opus，API key，不吃訂閱）。
- 他同意的順序，一件做完才開下一件（「一件一件做」）：① eca 覆寫（在跑）→ ② 插話 haiku 實測 → ③ tooldef 規範那句改成 X tooldef 優先 → ④ fable 規劃 eca-kernel。telegram 專線是他另外要的，並行（「現在並行做」）。
- 不換版、不 push（例行推送照舊：家機 23:00）。litellm 歸 llm-proxy 管，我們不起不停不改（user.md）。

### 在跑的背景 agent（完成時會通知窗口）
1. **eca-override-1219**（fable 指揮、opus 動手、獨立審）：修 STATUS 裡 astra #251、#252 的五項必改＋agy 一項 → 審 → 交；再做縮小版 B 段（所有 eca 拒絕 history rm/set/summarize、match 整套拿掉、Esc 跟 ctl cancel 一樣丟掉、Interrupt 發 eca_stop）→ 審 → 交；更新進度 eca-override、STATUS 末尾補一節。
2. **tg-line-1219**（fable 指揮）：找回 efb539457 刪掉的 proto9/tool/tg，加專線；交上活樹的步驟給窗口跑。他陸續定的（都已轉給它）：管家＝fsm、走 llm-proxy 的 Claude opus（effort high、compact 250K），源夾放 ~/repo/aos-private/；cwd＝管家自己的根，做不到就用 ~/aos/user/（他准建）；工具全配＋新寫一支 `shell`（放 tool/base）；橋的指令不經模型：`/connect <名>`、`/over`（他改的，有斜線）、`/list [mnt 底下的路徑]`、`/help`，「還會再加幾個」。token 在 ~/.config/aos/tg.env（0600，getMe 驗過：@juliaasdsdfas_bot）；隊員不打真的 telegram。上活樹由窗口：建 user、起管家、起 tg serve、他在 telegram 按 Start、`tg setup` 記 chat。
3. **think-1219 第二輪**：fable（repo-aos/fable）、astra 照 `thinking/2026-12/19/think-1219/he-1219.md`（他對第一輪的原話）再想，寫 `<名>-2.md`、回信 DONE。收到後 commit、更新那夾 README，跟他講要點。

### 今天做完的（都 commit 了）
- B 段複審（所有 eca 拒改歷史；Esc 改成丟掉）→ STATUS。
- 家機 llm-proxy 換成一個物件（agent＋llm），舊源夾刪、提示放 ~/repo/aos-private/llm-proxy/prompt.md 並 system set，haiku 真打通；fsm-claude、astra 改打它、timeout 600。
- install-sync 甲乙（「等換版：」＋wf/tools/waiting-reinstall；install 的 tool_installed／tool_not_installed，漏歸類回 3）；丙寫進 user.md；八條過時進度改成現況；iface-rewrite 刪、規範拿掉 iface-check（a95552826）。
- argon 回空白的原因：ecaagy 拒 agy 自己的工具 → 他選放行（d90f4b85c，等換版）；argon 那份想法從 agy 對話庫救回。
- agy slash 指令實測（thinking/2026-12/19/agy-slash-1219.md）：/compact 摘要在 brain/<sid>/…/transcript.jsonl 的 CHECKPOINT；自動 compact 只能用 AGY_CLI_AUTO_COMPACT_OVERRIDE。argon 照他選的重起：新 argon 帶 100K，舊的改名 argon-old 停著。
- 自動壓縮：Claude 系列 fsm（fable、fsm-claude、opus）250K，astra 200K，argon 交給 agy 100K。
- 新起的 fsm：fable（anthropic-fable high）、opus（anthropic-opus high），源夾在 aos-private 都 commit 了。

### 等他的
- 兩條 fable 線取的新名字；.decl 那串（fable、astra 第二輪＋argon 六題），他 12-18 說要用 fable 深聊。
- 可以結掉的進度：llm-iface-3（要先對驗收清單）。agy 測試留下的幾個對話要不要刪。
