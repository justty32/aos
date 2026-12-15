# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-15 晚（家機）——`main` 收工交接（23:10）

寫的人：家機的 `main`（`~/aos/run/kernel/procs/repo-aos/kernel/procs/main`）。只調度、跟使用者交流；內容派子 agent（普通 opus、簡單 sonnet、規劃 fable），子 agent 不交件，我用 `commit-request` 交（progress 與日索引用 `--ops-file`；檔名清單用 `$(tr '\n' ' ' < 檔)` 展開，zsh 的 `$F` 不會拆字）。

**授權與邊界**：在家 23:00 push（今晚已推到 aa54c5d4d），其他時間推先問。只有 `main`，不 force。往 `$AOS_HOME` 加東西要他確認。不在 `~/` 底下放東西。要他動手的只給正規一行。

**今晚做的（都已 commit）**：開 `proto9/spec-new`，規則在 `structure.md`、`writing.md`；map.md 全刪；搬進 spec-new 的有 base（main、main-detail、支線 domain.md、cmd.md）與子領域 iface、req、ext、hook、home，以及 `proc/`、`proc/kernel/`；舊夾各自標凍結。他定的規則與裁決全文在 `proto9/spec/aos-濃縮版原話/README.md`「12-15 家機，睡前」。進度在 progress `iface-rewrite`。

**停在半路（他說「別動了，收尾」，兩隻 agent 被我停掉）**
- Argon 後半意見的分揀做到一半（base/ext、base/home、base/hook、proc、proc/kernel 共 12 檔小改，與 `thinking/2026-12/15/spec-new-argon-1215/02-後半.md`）：他說「這些小修也推上去」，已原樣交件、推上去，但**沒審、沒做完**。下次照 02 接著把剩下的條目分揀完，再派一隻審這批。Argon 後半原文在 scratchpad `argon-outB.txt`（可能已清掉，要重跑就照 01-前半 的做法分兩半貼內容跑 agy）。
- 他用選項框裁的 Argon 四題（都還沒做）：A 手寫概念段照現行規則改寫；B iface 判法的洞留到重做 iface-check；C 程式有做、規範沒寫的邊角先跑 `proto9/aos/` 照實際行為補進細項；D `main-*` 太多不變夾、改拆支線（structure.md 補一句，它只剩約 30 B，要先縮）。細節在 `spec-new-argon-1215/01-前半.md`。

**接著**：上面兩件做完；剩下的照批搬（llm → agent（tooldef 跟 agent）→ eca、wca、webchat；tool-shell、user 是空殼不搬）；全搬完改 install、speccheck、aosmt.py、iface-check、home 的 iface/ 擺法，最後刪舊夾。新名字待審：cmd-shell、proc 與 kernel 的支線檔名。

**今晚學到的**
- agy 背景跑不給讀檔權限：內容直接貼進 `-p`（單一參數上限約 128 KB，太大就分兩半）；模型名偶爾說不認得，重跑就好。
- 他一邊看一邊連續改規則，派出去的 agent 要即時用 SendMessage 轉，改同一檔的兩隻要分清楚誰改哪個檔。
