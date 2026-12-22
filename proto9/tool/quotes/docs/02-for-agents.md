給沒有殼的 agent 用的 quotes 工具夾（quotes_get、quotes_find、quotes_append）：怎麼加、參數、錯誤代號。

← [README](../README.md)

## 給 agent（工具夾）

加進一隻 agent 的方法見[上一層 README](../../README.md)「怎麼加進一隻 agent」。quotes 工具**不在安裝裡**（只在 repo），而且 `.exec` 用 `realpath` 往上找 `lib/aos_quotes/`，所以不能複製成小程式或單獨複製夾：跑著的 agent 用 `aos req X agent tools add <repo>/proto9/tool/quotes/quotes_get`（絕對路徑）；寫進原始碼夾就連到 repo 裡的夾，例如 `ln -s <repo>/proto9/tool/quotes/quotes_get S/agent/tools/quotes_get`（連到 repo、不是連到安裝；這樣的原始碼夾只在有那份 repo 的機器上可用）。參數是 stdin 的一個 JSON；失敗印一行 `<工具>: error: <代號> <原因>`、退 1。

| 工具 | 參數 | 例子 |
|---|---|---|
| `quotes_get` | `n`（字串：`"448"`、`"448 450"`、`"448-452"`）、`json` | `{"n": "448-450"}` |
| `quotes_find` | `words`（字串陣列）、`all`、`max` | `{"words": ["熱更新"], "max": 10}`；沒有符合的印 `[no match]` |
| `quotes_append` | `when`、`where`、`context`、`quote`、`readings`、`expect`、`again`、`dry_run` | 同上面 CLI 的 JSON；擋重複的規則同上 |

**`quotes_append` 會寫使用者的原話檔**：只給負責記錄原話的 agent，而且照樣要有人走 commit-request 交件。

錯誤代號：`ArgumentsBad`、`NotFound`、`RootMissing`、`Multiline`、`Duplicate`、`ExpectMismatch`、`FormatBad`（原話檔本身不合格式，先跑 `quotes check`）、`Busy`（鎖等了 20 秒）、`ToolBad`、`Crashed`。
