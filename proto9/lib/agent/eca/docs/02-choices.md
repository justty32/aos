lib/agent/eca 這夾自己的做法：規範留給實作、我們選的那些。

← [入口](../README.md)｜涵蓋：這夾自己的做法｜上一份 [01-modules](01-modules.md)

## 這夾自己的做法

- **對話 id**：存在 `X/eca/session.json`，一行 `{"cli", "session"}`，先寫 `.session.json.tmp` 再改名；記的是別的 CLI 的就當沒有。claude、pi 的 id 由我們取（uuid），codex 的從它的 `thread.started` 事件讀回來。
- **擋下的字**：畫面開著而 `eca-llm` 這條路不答、eca-a2a 投不進去、或畫面在 CLI 答完前關了，印的英文都含 `ecalib.SCREEN_MARK`（`the eca screen`）；agent 看停下那輪的原因有沒有這幾個字，來決定畫面不在時要不要重跑（`agentscreen.py`）。
- **接 aos-mcp**：claude 寫 `X/eca/mcp.json`，加 `--mcp-config <它> --allowedTools mcp__aos`，不加 `--strict-mcp-config`，人自己的 MCP 伺服器照留；codex 用 `-c mcp_servers.aos.*`。
- **不改歷史**：對話在 CLI 那邊，eca 上的 `agent history rm|set|summarize` 由 `../agenthist.py` 一進門就拒（退 2），四種 CLI 同一條；壓縮（`agent compact`）與 `agent ctl cancel` 照舊。
- `eca-llm` 把每次 CLI 回的 usage 記在 `X/eca/usage.jsonl`（過 1 MiB 先挪成 `usage.jsonl.1`）。
