# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-04 早（公司，eca-aos）——物件與元表：使用者八段想法、fable 架構與調查、腦力激盪頁；使用者去忙公司的事

**session 內授權**：
- 早上「整理一下，然後git pull」：遠端沒新 commit。kb／templates 兩份筆記整合交了（`7772f1ebc`），repo 根的 `ls` 刪了（使用者「ls檔刪掉」）。
- 使用者（逐字）：「很好，我要先忙公司的事情，這些我會慢慢看。你有啥事就先做吧」。push 照舊 16:50（16:45～17:00 不交件）。

**正在討論的設計（全在 `proto8/thinking/2026-12/04/`）**
- 原話：[aos底下與元表-1204](../proto8/thinking/2026-12/04/aos底下與元表-1204.md) 第 1～8 段。要點：物件分純 aos（成員直接在物件上，`X/procs_ctl`）與普通資料夾＋`.aos` 偏移（類比 C++ vtable，「他們是數字，我們是文字」）；物件＝Lua table、`.aos`＝元表、`.aos/.meta`＝Lua 元表行為；循址→樹→基礎操作→介面→宣稱與信任（這些沒 aos 也能用）｜aos proc（ctl/state）、aos kernel（namespace 最重要）、agent（pseudo code 暴露給 aoslua 的介面）；aos＝akatosh 操作系統；read/write/exec↔get/set/call（第 6 段）。
- **已定**：第 5 段「.aos/decl就當成meta宣告檔，細節後續再設計」；第 7 段「1,2,3按照推薦」（查找先 `X/.aos/<介面>`、再 `X/m`、最後 `.meta/index`；純 aos 物件擺 `.aos/agent` 允許不要求；`ctl`／`state` 歸 aos proc）＋舊的「`.aos/decl/xxx` 在＝宣稱有」丟棄、decl 改格式（或許普通 json）；第 8 段「過去的東西應該會整個重寫」（相容不是限制）。
- fable 產出（抄進 thinking）：[物件與元表架構-1204](../proto8/thinking/2026-12/04/物件與元表架構-1204.md)、[物件與元表待定-1204](../proto8/thinking/2026-12/04/物件與元表待定-1204.md)（頂端有已裁引用框）、[對照1203-1204](../proto8/thinking/2026-12/04/對照1203-1204.md)、[外面怎麼做-1204](../proto8/thinking/2026-12/04/外面怎麼做-1204.md)、[三介面方向-1204](../proto8/thinking/2026-12/04/三介面方向-1204.md)（調查那隻沒看到今天的裁定；它的「Lua 式查找」已被題 1 甲定掉）。
- 腦力激盪頁 https://claude.ai/artifact/Fdju6cypoXPkJM5srhHGaY （「aos 物件與元表」，源檔 `proto9/docs/pages/ideas-1204/`；發佈用 tmux `alt-ideas`，env -i、`CLAUDE_CONFIG_DIR=~/.claude-alt`，cwd `~/.aos/scratch/ideas-1204/html/`）。
- **還開著（等使用者，他說會慢慢看）**：題 5（三個操作與 11-26 八個並存，推薦兩邊都留）、題 4 後半（有沒有以找得到為準【擬】）、調查題 A（namespace 升 kernel 必須？fable 傾向不升）、調查題 B（宣告檔寫法：一份 JSON／LuaLS 式／一成員一檔，沒推薦）、小【擬】1～11。

**仍開著（照舊，見 git 歷史 12-03 那條）**
- 第十一輪剩的（sock 收的人先開口、hook 沒 AOS_SELF、e2e／perf／real 沒跑、架構.md／TESTS-MAP）——使用者第 8 段說過去的會整個重寫，先不追。
- 改名 7 條【擬】；core 的兩題；家機要跑的幾套；12-01 thinking 的 16 處 spec 改動；`proto8/kernels/README.md:12` 的舊名。
- 信箱沒有欠的信。
