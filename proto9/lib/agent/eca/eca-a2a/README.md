eca-a2a：畫面開著時，`eca-llm` 把這輪的話投進畫面裡 CLI 的收件口，再拿它答完的那一輪當回覆（只有 Claude Code 有收件口）。

# lib/agent/eca/eca-a2a

← [lib](../../../README.md)｜規範：[spec/agent/eca/eca-a2a](../../../../spec/agent/eca/eca-a2a/readme.md)（實作的選擇在 [impl.md](../../../../spec/agent/eca/eca-a2a/impl.md)）

## 入口

- `eca-a2a-hook`：畫面裡 Claude Code 的 hook，`eca-a2a-hook X [session]`，hook 的 JSON 在 stdin。由 `eca open` 寫的 `--settings` 檔掛上，不是人打的。SessionStart 把 CLI 當下的對話 id 寫回 `X/eca/session.json`、記下收件口的 socket；UserPromptSubmit 是我們包的信才記一行收據；Stop、StopFailure 記這輪的答案（只在有 `eca-llm` 那輪在等時）並發 `eca_stop`。第二個字 `session`：只記對話 id，別的都不寫。

## 模組

- `ecaa2a.py`：兩邊共用：畫面的兩種 settings 檔與掛的 hook（含 steps、guard 的）、事件檔、忙碌記號、收據 id。`agenteca.py`、`eca-llm`、`eca-usage` 用。
- `ecaa2arun.py`：`eca-llm` 那邊：把話包好投進收件口，再從事件檔等答案。

## 這夾自己的做法

- **兩種 settings 檔**（都在 `X/eca/` 下，人自己的 settings 一個字都不寫）：開 eca-a2a 的畫面用 `X/eca/a2a/settings.json`（`crossSessionInbound` 收、四個 hook、steps 與 guard 的 hook）；沒開 eca-a2a 的 Claude Code 畫面用 `X/eca/screen-settings.json`，只掛 SessionStart 的 `eca-a2a-hook X session`（加 steps、guard 的），所以在畫面裡 `/clear`、`/resume` 換了對話，下次開畫面、`eca-llm` 那條路都接最後那段。CLI 旗標自己帶了 `--settings` 的，這裡什麼都不掛（不併、不蓋；eca-a2a 也算關，見 impl.md）。帶 claude 時（`agentclaude.claude_on`：跑 Claude Code 的 eca 預設就帶）兩種都經 `ecaclaude.screen_merge` 再加 claude 的。
- **事件檔**：`X/eca/a2a/events.jsonl`，只寫有人讀的行；每次 SessionStart、或下一行會超過 1 MiB 時從頭開始，不會一直長。寫時拿 `X/eca/a2a/.lock`（flock），等 2 秒拿不到照寫。
- `X/eca/a2a/waiting`：有 `eca-llm` 那輪在等畫面的答案；只有這時才記 Stop 那行。
- `X/eca/busy`：畫面裡的 CLI 正在跑一輪（`{"at": 秒}`）；`eca-usage` 看它。
