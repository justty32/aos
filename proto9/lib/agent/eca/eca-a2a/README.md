eca-a2a：畫面開著時，`eca-llm` 把這輪的話投進畫面裡 CLI 的收件口，再拿它答完的那一輪當回覆（只有 Claude Code 有收件口）。

# lib/agent/eca/eca-a2a

← [lib](../../../README.md)｜規範：[spec/agent/eca/eca-a2a](../../../../spec/agent/eca/eca-a2a/readme.md)（實作的選擇在 [impl.md](../../../../spec/agent/eca/eca-a2a/impl.md)）

## 入口

- `eca-a2a-hook`：畫面裡 Claude Code 的 hook，`eca-a2a-hook X [session]`，hook 的 JSON 在 stdin。由 `eca open` 寫的 `--settings` 檔掛上，不是人打的。SessionStart 把 CLI 當下的對話 id 寫回 `X/eca/session.json`、記下收件口的 socket；PreCompact 放壓縮記號、PostCompact 拿掉；UserPromptSubmit 是我們包的信才記一行收據（帶 CLI 的 `prompt_id`，`interrupt` 行也帶，用來認被停下的是不是我們那一輪）；Stop 記這輪的答案（先確定那一輪真的結束了，不是被別的 Stop hook 擋下又接著做，見 `ecaa2astop.py`），StopFailure（CLI 自己出錯結束那一輪）記一行 `fail`、帶 CLI 說的原因（都只在有 `eca-llm` 那輪在等、或那一輪收進了 `put` 裡的話時），並發 `eca_stop`；Interrupt（一個 Escape 停下那一輪，不會有 Stop）在忙碌記號是那一輪的時候（記號裡存 UserPromptSubmit 的 `prompt_id`，跟 Interrupt 的比）才拿掉並發 `eca_stop`；有人在等時記一行 `interrupt`。第二個字 `session`：只記對話 id，別的都不寫。

## 模組

- `ecaa2a.py`：兩邊共用：忙碌記號、收據 id、各記號的檔名；下三支的名字也從這裡給（照舊 `ecaa2a.<名>`）。`eca-usage` 等用。
- `ecaa2aevents.py`：事件檔：hook 寫一行（`put_event`）、`.lock`、`Tail` 跟著讀。
- `ecaa2astop.py`：CLI 說 Stop 時那一輪到底結束了沒：先記在 `X/eca/a2a/stopping`，留一支自己的行程看 CLI 自己寫的狀態與對話檔；真結束才拿掉忙碌記號、寫 `stop` 行、發 `eca_stop`。
- `ecaa2aset.py`：畫面的兩種 settings 檔與掛的 hook（含 steps、guard 的）。
- `ecaa2awire.py`：信封、寄件人名字、寫 socket、斜線開頭的話不投。
- `ecaa2arun.py`：`eca-llm` 那邊：把話投進收件口，再從事件檔等答案；人在畫面按 Escape 停下收進我們的話的那一輪時不再等，寫 `X/eca/a2a/stopped`（這一輪的 id），退 1。上次投過、還沒答到的話（`X/eca/a2a/put`）不再投，接著等。`came`、`settled` 給 agent（停著的一輪要不要自己接下去）和 `eca-llm`（哪些話已經答過，畫面關了也不再問）。
- `ecaa2aesc.py`：agent 那邊（`agentscreen.screen_after`，一輪每次問完模型）：投進畫面的那輪被取消或逾時，`eca-llm` 已被 SIGKILL，由 agent 看事件檔：我們的話收進了、那輪還在跑、畫面開著、忙碌記號在，才送一個 Escape（`tmux send-keys`，從不送兩個）；CLI 還沒收進的（排在別人那輪後面，或還沒拿去）不送，log 寫 `the CLI had not taken them in yet`；agent 正在停時只拿掉 `waiting`。`dropped()`：停著的一輪被 `ctl cancel`（或剛接下去、`waiting` 還沒寫就被取消），CLI 手上可能還有它的話，一樣處理。`stopped()` 讀 `X/eca/a2a/stopped`：是這一輪的，agent 就像 `ctl cancel` 一樣丟掉這一輪。

## 這夾自己的做法

| 檔 | 內容 |
|---|---|
| [docs/01-marks.md](docs/01-marks.md) | 兩種 settings 檔；事件檔；`waiting`、`put`、`stopped`、`stopping`、`busy`、`compacting` 記號 |
