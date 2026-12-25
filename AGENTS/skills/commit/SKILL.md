---
name: commit
description: 交件排隊（commit-request）與回報寄給誰、怎麼寫
walked: 2026-12-25 git log 2e531250c
---

涵蓋：commit、回報、頂層也當 kernel

## commit

**只有一條路：`~/repo/aos/AGENTS/tools/commit-request`**（鐵律 3）。各線不自己 `git commit`、不 `git add`。兩行指令在[五件常做的事第 1 件](../dispatch/five-things.md#1-commit一律-commit-request不自己-git-addgit-commit)，這裡是它沒寫的：

- **開工 `claim`、交件 `submit`**：`claim --line <線名> 檔…` 宣告在改哪些檔；`submit --line <線名> --files 檔… --msg-file 訊息檔` 交件。trailer 自己寫在訊息檔裡，排隊不改訊息。
- **日索引、月索引自動**：`--files` 裡有 `thinking/<月>/<日>/<名>/README.md`（或 `<名>.md`），排隊就照它的第一行寫日索引那列、月索引那天的份數與摘要；要例外才給 `--op` 的 `day_upsert`／`month_bump`／`month_set`（後套、蓋過自動的）。
- **進度 `AGENTS/progress.json` 與 `AGENTS/progress/*.json` 不手改，用 `--op`**：`progress_set`（整條，或給 `"field"` 只設一個欄位）、`progress_append`（往陣列加一筆，可給 `"field"`）、`progress_delete`（整條或一個欄位）；新鍵要給 `"category"`。條目想寫啥就寫啥（任何 JSON），沒有必填。共用的條目（如 `next-reinstall`）只動自己那個欄位，不整條重送。舊的 `progress_upsert`（整條）還收、會警告。看進度用 `AGENTS/tools/progress-view`（正在進行的摘要）、`progress-view freeze`（凍結的）、`progress-view <類|鍵>`。
- **只提交給的檔**：刪掉的檔放 `--rm`（自己先從工作樹刪掉），不放 `--files`；生成器 `index_gen` 與 `_index.json` 12-14 晚整套拿掉，排隊不再生任何檔。
- **看結果**：stdout 最後一行是 JSON（雜湊或錯誤原文）。exit 0 是做完；exit 2 是被擋（例如別條線 claim 著那個檔），回應裡寫著是誰，去信協調。
- **直接 `git commit` 會被 `.git/hooks/pre-commit` 擋下**（使用者 11-14「1.好。2.好」）；人要手動 commit 時加 `--no-verify`。
- **指令在哪**：任務書與範例一律寫全路徑，別依賴 PATH 上的 `commit-request` 連結。
- 完整用法、其他 exit 碼、`--dry-run`、`--rm`、`doctor`：[commit-queue-1114「申請者用法」](../../../thinking/2026-11/14/commit-queue-1114.md#申請者用法各線照這樣改)；新資料夾、中文檔名、共用的 progress.json 條目這些坑：[port-patch](port-patch.md)、[edge-cases](edge-cases.md)。

## 回報

**回報寄任務書指定的對象。** 工作室沒有部長也沒有小廝。位子在自己範圍內先交後報。

### 寄信怎麼寫

各線與它們底下的隊長都適用（出處 skyrim 的「領導轉發三條規矩」，見 [skyrim-agentctl 02、04](../../../thinking/2026-11/14/skyrim-agentctl/04-wf改稿.md)）：

1. **標題寫你的判斷，不轉貼隊員原話**：「線 X 做完，Y 已 commit（雜湊）」「線 X 卡在 Z，已試過 A、B」；不寫「完成」「報告」「sol 回報如下」。
2. **標題或第一句標明你要什麼**：要使用者裁、要給資源或放行、只是報備，用一句話寫明。收信的人只看標題分輕重，寫不清就會被排進定時彙整或被誤當急件。
3. **正文先寫你已經排除的可能**：卡住或出錯的信，第一段列「試過什麼、為什麼不是那個」，上面才不用重跑一次你做過的判斷。

要使用者拍板的題目照 [ask-user](../ask-user/SKILL.md)。

## 頂層也當 kernel

使用者 11-14：「善用aos體系，掛opus eca，讓他們成爲kernel，然後讓他們自己底下掛各種」「你自己也成爲kernel好了」「讓他們都掛在你底下」。

- 頂層開 `kernel_gate`，各線是掛在它底下的 eca，啟動請求經過頂層的 gate。
- 這些 eca 自己也可以開 gate，在底下掛隊員（12-21 前是 sol 的 agent-fsm，已移除）。

使用者 11-22「然後工作區仍然就是~/repo/aos」「現在就是讓他們有自己的私有地盤這樣」（[01-決定與調查](../../../thinking/2026-11/22/工作區與stack-1122/01-決定與調查.md)）：

- 線與隊員的工作區一律是 repo 根 `~/repo/aos`；草稿、任務書、自己做的定義夾原本放私有地盤 `AGENTS/ws/<上層>/<名>/`；`wf/ws/` 12-17 整個刪了（使用者 12-17「ws整個刪掉」，內容看 git 歷史），這些以後放哪他還沒說，不進 git 的暫存放 `~/aos/scratch/<線名-日期>/`。
- 新做的定義放地盤裡。
