原話的查詢與記錄工具：一支命令列程式 `quotes`（取段、找詞、列分件、檢查、接一段），同一份邏輯另包成 `quotes_get`、`quotes_find`、`quotes_append` 三個工具夾給沒有殼的 agent 用；只用 Python 標準庫。原話檔只收深聊（判準在[原話入口](../../../thinking/quotes/aos-原話/README.md)「收什麼」）；決策與指令不走這支工具，窗口收工時手寫進 `thinking/quotes/aos-濃縮版原話/` 的本階段總結（使用者 12-14 晚「只記錄那種類似深聊的」）。

# proto9/tool/quotes：原話工具

← [proto9/tool](../README.md)｜原話檔：[aos-原話/](../../../thinking/quotes/aos-原話/README.md)｜工具夾規範：[tooldef](../../spec-new/llm/tooldef.md)

12-12 線 alt-quotes-1212 做的（使用者第 453 段「麻煩你們先做」；alt/main 12-12 的提案第 15 節第 1 步（提案是窗口的筆記，不在 repo 裡））。

**`append` 會改原話檔（分件、必要時連入口與上一份分件一起改）。改完照常要走 `wf/tools/commit-request` 交件，這支不替你交。**

## 夾裡有什麼

```
proto9/tool/quotes/
├── quotes                 命令列程式（給人與有殼的 agent）
├── quotes-put             窗口記一段用的：stdin 一行一欄（when、where 必填，context、reading 選填，expect），原話另放檔 → append → 讀回逐字比對；用法在檔頭
├── quotes-same、quotes-committed   事後查：那段與原話逐字一樣、已進 git
├── quotes_get/            工具夾：.exec＋tooldef.json
├── quotes_find/
├── quotes_append/
└── lib/aosquotes/         共用邏輯：store.py（找檔、讀段）、check.py、append.py、tool.py（三個工具夾的本體）
```

原話放在哪：`--root <夾>`，不給就看環境變數 `QUOTES_ROOT`，再不給就是這支程式所在 repo 的 `thinking/quotes/`（夾裡要有 `aos-原話/`，入口是裡面的 `README.md`）。工具夾沒有 `--root`，只認 `QUOTES_ROOT` 與 repo 預設。

## 給人（與有殼的 agent）

```sh
Q=~/repo/aos/proto9/tool/quotes/quotes
$Q get 448                 # 那一段的全文，連底下的 → 行，原樣；有補記（第 N 段補）就接在後面一起印
$Q get 448 450 452-455     # 幾段、範圍；找不到的段印一行 error、退 1，其他照印
$Q get 438 -j              # JSON：n、file、line、head（括號裡的日期、地點、前情）、quote、readings、supplements（補記，同樣的欄位但沒有自己的 supplements；沒有就是 []）
$Q find 熱更新 kernel       # 同時含這些詞的段（大小寫不分），一行一段：段號 TAB 分件:行 TAB 情境 TAB 原話開頭；補記自己一行、行尾多一欄 [supplement]
$Q find -a fuse -n 5       # -a 連情境與 → 行一起找；-n 最多幾筆（預設 50，多了最後一行 [more]）
$Q ls                      # 分件：檔名、段號範圍、段數、bytes；最後一行總段數與最新段號（補記不算段，有的話括號註明幾則）
$Q check                   # 重號、順序、入口表格、導航行、超過 8192 bytes 的分件（只有一段的分件例外）、找不到本段的補記；有問題退 1，不改檔。空號（刪掉的段留下的號碼）不算錯，只印一行 note
echo '{"when": "12-14", "where": "家機", "quote": "原話逐字", "expect": 706}' | $Q append --dry-run
```

**補記**：`- 第 N 段補（…）「…」` 是事後補上、屬於第 N 段的話（真資料現在沒有：原本唯一的一則第 374 段補，12-14 原話瘦身時跟著本段刪了）。它不是重號、不另算一段：`check` 不報（只有找不到第 N 段時報 `supplement:`），`ls` 不算進段數，`get N` 把它接在第 N 段後面印，`find` 找得到它（行尾 `[supplement]`）。`append` 不寫補記，只寫新段。

`append` 的規矩：

