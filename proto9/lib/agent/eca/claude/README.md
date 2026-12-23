eca 的 claude 擴充（只對 Claude Code）與量帳號已用額度的 `eca-usage`。

# lib/agent/eca/claude

← [lib](../../../README.md)｜規範：[spec/agent/eca/claude](../../../../spec/agent/eca/claude/readme.md)；`eca-usage` 見 [spec/agent/eca/eca-usage.md](../../../../spec/agent/eca/eca-usage.md) 與 [impl/eca-usage.md](../../../../spec/agent/eca/impl/eca-usage.md)「Calling eca-usage」（標著還沒有規範的部分）

## 入口

- `eca-usage`：`eca-usage [-t S] X`，X 是一隻畫面開著、閒著的 Claude Code eca：打 `/usage`、讀面板、按 Escape 關掉，印一行 JSON。不送東西給模型。裝好在 `bin/aos-eca-usage`。由那隻 agent 自己做（請求 `eca quota`），關起來的也行。
- `ecaclaudehook.py`：帶 claude 的 eca 掛給 Claude Code 的 hook（`ecaclaudehook.py X [a2a]`，hook 的 JSON 在 stdin）：SessionStart、Stop、StopFailure、PostCompact 變成 aos 的事件。什麼都不印、一律退 0。由 `ecaclaude.py` 寫進每次起 CLI 的 settings，不是人打的。

## 模組

- `ecaclaude.py`：每次起 CLI 的 settings：auto memory、收件口、`S/eca/claude/hooks.json` 併在 eca 自己的 hook 後面、`S/eca/claude/skills/` 做成 plugin。畫面（`ecaa2a.write_settings`）與 `eca-llm` 兩邊都用；下面兩個模組的名字它再匯出，呼叫的人照舊叫 `ecaclaude.<名>`。
- `ecaclaudebase.py`：claude 擴充各檔共用的名字、`X/eca/claude/` 的路徑、檔案與子行程的小幫手（`write_json` 用 `aos_file`，縮排 1）。
- `ecaclaudelist.py`：claude 這一級的清單（`X eca claude ext ls|add|rm`）。跑 Claude Code 的 eca（llm 照現在跑的樣子是 `eca-llm claude`）預設帶 claude，帶不帶由 `agentclaude.claude_on` 一處判斷，`eca ext rm claude` 記進 `X/eca/meta.json` 的 `"ext-deleted"`。`compact` 項目在帶 claude 的 eca 上預設帶著（`extdom.ExtList` 的 `defaults`）；沒帶 claude 時 `X eca claude ext …` 退 2（help 照答）。CLI 不是 Claude Code、或 llm 那行自己帶 `--settings` 時，compact 不算數（`compact_why`），`ext ls` 多印一行警告。
- `ecaclaudellm.py`：`eca-llm` 那邊（畫面外的一輪）：settings 檔、接不上的對話換新的並補一段回顧、compact 項目用 CLI 自己的 `/compact`（agent 給 `--cli-compact` 才做，指示從最後一則 history 拿）。
- `eca_claude_compact.py`：`agent compact` 交給 Claude Code 自己的 `/compact`（eca 的 `PLUG` 登記 `compact_by_cli`、`compact_cli_start`、`compact_cli_end`）：`eca-llm --fresh` 不壓、CLI 壓不壓、壓之前的檢查、加 `--cli-compact`、結束後清記號。
- `ecaquota.py`：請求 `eca quota [-t S]`（`eca-usage` 在 agent 那邊的一半）：先查狀態與畫面，再打 `/usage`、讀面板、按 Escape；同時只做一個。
- `ecausage.py`：`eca-usage` 的純函式（從面板的字讀出各個額度窗、輸入框是不是空的）；也答畫面是不是停在「信任這個資料夾嗎」的問題上（`eca-llm` 在 CLI 還沒報收件口時問）。

## 這夾自己的做法

都寫在 `X/eca/claude/`：

- `meta.json`：claude 這一級的清單（第一次起來從 `S/eca/claude/meta.json` 抄）；`"ext-deleted"` 有 `compact` 就是拿掉了，沒寫就是帶著。
- `settings-llm.json`：畫面外那一輪的 settings。
- `said.json`：`{"session"}`，那段對話有過一輪、CLI 存了它（Stop、StopFailure 時 hook 寫）。
- `system.json`：`{"session", "sha"}`，那段對話在 CLI 上記下的 system（sha256 前 16 字）；跟這次的不同就帶 `--system-prompt-snapshot off`，每次都帶。`"sha"` 是 `unknown`：不知道記下哪份（對話在開始記之前就有了，或人在畫面上換過去的），也算不同；沒有 `"sha"`：PostCompact 剛壓縮過，下一次起 CLI 交的那份就記下。
- `compacted.json`：`X agent compact` 在等的時候，PostCompact 給的 `{"trigger", "summary"}`。
- `plugin/`：`S/eca/claude/skills/` 做成的 plugin；有 memory 項目時，記憶在 `memory/`。
