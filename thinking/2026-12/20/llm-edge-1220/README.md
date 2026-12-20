llm kernel 第七審（astra #250）剩的兩個邊緣洞，12-20 補上：UTF-16 錯誤內容裡跳脫寫的金鑰、hook 第二次查目標時卡住讓 hook_seal 無限等。

← [2026-12-20](../README.md)

線 llm-edge-1220，12-20。依據進度 `llm-kernel-tails` 的 `next`（窗口轉派）。只動 proto9 程式與測試，活樹沒碰；要等下次換版才上線。

## (1) oaicli.body_text：flat 那條路漏跳脫的金鑰

- 洞：上游錯誤內容是 UTF-16LE 的 JSON，裡面有某些非 ASCII 字（例如 U+0100，去掉 NUL 後變成控制字元；或 U+4E22，變成一個多出來的 `"`），又同時有明文金鑰與 `\u0073\u006b…` 這種跳脫寫的金鑰。flat（去掉 NUL、當 UTF-8 讀）之後那段字不再是 JSON，`oaimask.mask` 只好做純字串替換，明文的遮掉了、跳脫的留著。
- 原本計畫「flat 命中又非普通 UTF-8 就整段換固定字」：flat 那條路的條件本來就是「非普通 UTF-8」，照做等於 flat 一律不顯示，ASCII 的 UTF-16 錯誤（flat 後仍是 JSON，mask 會逐字串解碼遮掉）也會看不到原因。改成更窄、一樣不漏的條件：flat 後的字**含 `\` 且不是 JSON** 才整段換成 `FLAT_HIDDEN`。理由：沒有 `\` 就沒有跳脫，純替換已遮全；是 JSON 時 mask 逐個字串解碼再遮；太深判不出（None）時 mask 自己有 DEEP 那條路。
- 檔：`proto9/lib/llm/oaicli.py`（`FLAT_HIDDEN`、`body_text`）。

## (2) hook：目標查兩次，第二次卡住 hook_seal 無限等

- 查證：舊的 `prochook.call_hook` 先 `L.exec_target` 預查一次（不計數），再進鎖看封印、`hspawning` 加一，然後 `run_capture` 裡又 `exec_target` 一次——這第二次是在計數之後。掛載只在第二次失聯時，`hook_seal` 等 5 秒記一行後無時限地等 `hspawning` 歸零，就卡死。計畫的修法（把計數與封印檢查移進 run_capture 的 Popen 前）是對的。
- 做法：`aoscaller.run_capture` 加 `before=None`：查到目標後、Popen 前叫一次，回非 None 就照原樣回、什麼都不起。`call_hook` 拿掉預查，把「看封印、計數」包成 `count` 傳進去，封住時回 `(SEALED, '')`。現在只查一次，而且在計數之前；卡在那裡 hook_seal 不必等，查完看到已封就回 SEALED、不起程式。
- 沒動的：Popen 本身（execve 落在失聯的掛載上）仍在計數裡，這是 hook_seal 文件寫明的取捨（已在生的要等它成為 child，否則會比 proc 活得久）。
- 檔：`proto9/lib/base/req/aoscaller.py`、`proto9/lib/proc/hook/prochook.py`（順手拿掉已不用的 `contextlib`）。

## 測試

新 harness `llm-edge`（`proto9/test/llm/edge.sh`、`edge.py`，由 sonnet 隊員寫、我審過）：flat-escaped-key、flat-ascii-kept、seal-second-lookup、seal-stuck-lookup。舊碼的暫存 home（41062f3b8）：2 過 2 不過（正好是兩個洞）；改後的暫存 home（`--overlay-changed`）：`proto9/test/run` 90 過、0 不過、3 略過（same-* 要 `--base`）。

## 剩的

- `llmkpart.py:187` 呼叫者 stdin 太深時 `RecursionError` 漏出：不在這次範圍，留在 `llm-kernel-tails`。
- `oaicli.py`（15 KB）、`prochook.py`（16 KB、剛好 300 行）早就超過 8 KB，end-check 會報；拆檔不在這次範圍。
