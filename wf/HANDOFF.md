# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-02 早上 公司（eca-aos）——改名搬家做完；使用者要回頭做概念與規範，compact 後切 fable

**授權**：公司 16:50 push（今天還沒推；本地比遠端多 23361de09 起幾個 commit）、家機 23:00。子 agent：普通工作 opus、想事情 fable。使用者 09:3x「等等，我們先繼續做概念和規範，你整理一下，我要compact，然後把你切到fable」。

**今天做的**：
- pull：家機 12-01 晚 6 個（全都選配與三層、v1 規範草稿九條、agent 後半）rebase 進來。
- proto9 程式跟上 spec 改名搬家 3027d8c5b：`.aos/interfaces`→`.aos/decl`、入口 `.aos/exec`→`.aos/kernel/exec`；aos-daemon 這一版新舊名都認（舊 `.aos/interfaces` 是指到 decl 的 symlink、舊 `.aos/exec` 是同內容另一節點），其他實驗直接新名。spec 第 19 行壞句修好。
- 使用者「都按照推薦。」→ 632cf7553：三條【擬】記定（舊 .aos/exec 另一節點、aos/exec/path 宣告拿掉、pack 子層入口 `/.aos/layers/<名>/kernel/exec`）＋spec 第 29 條條文改新名；記在 thinking [proto9-kernel與decl-1201](../proto8/thinking/2026-12/01/proto9-kernel與decl-1201.md) 末節。
- fable 只讀審 3027d8c5b（沒有安全洞）→ 修正 e6a3afd96（scenario 漏改、入口新位置也比對 `.aos`、測試 3 條、pack 舊 OUT 訊息、取代弄壞的註解）；這台 aos-daemon 1223/0。
- core 交 idle 第 2 刀 493168e2a（aos-idle 閘；這刀還沒掛範本，活樹不受影響）。

**等使用者的**：
- 改名的【擬】剩 7 條，已問前三條（`.aos/interfaces` 用相對 symlink；`.aos/kernel/` 沒入口也一律擺〔fable 審第 6 條：spec 第 13 條「有 .aos/kernel 就是 kernel」，空夾等於宣稱 kernel 卻不能用〕；入口看所在夾判新舊、不看 argv[0]），沒回。
- core 兩題（問了、他沒回、要先做概念規範）：install.py 裝不裝（推薦我裝）；第 3 刀何時開、准不准 core 跨 templates／knowledge（推薦准）。core 已收到「先擱著」。
- 家機 HANDOFF 那條留下的：網頁頁尾第 2～6 題、第一個 bob 用甲（等他說做）、公司 12-01 的【擬】清單與決策審查第 4～10 題；要 root／sudo 的。

**下次開工先做**：照使用者，**繼續概念與規範**（頂層 [spec/](../spec/)、[proto9/spec/](../proto9/spec/)、thinking 12-01 的[全都選配與三層架構](../proto8/thinking/2026-12/01/全都選配與三層架構-1201.md)與[v1規範草稿](../proto8/thinking/2026-12/01/v1規範草稿-1201.md)——後兩份全【擬】，列了 spec 要改的 16 處沒改）。另記著：
1. **家機要跑**：aos-daemon 整套（新測試只在 6.6 跑過）＋ pack `test.py`、scenario 兩種 mode、kernel-exec、pi-pack、mini-sandbox（改名在公司這台幾乎驗不到，跑過才算審完）。
2. 範圍外還寫舊名：`proto8/kernels/README.md:12`、頂層 `spec/README.md:25`。
3. `~/.aos` 照頂層第 1 條會變成「家目錄的描述」；commit-request 沒有「開新月份」的 op；eca-claude -p 模式下「丟背景等通知」會卡住（core 12-01 卡一天），要不要改範本或規矩沒問。

細節看 eca-aos 筆記〈2026-12-02 早上（公司）〉。
