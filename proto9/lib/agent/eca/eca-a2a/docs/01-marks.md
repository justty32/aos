eca-a2a 這夾自己的做法：兩種 settings 檔，和 `X/eca/` 下的事件檔與各記號。

# 做法與記號

← [README](../README.md)

- **兩種 settings 檔**（都在 `X/eca/` 下，人自己的 settings 一個字都不寫）：開 eca-a2a 的畫面用 `X/eca/a2a/settings.json`（`crossSessionInbound` 收、七個 hook、steps 與 guard 的 hook）；沒開 eca-a2a 的 Claude Code 畫面用 `X/eca/screen-settings.json`，只掛 SessionStart 的 `eca-a2a-hook X session`（加 steps、guard 的），所以在畫面裡 `/clear`、`/resume` 換了對話，下次開畫面、`eca-llm` 那條路都接最後那段。CLI 旗標自己帶了 `--settings` 的，這裡什麼都不掛（不併、不蓋；eca-a2a 也算關，見 impl.md）。帶 claude 時（`agentclaude.claude_on`：跑 Claude Code 的 eca 預設就帶）兩種都經 `ecaclaude.screen_merge` 再加 claude 的。
- **事件檔**：`X/eca/a2a/events.jsonl`，只寫有人讀的行；每次 SessionStart、或下一行會超過 1 MiB 時從頭開始，不會一直長。寫時拿 `X/eca/a2a/.lock`（flock），等 2 秒拿不到照寫。
- `X/eca/a2a/waiting`：有 `eca-llm` 那輪在等畫面的答案（內容 `{"ids": 收據 id}`，給 `ecaa2aesc.py` 認是不是我們那輪）；這時才記 Stop、Interrupt 那行（另外只有 `put` 裡的話那一輪的結尾也記）。
- `X/eca/a2a/put`：投進收件口、agent 還沒拿到答案的話（每則 `{"id", "sha", "ack"}`）。那輪不等了再跑時照它認，不投第二次；agent 看到 CLI 把停著那輪的話都收進了，就讓它自己接下去；所以那則的收據與收進它那一輪的結尾，沒人在等也記，檔重開時照抄。agent 在下次問模型前拿掉答完的，取消時馬上拿掉；CLI 出錯結束的那幾則留著（事件檔的 `fail` 行說原因），那輪就不會自己接下去，再投時換成新的；eca open 只留那一輪已結束的（事件檔也只留它們那幾行，標 `carried`），一則都沒有就兩個檔都拿掉。
- `X/eca/a2a/person`：最近一輪不是 aos 起的（人在畫面打的）那輪的 `prompt_id`（`{"prompt"}`，不記人說的話）；我們的話收進同一個 id，收據就標 `"person": true`，取消或超時就不送 Escape。eca open 拿掉。
- `X/eca/a2a/stopped`：人停下了收進那輪的話的那一輪（`{"ids": 這一輪的 id, "at"}`）；agent 讀完就拿掉，eca open 也拿掉。
- `X/eca/a2a/stopping`：CLI 的一個 Stop，還不知道是不是那一輪的結尾（`{"token", "prompt", "text", "at"}`）；別的 Stop hook 擋下它，CLI 就在同一輪接著做。這時忙碌記號留著、不寫 `stop` 行。真結束、CLI 的下一個 hook 來了、或 eca open，就拿掉。
- `X/eca/busy`：畫面裡的 CLI 正在跑一輪（`{"at": 秒, "prompt": 那一輪的 prompt_id}`，那一輪跑到一半又有話進來時多 `"queued": true`）；`eca-usage`、mail_gate 看它。SessionStart 拿掉它，壓縮引起的（`source` 是 `compact`）除外：那一輪還在跑。放上它、Interrupt 比對後拿掉它，都在 `X/eca/a2a/.lock` 底下做，免得拿掉排著的那則剛放上的。
- `X/eca/a2a/compacting`：CLI 在壓縮（`{"at"}`）；下一個別的 hook 也拿掉它，最多算 600 秒（`AOS_A2A_COMPACT_MAX`）。忙碌或壓縮的時間不算進等收據的 T。
