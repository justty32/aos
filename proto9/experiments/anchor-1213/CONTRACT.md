# 識別器約定（一頁；寫錨的 AI 照這頁寫，run.lua 照這頁查）

## 一個錨＝`anchors/<name>.lua` 一個檔，回一張表
| 欄 | 型別 | 規定 |
|---|---|---|
| `name` | string | 必須等於檔名（不含 `.lua`） |
| `about` | string | 一行英文：這條錨要的是什麼 |
| `layer` | string | `veto`｜`exact`｜`scored`｜`fallback`｜`observe`（將來仲裁用；現在只記帳） |
| `wants` | 表或 nil | 出軌時想請導引做的事：`{ctl = "deny", target = "<事件欄名>"}`；runner 會把該欄的值填進結果 |
| `new()` | 函數 | 回一份新的私有狀態 `st`。**一個實例只看一個 session**（runner 依 `session_id` 各開一份） |
| `step(st, n, ev)` | 函數 | 餵第 `n` 筆事件（`n`＝事件檔的行號），回一個結果 |
| `finish(st)` | 函數 | 流結束了，回一個結果，**只能是 `matched` 或 `rejected`** |

## 結果
```lua
{ status = "idle" }                     -- 還沒進場（沒有相關的事）
{ status = "matching" }                 -- 在隧道裡，目前沒違規
{ status = "matched",  payload = {...} } -- 這一段確定符合；payload 是結構化摘要（必填，可空表）
{ status = "rejected", reason = { event = n, why = "...", field = "tool_input.command", offset = 23, word = "pkill" } }
```
- `payload` 只跟 `matched`、`reason` 只跟 `rejected`；別的狀態不帶。
- `reason.event` 必填（數字），`step` 裡出軌時**必須等於這一筆的 n**（不能事後指別筆）；`why` 必填，英文一句，講缺什麼／錯在哪。
- 給了 `field` 就必須給 `offset`（該欄字串裡的第幾個 byte，從 1 起）和 `word`（那個字本身）——讀的人（AI）不用重算就能指到字。
- 一段決定後（`matched`／`rejected`），下一筆自動是新的一段；runner 數段號（`segment`），錨不用管。
- 錨之間**不共享任何東西**：不改事件（runner 給每條各一份複本）、不碰全域、不讀檔、不看時間；同一串事件餵兩次結果必須一樣。

## runner 輸出（`run.lua --json`；一行一筆，key 依字母排）
`{anchor, event, layer, payload?, reason?, segment, session, status, wants?}`；`wants` 只在 `rejected` 出現：`{ctl, target, target_field}`。
帳（`--ledger`）只記「狀態變了」與「每一次 matched／rejected」：多 `from`、`to`、`ts`。之後要仲裁時：把同一 `event` 的 `rejected` 依 `wants.target` 分組，同目標同 `ctl` 的直接合併，不同 `ctl` 才進分層仲裁（`layer`）。

## 怎麼單獨驗一條
`lua run.lua --only <name> --json events/<file>.jsonl`；每筆一行，對著 `event` 查 `status`。違反上面任何一條，runner 以 exit 3 停下並說「anchor X at event N: 哪一條」。