- 段號＝現有最大段號＋1，不能指定（所以刪段時最新那一段要留著，不然它的號碼會被下一段重用；**第 697 段就是這樣留下來的樁，永遠不拿掉**）；帶 `"expect": N` 時跟算出來的不同就拒絕（`ExpectMismatch`，退 1），防兩邊同時接、也防號碼被重用——**接段一律帶 `expect`**。
- **擋重複（`Duplicate`）：最新的 20 段裡若有一段的原話與這次的 quote 一字不差（兩邊只去頭尾空白，其餘不動、不做模糊比對），而且那段括號開頭就是這次的 when（同一個時間字串），就拒絕、退 1、什麼都不寫**，錯誤行說已經是第幾段、在哪個分件第幾行。這是防同一封請求被重送（記錄員接完、回信前被切斷）。when 不同就不算重複：「好」「可以」這種短句在不同時間重複說是正常的，照常寫。真要在同一個 when 再記一段一樣的話，JSON 加 `"again": true` 就放行。先查重複、再查 expect（重送的請求 expect 一定對不上，先報 `Duplicate` 才看得出是重送）。
- 寫成 `- 第 N 段（when，where。context）「quote」`（使用者 12-14 晚「檔案還是太多」之後：括號只放日期、家機或公司，前情最多一句、看不懂才寫；沒給 context 就沒有「。」那半，context 尾巴的「。」「：」拿掉）。只有 `when`、`quote` 必填；`readings` 選填，給了才每項一行 `  - <項>` 接在底下（項以空白開頭就照縮排，用來寫第二層），只用來更正打錯的字或防誤讀。
- 現有原話全是一行：使用者分幾行打的話，記的人自己接成一行。所以任何欄位裡有換行一律拒絕（`Multiline`，錯誤行說是哪一欄；只排在「是 JSON 物件、沒有不認識的欄」之後，先於其他檢查），請自己接好再送；when、where、context 的全形括號要成對（它們在段的「（…）」裡）。
- 寫之前看最新分件：接上這段、再留下以後要補的「｜下一份」那幾十 bytes，還在 8192 bytes 以內就接在檔尾；會超過就開 `第N段起.md`（頭兩行照現有分件），入口表格上一列的「（還在寫）」改成最後一段、下面加一列 `N～（還在寫）`，日期欄填 when 的日期，上一份第 2 行補「｜下一份」。
- 開新分件的三個檔照這個順序各自寫：①新分件 ②入口表格 ③上一份的導航行。中途被殺時，①已在所以 `get`／`find`／`ls` 照常（它們只看分件）、`check` 會報缺的表格列或「下一份」；**下一次 `append` 開頭會先補完**（最新分件不在表格裡就補表格、上一份第 2 行沒有「下一份」就補上），印一行 `note: quotes append: finished an earlier unfinished split (…)` 再照常接段，結果跟沒中斷一樣。這次若被拒（`Duplicate`、`ExpectMismatch`…）就連補完也不寫，留給下一次。
- 鎖 `aos-原話/` 這個夾（flock，不另開鎖檔）；每個檔寫暫存檔、fsync、rename，不留半截。成功印一行 `appended N <分件檔名>`。

## 給 agent（工具夾）

加進一隻 agent 的方法跟 `proto9/tool/base/` 一樣（見[上一層 README](../README.md)「怎麼加進一隻 agent」），例如 `ln -s /…/proto9/tool/quotes/quotes_get S/agent/tools/quotes_get`。參數是 stdin 的一個 JSON；失敗印一行 `<工具>: error: <代號> <原因>`、退 1。

| 工具 | 參數 | 例子 |
|---|---|---|
| `quotes_get` | `n`（字串：`"448"`、`"448 450"`、`"448-452"`）、`json` | `{"n": "448-450"}` |
| `quotes_find` | `words`（字串陣列）、`all`、`max` | `{"words": ["熱更新"], "max": 10}`；沒有符合的印 `[no match]` |
| `quotes_append` | `when`、`where`、`context`、`quote`、`readings`、`expect`、`again`、`dry_run` | 同上面 CLI 的 JSON；擋重複的規則同上 |

**`quotes_append` 會寫使用者的原話檔**：只給負責記錄原話的 agent，而且照樣要有人走 commit-request 交件。

錯誤代號：`ArgumentsBad`、`NotFound`、`RootMissing`、`Multiline`、`Duplicate`、`ExpectMismatch`、`FormatBad`（原話檔本身不合格式，先跑 `quotes check`）、`Busy`（鎖等了 20 秒）、`ToolBad`、`Crashed`。
