eca-a2a：畫面開著時，`eca-llm` 把這輪的話投進畫面裡 CLI 的收件口，再拿它答完的那一輪當回覆（只有 Claude Code 有收件口）。

# lib/agent/eca/eca-a2a

← [lib](../../../README.md)｜規範：[spec/agent/eca/eca-a2a](../../../../spec/agent/eca/eca-a2a/readme.md)（實作的選擇在 [impl.md](../../../../spec/agent/eca/eca-a2a/impl.md)）

## 入口

- `eca-a2a-hook`：畫面裡 Claude Code 的 hook，`eca-a2a-hook X [session]`，hook 的 JSON 在 stdin。由 `eca open` 寫的 `--settings` 檔掛上，不是人打的。SessionStart 把 CLI 當下的對話 id 寫回 `X/eca/session.json`、記下收件口的 socket；UserPromptSubmit 是我們包的信才記一行收據（帶 CLI 的 `prompt_id`，`interrupt` 行也帶，用來認被停下的是不是我們那一輪）；Stop、StopFailure 記這輪的答案（只在有 `eca-llm` 那輪在等時）並發 `eca_stop`；Interrupt（一個 Escape 停下那一輪，不會有 Stop）在忙碌記號是那一輪的時候（記號裡存 UserPromptSubmit 的 `prompt_id`，跟 Interrupt 的比）才拿掉並發 `eca_stop`；有人在等時記一行 `interrupt`。第二個字 `session`：只記對話 id，別的都不寫。

## 模組

- `ecaa2a.py`：兩邊共用：忙碌記號、收據 id、各記號的檔名；下三支的名字也從這裡給（照舊 `ecaa2a.<名>`）。`eca-usage` 等用。
- `ecaa2aevents.py`：事件檔：hook 寫一行（`put_event`）、`.lock`、`Tail` 跟著讀。
- `ecaa2aset.py`：畫面的兩種 settings 檔與掛的 hook（含 steps、guard 的）。
- `ecaa2awire.py`：信封、寄件人名字、寫 socket、斜線開頭的話不投。
- `ecaa2arun.py`：`eca-llm` 那邊：把話投進收件口，再從事件檔等答案；人在畫面按 Escape 停下收進我們的話的那一輪時不再等，寫 `X/eca/a2a/stopped`（這一輪的 id），退 1。
- `ecaa2aesc.py`：agent 那邊（`agentscreen.screen_after`，一輪每次問完模型）：投進畫面的那輪被取消或逾時，`eca-llm` 已被 SIGKILL，由 agent 看事件檔：我們的話收進了、那輪還在跑、畫面開著、忙碌記號在，才送一個 Escape（`tmux send-keys`，從不送兩個）；CLI 還沒收進的（排在別人那輪後面，或還沒拿去）不送，log 寫 `the CLI had not taken them in yet`；agent 正在停時只拿掉 `waiting`。`stopped()` 讀 `X/eca/a2a/stopped`：是這一輪的，agent 就像 `ctl cancel` 一樣丟掉這一輪。

## 這夾自己的做法

- **兩種 settings 檔**（都在 `X/eca/` 下，人自己的 settings 一個字都不寫）：開 eca-a2a 的畫面用 `X/eca/a2a/settings.json`（`crossSessionInbound` 收、五個 hook、steps 與 guard 的 hook）；沒開 eca-a2a 的 Claude Code 畫面用 `X/eca/screen-settings.json`，只掛 SessionStart 的 `eca-a2a-hook X session`（加 steps、guard 的），所以在畫面裡 `/clear`、`/resume` 換了對話，下次開畫面、`eca-llm` 那條路都接最後那段。CLI 旗標自己帶了 `--settings` 的，這裡什麼都不掛（不併、不蓋；eca-a2a 也算關，見 impl.md）。帶 claude 時（`agentclaude.claude_on`：跑 Claude Code 的 eca 預設就帶）兩種都經 `ecaclaude.screen_merge` 再加 claude 的。
- **事件檔**：`X/eca/a2a/events.jsonl`，只寫有人讀的行；每次 SessionStart、或下一行會超過 1 MiB 時從頭開始，不會一直長。寫時拿 `X/eca/a2a/.lock`（flock），等 2 秒拿不到照寫。
- `X/eca/a2a/waiting`：有 `eca-llm` 那輪在等畫面的答案（內容 `{"ids": 收據 id}`，給 `ecaa2aesc.py` 認是不是我們那輪）；只有這時才記 Stop、Interrupt 那行。
- `X/eca/a2a/stopped`：人停下了收進那輪的話的那一輪（`{"ids": 這一輪的 id, "at"}`）；agent 讀完就拿掉，eca open 也拿掉。
- `X/eca/busy`：畫面裡的 CLI 正在跑一輪（`{"at": 秒, "prompt": 那一輪的 prompt_id}`）；`eca-usage`、mail_gate 看它。放上它、Interrupt 比對後拿掉它，都在 `X/eca/a2a/.lock` 底下做，免得拿掉排著的那則剛放上的。
