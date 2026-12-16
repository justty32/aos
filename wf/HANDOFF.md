# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-16 下午 14:30（公司）——`alt` 第四次 compact 前交接

**授權**：今天一律 16:57 push（cron `ef80113d`，session-only，compact 後先 CronList，不在就重排 `57 16 16 12 *`，只推已 commit 的）。程式「測過就裝」進 `~/aos/home`（使用者選），由 alt 一塊塊裝、先備份；四塊會碰同一個 home，不讓 agent 自己裝。刪檔要使用者親口說（`proto9/iface` 已說「整夾刪」，等依賴處理好）。

**今天已交（spec-new-1216 線與 main）**：327e0224e 不綁作業系統；679b3034e 拆夾（base/cmd/、agent/main/、agent/mail/main/，as-<名>，多了才收成夾）；spec/.exec 檢查器；9df912477 proc/ns；f427902d3 agent/eca/claude；8000c9eee webchat 與 iface-check 搬進 spec-new；32a12cef0 base/call 呼叫統一（argon 審過，open -a 作法 A）；a13244518 規範尾巴（同名要寫路徑、stdout／stderr 分兩邊、指標檔回 ok）；8295e751e 程式跟上（aos call／轉送／aossock、ns bwrap、各級 help、eca/claude）。

**下一步**：
1. **裝**：8295e751e 還沒裝。`install` 只收空夾，live home 不能直接重裝；先在 scratch 從 HEAD 裝一份冒煙測，再把 `lib/agent-1207`、`lib/aos`、`iface/`（換成 spec-new）就地換，先備份；跑著的 kernel 用舊碼到重起為止，注意懶 import。裝 aossock 時通知 comp-wsl 一起換（新舊不能混：ok 那一行）。
2. **刪 `proto9/iface`**：依賴已改（install、--view、base/home、speccheck 標非必要），裝好驗過後整夾刪（commit 用 --rm）。
3. **std-impl**：fable 寫完（未 commit）：`proto9/std-impl/`、`proto9/std-impl-zh/` 各 readme、limit/{readme,main,llm,ways}，spec/.exec 兩夾 ok，spec-new／spec-zh 沒動。待問使用者：(a) 跟規範衝突兩處——llm/kernel/main「3 以外非 0 一律轉 1」vs std-impl「5 原樣轉回」、llm/kernel/tokens「不因用量拒絕」vs 上限表會擋；(b) 它取的名字與標題（鍵 cost/who/per/max/then 等，清單在 thinking cost-kernel-1216/04-裁定與落點.md）。問完再交（日索引 day_upsert cost-kernel-1216）。
4. **spec-new 改名 spec**（使用者「之後有空直接改名為spec。替換掉舊的」）：舊 `proto9/spec/` 裡有 `aos-原話`、`aos-濃縮版原話`、README——動手前先問那兩份原話搬去哪；全 repo 連結、install、spec/.exec、AGENTS/wf 引用要跟著改。
5. **sol 潤英文**：今天整批 spec-new 還沒潤。
6. **待問使用者**：webchat 的 3 與 base/call 共通的 3 意思不同；webchat 程式與規範十處對不上（impl-agent-1216）；ns 規範三處不清（「像不存在」做不到、hide 後 rw 打不開、巢狀 mem 會漏，impl-kernel-1216）；eca/claude 規範疑點（compact 沒對話回 0、session 畫面 id，impl-eca-claude-1216）；comp-wsl 的 win-proc 改動等使用者點頭才 commit。
7. 舊待辦：Esc 中斷 a2a、agent-1207 README 超大、progress.json 更新。

**跑著的**：無子 agent。agent：argon、comp-wsl、sol、sol2。
