# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-06 上午（家機，main-alt，`.claude-alt` 帳號，Fable 5.2）——使用者寫了「aos 核心規範 v0.1」，照它重想並做完五刀（規範、iface-check、入口改名、資料夾示範組、規則 3）

**狀態**：使用者在家機終端機前。今天的 commit 都在本地沒推，照常 23:00 一起推。沒有子 agent 在跑。活樹（`~/aos-home`）沒起、沒碰。

**session 內授權**：開場「早安，請先通讀wf/規矩看看狀況。」；「先這樣，派fable去幫我按照這份最新規範重新思考。舊的這些如果有必要，那就都可以打掉重來」；五刀開工「做，你說的補充讀法深得我心」；「你說的那些都是實作上的抉擇，總之只要符合我這套規範就好」（實作細節的【擬】不用再問他，判準是符合 v0.1）。push 只有 23:00 那次。

**設計與原話**：全在 [照v0.1重想-1206](../proto8/thinking/2026-12/06/照v0.1重想-1206.md)。
- 最高依據是他親手寫的 `proto9/user-advice/20261206-aos核心規範.md`（**他說先不交**，未追蹤；引用抄原文，[spec/iface.md](../proto9/spec/iface.md) §1 已逐字收）。
- 已定：規則 3 的 `<result>` 是回覆路徑；有入口的資料夾只跑入口；`.aos/.iface`、`.aos/.exec` 必須是可執行檔，在但不可執行＝介面寫錯；資料夾入口整個從 `.aos/.meta/call` 換成 `.aos/.exec`。
- **他預告、還沒定，不要替他排**：`.meta` 要重新規劃（「若有A/.meta，且他不是資料夾，那必須優先讀他，.meta會描述一些東西，包括他的.exec,.iface等的mapping」）；「反正.aos,.aos/.meta,.aosmeta這些有的沒的，之後我還得定規範」。實作已把「找入口」各收在一處（`iface-check` 的 `entry()`、`aos-call` 的 `entry()`、`agent`／`agent-client`／`fsm-agent` 的 `TAIL`）。

**做完的**（都只動 `proto9/`）：規範 `b3e48e72e`；`proto9/py/iface-check`（263 行，規則 1～5，測試 101 項）`71e5faf62`、`671688ceb`、`e9497d2781`；入口改名 `3f505fca6`、`0b2f9f271`、`d5c542623`；示範組 `proto9/experiments/iface-dir-1206/`（73 項）`f7e8f81dd`；README `488c9cf45`。

**還開著**：
- 頂層把「帶入口的子資料夾本身仍要在、是資料夾」照 v0.1 規則 5 原文改了，告訴過他「意思不同就說」，他還沒回。
- 試玩教學頁：源檔 `proto9/docs/pages/try-1205/try.html` 兩處舊入口名已改，線上那份與桌面那份沒更新，要不要重傳沒問。
- `proto9/spec/README.md`（頂層規範）：第 1 條「對 .json 循址也行」、第 2 條順序、講 `.aos/decl/` 的幾條都跟 v0.1 或 12-04 對不上，沒動；清之前問他。
- 示範組裡佔位用的 `.aos/README` 檔名是隨手取的，等他定 `.aos` 規範。
- 承前：試玩組 try-1205 等他玩完回饋；新 fsm agent 要不要取代 `proto9/py/agent`；12-05 的五個小【擬】；`ctl_split` 的 O_APPEND 測試偶爾失敗；家機 `~/.aos/scratch` 26 GB（清之前再確認）；請公司做的五項照舊（見 `17b5e67b9` 的 HANDOFF）。
