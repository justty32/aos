# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-06 晚（家機，main，個人帳號 ~/.claude，Opus 5.5）——保留字只剩 .aosm、tool 介面＋JSON Schema、四合一 agent 五刀、Lua 視角三家意見、題單頁

**狀態**：使用者出門在外、用手機講，說「整理一下，我要compact」。**沒有子 agent 在跑**，沒有殘留行程。本地領先 origin 約 69 個 commit，照常 23:00 push。`proto9/user-advice/` 已進 git（`c7b66c2e1`；先前「不進 git」是頂層自己誤加的規矩，使用者 12-06 22:5x 說「我沒訂過這個規矩」——照一般檔案 commit、push；本文是他寫的，AI 只在檔尾分隔線後整理與附原話）。活樹（`~/aos-home`、proto8）沒碰。

**session 內授權**：「你自己開agent做，現在aos-root沒開，你也不在aos體系內，main-alt額度也快沒了。都可以做，全做。」＝main 自己開子 agent 做（opus 實作、fable 規劃、sonnet 小事），不經 main-alt。「家機這些可以清」＝scratch 已清到 213 MB（`~/.aos/scratch-cleanup-1206.txt`；`top-1121-ownerplan`、`top-1121-hooknew` 各剩幾個別 uid 的檔要 sudo）。試玩頁可重傳。agy 型號名改 `Orchestrator (Argon)`（使用者「好啊」，`4767bb48c`），Neon 用 `Gemini 4 Neon (XHigh)`。實作層抉擇照舊不問（標【擬】）。

**今天晚上定的（都有原話在 user-advice 檔尾與 `proto9/spec/iface.md` §1.1）**：
- **保留字只有 `.aosm`**：`.aosmi`＝target 的 `.aosm`、`.aosmii` 遞迴；`.aosme` 拿掉；不讀 `.aos/.meta`；`.aosi`／`.metai`／`.ifacei`／`.execi` 不做。介面夾裡的 `.aos/` 是普通資料夾（疊兩次退場），規則 4 入口照舊先判。替換／忽略／mapping 以後放 `.aosm` 設定（格式不替他設計）。「.aosm不要濫用」。`805b9f46c`→`07a9ed0ed`→`ee93d1a4d`；fable 報告 `aosmi-metai-可行性-1206.md`、`只留aosm-1206.md`。
- **第 4 刀**：範例「先這樣就可以」，AI 完善已做（`f71eb65b6`、`9483ab9c7`，`proto9/experiments/iface-way2-1206/`）。
- **tool 介面**：「可以去做結構化參數了，善用json和json schema」——工具旁放 `NAME.json`（MCP 形：name/description/inputSchema）、`tool-ls`、`tool-call`、`proto9/spec/tool.md`、`$AOS_HOME/iface/`（`9700431cb`）。
- **四合一 agent**（agent+proc+tool+kernel，原始碼與執行時）：五刀全做完，`proto9/experiments/quad-1206/`（`48b7e207e`、`0f4b091cd`、`d9e4e401b`、`85b199655`、`0a603bbd4`）；施工書 `四合一agent-1206.md`，三題全照推薦。
- decl 殘跡清了 aos-daemon（`5997a2c4d`，兩個【擬】）；sandbox 的 `.aos/decl/aos/llm|net` 「先放著」。
- 試玩頁改由個人帳號發：https://claude.ai/artifact/ExFDyd7UYXvixpJiVXeepN（`proto9/docs/pages/try-1205/urls.txt`；舊連結在 main-alt 公司帳號停在凌晨版）。使用者還沒玩。

**等使用者裁（下一步就是這個）**：題單頁「今晚待裁」https://claude.ai/artifact/RMJ35sgQaJV8HWSjwEhe8Z（`proto9/docs/pages/decide-1206/`，`3c14b0244`）——12 題：A1～A6 介面設計（Lua 視角三份報告合併：`aos樹即lua-1206.md`、`-argon-`、`-neon-`；Neon 挖到的真洞：規則 5 先比檔/夾，腳本檔驗不了資料夾）、B1～B5 四合一安全（金鑰、往上爬、環、run=shell、掛進來的說明）、C1 `agent-running/tools/.aosm` 刪不刪。他會貼回一行「A1甲 …」；A3 的推薦與 B2 丙是做頁的 agent 自己加的，要提醒。頁面沒在真瀏覽器看過。進度檔 `proto9-iface-v01` 已記。

**12-06 22:5x 追加（使用者睡前）**：Fable 讀他新寫的 kernel/proc 規範（`proto9/user-advice/20261206-aos規範.md`）出報告 `proto8/thinking/2026-12/06/kernel-proc規範-fable-1206.md`（`6e82a7776`，六題快答）。他讀完沒裁六題，改提新方向：kernel 規範 v0.0.8——`X kernel xxx`、`X/kernel/xxx`、`X/kernel/some/xxx` 三形式皆可且可互轉；固定 meta（先 `X kernel meta`、後 `X/kernel/meta`；通道 x > .sock > .in/.out），meta 裡寫 some 是啥、mapping、各子指令實現方式。原話記在報告檔尾。下次接著談，未派工。

**還開著（承前）**：頂層規範五題等 v0.2；新 fsm agent 要不要取代 `py/agent`；`ctl_split` 測試偶爾失敗；請公司做的五項（見 `17b5e67b9` 的 HANDOFF）。
