這夾是線 book-simple-1220 的紀錄：進度條目想寫啥就寫啥（任何 JSON、日期可省），progress.json 分 categories 與 freeze，新工具 progress-view／progress-view freeze，commit-request 多了不互蓋的 progress_set／progress_append（可只動一欄），日索引與月份表那列改由線 README 第一行自動寫；舊格式交件時自動遷移，38 條一條不少。

# book-simple-1220：簡化記帳

← [12-20](../README.md)｜[plan.md](plan.md)｜收的料 facts-*.md

## 他的原話

「…進度檔這塊我覺得就是說你要寫啥都可以，json obj/array/string啥，全都可以，格式也全都可以，就連日期都可以不寫(就說是上次)。progress.json這塊必須是這種結構，不然一整份大json很吃context，建議可以做個小程式progress-view…或是progress-view freeze看凍結那部分的摘要…」（全文在 plan.md）。提案 7（線的 README 是單一紀錄）「好」。「看起來也不需要fable簡化了」：opus 寫計畫、sonnet 做。

## 新做法

1. 線的 `README.md` 第一行＝一句「定了什麼、還有什麼未決」；事情往前走就改這行。
2. 交件 `submit --files … <線夾>/README.md`：日索引那列、月份表那天自動寫，不用 `day_upsert`、`--day`。
3. 看進度：`wf/tools/progress-view`、`progress-view freeze`、`progress-view <類|鍵>`。
4. 改進度：`progress_set`（整條，或 `"field"` 一欄）、`progress_append`（往陣列加，可 `"field"`）、`progress_delete`（整條或一欄）；新鍵給 `"category"`。值任何 JSON。
5. 線還開著：`progress_set` 值給 README 路徑，progress-view 顯示它的第一行；做完 `progress_delete`。
6. 帶進換版：`{"op":"progress_set","key":"next-reinstall","field":"<線>","value":"…"}`。
7. 舊的 `progress_upsert` 照收、會警告。

## 做了什麼

- 骨架留著，`categories`（進行中）、`freeze`（暫停、遠期、凍結）；分類檔拿掉 `open` 那層，`_` 開頭是備註。遷移只丟 `""`、`[]` 欄位。
- commit-request：新 `commit_queue_pjson.py`、`commit_queue_dayrow.py`；HEAD 是舊格式時第一個交件在鎖內先遷移再套 op。明講的 `day_upsert`／`month_*` 蓋過自動的。搬類只收整條 set；`progress_append` 重送會加兩次。
- `progress-view`、`progress_lib.py` 新；`compact_reload.sh`、`repo-check`、`waiting-reinstall` 讀新格式；`hand-in` 的 `--day` 可省。
- 文件：AGENTS.md、user.md 交件、thinking/README.md、aos-teams 03-commit／09／10、patch-and-commit/01、STRUCTURE/01、ws keep／main。

## 驗了什麼

- `wf/tools/test_commit_queue_book.py`、`test_commit_queue_rows.py`、`test_progress_view.py` 過；在 repo 複本端到端交一次（遷移、欄位 op、日列與月份列、別線沒交的分類檔改動保留）；真資料遷移前後 38 條。
- 只動 wf/、thinking/，proto9/test/run 不受影響。
