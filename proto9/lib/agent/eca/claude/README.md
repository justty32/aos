eca 的 claude 擴充（只對 Claude Code）與量帳號已用額度的 `eca-usage`。

# lib/agent/eca/claude

← [lib](../../../README.md)｜規範：[spec/agent/eca/claude](../../../../spec/agent/eca/claude/readme.md)；`eca-usage` 見 [spec/agent/eca/eca-usage.md](../../../../spec/agent/eca/eca-usage.md) 與 [impl.md](../../../../spec/agent/eca/impl.md)「Calling eca-usage」（標著還沒有規範的部分）

## 入口

- `eca-usage`：`eca-usage [-t S] X`，X 是一隻畫面開著、閒著的 Claude Code eca：打 `/usage`、讀面板、按 Escape 關掉，印一行 JSON。不送東西給模型。裝好在 `bin/aos-eca-usage`。
- `ecaclaudehook.py`：帶 claude 的 eca 掛給 Claude Code 的 hook（`ecaclaudehook.py X [a2a]`，hook 的 JSON 在 stdin）：SessionStart、Stop、StopFailure、PostCompact 變成 aos 的事件。什麼都不印、一律退 0。由 `ecaclaude.py` 寫進每次起 CLI 的 settings，不是人打的。

## 模組

- `ecaclaude.py`：claude 這一級的清單（`X eca claude ext ls|add|rm`）與每次起 CLI 的 settings：auto memory、收件口、`S/eca/claude/hooks.json` 併在 eca 自己的 hook 後面、`S/eca/claude/skills/` 做成 plugin。畫面（`ecaa2a.write_settings`）與 `eca-llm` 兩邊都用。`compact` 項目在跑 Claude Code 的 eca（llm 是 `eca-llm claude`）上預設帶著，帶不帶 claude 都一樣（`cli_compacts`）；沒帶 claude 時這一級只收 `compact`，拿掉只寫進 `meta.json` 的 `"ext-deleted"`。
- `ecaclaudellm.py`：`eca-llm` 那邊（畫面外的一輪）：settings 檔、接不上的對話換新的並補一段回顧、compact 項目用 CLI 自己的 `/compact`（沒帶 claude 時，那一次的 settings 只掛 PostCompact）。
- `ecausage.py`：`eca-usage` 的純函式（從面板的字讀出各個額度窗、輸入框是不是空的）。

## 這夾自己的做法

都寫在 `X/eca/claude/`：

- `meta.json`：claude 這一級的清單（第一次起來從 `S/eca/claude/meta.json` 抄）；`"ext-deleted"` 有 `compact` 就是拿掉了，沒寫就是帶著。
- `settings-llm.json`：畫面外那一輪的 settings。
- `said.json`：`{"session"}`，那段對話有過一輪、CLI 存了它（Stop、StopFailure 時 hook 寫）。
- `compacted.json`：`X agent compact` 在等的時候，PostCompact 給的 `{"trigger", "summary"}`。
- `plugin/`：`S/eca/claude/skills/` 做成的 plugin；有 memory 項目時，記憶在 `memory/`。
