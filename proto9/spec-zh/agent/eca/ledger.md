這份是 eca 規範的支線「用量的紀錄」：CLI 每回一包用量，就在 `X/eca/usage.jsonl` 加一行，給人與現況頁看。

# eca：用量的紀錄

← [eca](readme.md)

usage 與「usage 多帶的五個鍵」、`"round"` 見 aos規範/agent；`X/log` 見 aos規範/proc 的 log；compact 寫摘要那一次見 aos規範/agent/compact 的「寫摘要」；時間的寫法見 aos規範/proc 的 log「格式」。CLI 轉接見主線。下面的 X 是一隻 eca 的根基。

## usage.jsonl

CLI 轉接每次拿到 CLI 回的一包用量（例如 Claude Code 的 `claude -p --output-format json` 回的 JSON，裡面有 usage），就在 `X/eca/usage.jsonl` 後面加一行 JSON：

```
{"at": 這次完的時間, "sec": 這次花了幾秒, "kind": "round" 或 "compact", "cli": CLI 回的那包}
```

- `at` 是 UTC，寫成 `2026-12-12T07:30:00Z`；`sec` 可以有小數；`cli` 是 CLI 回的那包原樣，只拿掉回答本文（Claude Code 的 `"result"`）。
- `kind`：問一輪的是 `round`；compact 寫摘要那一次（stdin 不帶 `"round"`）是 `compact`。CLI 說這次失敗、可是有回用量的，照樣記。
- CLI 沒回這樣一包、或那包裡沒有用量：不記。
- 檔案超過 1 MiB：先把它改名成 `X/eca/usage.jsonl.1`（原有的 `.1` 蓋掉，只留一份），再開新的寫這一行。
- 寫不進去不影響這一次：照樣回答，只在 `X/log` 寫一行警告。
- 這是給人與現況頁看的帳（例如距上次問模型多久、快取還熱不熱）；agent 不讀它。

### 轉接回的 usage

CLI 轉接回給 agent 的 usage，知道的帶上 `cache_read`、`cache_write`、`fresh`、`turns`、`ctx`。Claude Code 的對法是實作：它回的 `usage.iterations` 只有最後一趟，數它的筆數不是來回幾趟。
