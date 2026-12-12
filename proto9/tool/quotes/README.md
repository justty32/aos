原話的查詢與記錄工具：一支命令列程式 `quotes`（取段、找詞、列分件、檢查、接一段），同一份邏輯另包成 `quotes_get`、`quotes_find`、`quotes_append` 三個工具夾給沒有殼的 agent 用；只用 Python 標準庫。

# proto9/tool/quotes：原話工具

← [proto9/tool](../README.md)｜原話檔：[aos-原話.md](../../spec/aos-原話.md)｜工具夾規範：[tooldef](../../spec/aos/tooldef.md)

12-12 線 alt-quotes-1212 做的（使用者第 453 段「麻煩你們先做」；[alt/main 提案](../../../wf/ws/alt/dept-1212/proposal.md) 第 15 節第 1 步）。

**`append` 會改原話檔（分件、必要時連入口與上一份分件一起改）。改完照常要走 `wf/tools/commit-request` 交件，這支不替你交。**

## 夾裡有什麼

```
proto9/tool/quotes/
├── quotes                 命令列程式（給人與有殼的 agent）
├── quotes_get/            工具夾：.exec＋tooldef.json
├── quotes_find/
├── quotes_append/
├── lib/aosquotes/         共用邏輯：store.py（找檔、讀段）、check.py、append.py、tool.py（三個工具夾的本體）
└── test.sh                在暫存夾的副本上測（不寫真的原話檔、不起任何行程）
```

原話放在哪：`--root <夾>`，不給就看環境變數 `QUOTES_ROOT`，再不給就是這支程式所在 repo 的 `proto9/spec/`（夾裡要有 `aos-原話.md` 與 `aos-原話/`）。工具夾沒有 `--root`，只認 `QUOTES_ROOT` 與 repo 預設。

## 給人（與有殼的 agent）

```sh
Q=~/repo/aos/proto9/tool/quotes/quotes
$Q get 448                 # 那一段的全文，連底下的 → 行，原樣
$Q get 448 450 452-455     # 幾段、範圍；找不到的段印一行 error、退 1，其他照印
$Q get 438 -j              # JSON：n、file、line、head（括號裡的時間情境）、quote、readings
$Q find 熱更新 kernel       # 同時含這些詞的段（大小寫不分），一行一段：段號 TAB 分件:行 TAB 情境 TAB 原話開頭
$Q find -a fuse -n 5       # -a 連情境與 → 行一起找；-n 最多幾筆（預設 50，多了最後一行 [more]）
$Q ls                      # 分件：檔名、段號範圍、段數、bytes；最後一行總段數與最新段號
$Q check                   # 重號、跳號、順序、入口表格、導航行、寫超過 10240 bytes 的分件；有問題退 1，不改檔
echo '{"when": "12-12 13:20", "where": "家機，main/main 畫面", "context": "頂層剛報完 X", "quote": "原話逐字", "readings": ["→ 怎麼讀、改了哪裡"], "expect": 456}' | $Q append --dry-run
```

`append` 的規矩：

- 段號＝現有最大段號＋1，不能指定；帶 `"expect": N` 時跟算出來的不同就拒絕（退 1），防兩邊同時接。
- 寫成 `- 第 N 段（when，where。context他說：）「quote」`，`readings` 每項一行 `  - <項>`（項以空白開頭就照縮排接在底下，用來寫第二層）。`context` 以「：」結尾（`他答：`、`接第 N 段：`）就照原樣、不加「他說：」。
- 現有原話全是一行：使用者分幾行打的話，記的人自己接成一行。所以任何欄位裡有換行一律拒絕（`Multiline`），請自己接好再送；when、where、context 的全形括號要成對（它們在段的「（…）」裡）。
- 寫之前看最新分件：沒超過 10240 bytes 就接在檔尾；超過了就開 `第N段起.md`（頭兩行照現有分件），上一份第 2 行補「｜下一份」，入口表格上一列的「（還在寫）」改成最後一段、下面加一列 `N～（還在寫）`，日期欄填 when 的日期。
- 鎖 `aos-原話/` 這個夾（flock，不另開鎖檔）；每個檔寫暫存檔、fsync、rename，不留半截。成功印一行 `appended N <分件檔名>`。

## 給 agent（工具夾）

加進一隻 agent 的方法跟 `proto9/tool/base/` 一樣（見[上一層 README](../README.md)「怎麼加進一隻 agent」），例如 `ln -s /…/proto9/tool/quotes/quotes_get S/agent/tools/quotes_get`。參數是 stdin 的一個 JSON；失敗印一行 `<工具>: error: <代號> <原因>`、退 1。

| 工具 | 參數 | 例子 |
|---|---|---|
| `quotes_get` | `n`（字串：`"448"`、`"448 450"`、`"448-452"`）、`json` | `{"n": "448-450"}` |
| `quotes_find` | `words`（字串陣列）、`all`、`max` | `{"words": ["熱更新"], "max": 10}`；沒有符合的印 `[no match]` |
| `quotes_append` | `when`、`where`、`context`、`quote`、`readings`、`expect`、`dry_run` | 同上面 CLI 的 JSON |

**`quotes_append` 會寫使用者的原話檔**：只給負責記錄原話的 agent，而且照樣要有人走 commit-request 交件。

錯誤代號：`ArgumentsBad`、`NotFound`、`RootMissing`、`Multiline`、`ExpectMismatch`、`FormatBad`（原話檔本身不合格式，先跑 `quotes check`）、`Busy`（鎖等了 20 秒）、`ToolBad`、`Crashed`。

## 怎麼測

```sh
proto9/tool/quotes/test.sh [SPEC [SCRATCH]] > out.txt 2>&1     # 預設 SPEC＝proto9/spec，SCRATCH＝~/.aos/scratch/alt-quotes-1212
```

把工具包與真的原話檔抄進暫存夾，另做一份小的假資料，全部在副本上跑；不起 kernel、agent、模型。最後一行 `TOTAL: N PASS, M FAIL`。12-12 跑：95 PASS、0 FAIL，約 10 秒。
