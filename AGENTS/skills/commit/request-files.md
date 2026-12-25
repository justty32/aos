這頁寫交件檔怎麼寫、怎麼用 `AGENTS/tools/hand-in` 交：派工時說「照 aos-teams/10 交件」就夠，不用在提示裡重寫。

← [aos-teams](../dispatch/team-card.md)｜涵蓋：交件檔三個檔、怎麼叫 hand-in、被擋下的原因與返回碼

## 一句話

做完的人在 `~/aos/scratch/` 放兩個檔（`<名>.files`、`<名>.msg`，可再加 `<名>.ops.json`），叫 `~/repo/aos/AGENTS/tools/hand-in <名>`。它先檢查，過了才叫 `commit-request submit` 交件；沒過什麼都不交。`<名>` 通常就是線名，例 `cost-llm-1217`。

規格在 [chores-1217/08](../../../thinking/2026-12/17/chores-1217/08-施工步驟.md)「hand-in NAME」。

## `<名>.files`：交哪些檔

一行一個，`A`、`M`、`D` 加一個空白加路徑；路徑從 repo 根算。空行、`#` 開頭的行略過。

```
M thinking/2026-12/17/chores-1217/04-做法.md
A thinking/2026-12/17/chores-1217/08-施工步驟.md
D wf/tools/old-script
```

- `A` 新檔、`M` 改的檔：檔要在工作樹裡。`A` 已在 HEAD、`M` 不在 HEAD 只警告（多半是寫錯字母）。
- `D` 刪的檔：先自己把檔從工作樹拿掉，而且 HEAD 裡要有它。
- 只列自己改的檔；不列夾，列夾裡的檔。

## `<名>.msg`：commit 訊息

繁中一段：做了什麼、怎麼驗、誰做（opus／fable／sonnet）。最後一段結尾寫「依據：…；線 <線名>」：使用者原話（日期、哪台），接在段尾就好。空一行，最後一行是共同作者。

```
chores-1217 寫 hand-in 與 aos-clean（不碰 proto9、活樹）。hand-in 讀交件檔、檢查、叫 commit-request；在暫存 clone 跑了九種交件檔，各停在該停的地方。opus 做。依據：使用者 12-17（公司）「樹自己跑雜事這塊就隨意做」；線 chores-1217

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

整份沒有「依據：」會被擋。hand-in 會把「依據：」到那一行結尾印出來給窗口看。

## `<名>.ops.json`：可選

`AGENTS/progress.json` 與 `AGENTS/progress/*.json` 不交整檔，寫操作（`progress_set`、`progress_append`、`progress_delete`）；格式見 `AGENTS/tools/commit_queue.py` 檔頭。檔裡是一個 JSON 陣列，原樣交給 `commit-request --ops-file`。

```json
[{"op": "month_bump", "date": "2026-12-17", "segment": "chores-1217 腳本"}]
```

日索引、月索引那列不用寫：交上來的 `thinking/<月>/<日>/<名>/README.md`（或 `<名>.md`）的第一行，commit-request 自動寫成那列。線的 README 還要有一節「自己選了什麼（沒問他，都能改）」，寫法見 [11](../ask-user/SKILL.md#不問不等於瞞著)。

## 怎麼叫

```
~/repo/aos/AGENTS/tools/hand-in <名> [旗標]
```

| 旗標 | 做什麼 |
|---|---|
| `--line L` | 排隊的線名，預設 `<名>` |
| `--co "Name <mail>"` | `.msg` 沒有 `Co-Authored-By:` 行時代補（空一行加在最後）。原檔不改，補過的開在系統暫存，交完（或擋下）就刪 |
| `--big-ok` | 放行超過上限的新英文 `.md`（給 agent 讀的）；給人看的（中文、thinking）不放行 |
| `--day "一句話"` | 可省：日索引那列預設是新 README 的第一行；給了就用這句 |
| `--dry-run` | 只檢查，不交；印出本來要跑的 `commit-request` 指令 |
| `--repo R` | 交到哪個 repo，預設是 hand-in 所在的那個；也轉給 `commit-request --repo`。驗的時候指到暫存 clone |
| `--scratch DIR` | 交件檔放哪，預設 `~/aos/scratch` |

結果：stderr 給人看；stdout 最後一行是 JSON。交了就是 `commit-request` 那一行（`status` 是 `DONE`／`BLOCKED`／`FAILED`）；被 hand-in 擋下是 `{"status": "FAILED", "code": 3, "errors": [...]}`；`--dry-run` 是 `{"status": "CHECKED", ...}`。

## 會被擋下的（返回 3，什麼都不交）

| 原因 | 怎麼辦 |
|---|---|
| `.files`、`.msg` 讀不到，或 `.files` 一個檔都沒列 | 檔名對不對、`--scratch` 對不對 |
| 一行不是 `A|M|D 路徑`、同一個檔列兩次 | 改 `.files` |
| 路徑在 repo 外（`../`、絕對路徑不在 repo 裡、經連結跳出去）、或是 `.git` 裡的 | 只交 repo 裡的檔 |
| `A`、`M` 的檔不在；列的是夾 | 確認檔名；列夾裡的檔 |
| `D` 的檔還在工作樹；`D` 的檔 HEAD 裡沒有 | 先刪；或本來就不用列 |
| `.msg` 裡沒有「依據：」 | 照上面在最後一段結尾補 |
| `.msg` 沒有 `Co-Authored-By:` 行 | 自己補，或 `--co` |
| 新檔（`A`）是 `AGENTS/`、`thinking/` 底下的 `.md`，超過它那類的上限（給人看的 README 4 KB、其他 8 KB，`thinking/` 的 README 也是 8 KB；給 agent 的英文 12／24 KB，見 [STRUCTURE 觸發 A](../../structure.md)） | 拆檔；英文文件真的要這麼大才 `--big-ok` |
| 碰到 `proto9/spec/` 且規範檢查器不過 | 改英文頁（spec-zh 不在 repo，hand-in 不檢查它）；hand-in 只讀，不改 proto9 |
| 一次有兩個以上這種新夾，只給一個 `--day` | 把各列的 `day_upsert` 寫進 `.ops.json` |
| `.ops.json` 不是 JSON 陣列 | 改檔 |

所有問題一次列完才停，改完再叫一次就好。

## 只警告、照交的

- 改的檔（`M`）超過它那類的上限（記得之後拆）。
- 新 `.md` 第一行是空的或以 `#` 開頭（規矩是第一行寫一句話說這檔是什麼）。
- `A` 已在 HEAD、`M` 不在 HEAD。
- 給了 `--day` 但沒有新夾要加列（那句不用）。

## 交出去之後的返回碼

照轉 `commit-request` 的：0 交了、2 BLOCKED（例如檔被別條線 claim 著）、3 申請不合格（例如單檔超過 1 MB）、5 等鎖逾時、6 repo 狀態不對、1 內部錯誤。意思見 `AGENTS/tools/commit_queue.py` 檔頭。

交完 `~/aos/scratch` 裡的交件檔就沒用了，留著也不礙事，`scratch-sweep` 會列出來。
