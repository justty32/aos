lib/agent/eca 這夾自己的做法：規範留給實作、我們選的那些。

← [入口](../README.md)｜涵蓋：這夾自己的做法｜上一份 [01-modules](01-modules.md)

## 這夾自己的做法

- **對話 id**：存在 `X/eca/session.json`，一行 `{"cli", "session"}`，先寫 `.session.json.tmp` 再改名；記的是別的 CLI 的就當沒有。claude、pi 的 id 由我們取（uuid），codex 的從它的 `thread.started` 事件讀回來。
- **擋下的字**：畫面開著而 `eca-llm` 這條路不答、eca-a2a 投不進去、或畫面在 CLI 答完前關了，印的英文都含 `ecalib.SCREEN_MARK`（`the eca screen`）；agent 看停下那輪的原因有沒有這幾個字，來決定畫面不在時要不要重跑（`agentscreen.py`）。
- **接 aos-mcp**：claude 寫 `X/eca/mcp.json`，加 `--mcp-config <它> --allowedTools mcp__aos`，不加 `--strict-mcp-config`，人自己的 MCP 伺服器照留；codex 用 `-c mcp_servers.aos.*`。
- **不改歷史**：對話在 CLI 那邊，eca 上的 `agent history rm|set|summarize` 由 `../agenthist.py` 一進門就拒（退 2），四種 CLI 同一條；壓縮（`agent compact`）與 `agent ctl cancel` 照舊。
- `eca-llm` 把每次 CLI 回的 usage 記在 `X/eca/usage.jsonl`（過 1 MiB 先挪成 `usage.jsonl.1`）。
- **中途插話**（規範：主線「Joining a running turn」與 impl.md 同名節）：只有 claude、只有帶 `AOS_AGENT_SELF` 的畫面外一輪、提示不是 `/` 開頭。兩邊經 `X/eca/interject/` 碰頭，檔案都先寫 `.<名>.tmp` 再改名：
  - `<id>.json`（agent 寫，`{"text", "from"}`）：要交給 CLI 的一句，id 是 agent 的訊息 id。
  - `<id>.taken`（eca-llm 寫，空的）：CLI 收進去了（它的 replay 或 `command_lifecycle` `started`）；agent 這時才把那句搬進這一輪、存檔。
  - `closed`（eca-llm 寫）：寫進去的都答了，要關 stdin 了；之後不再交。agent 看到夾不在或有 `closed` 就不再寫 `.json`。
  - eca-llm 在一輪開始時建夾，每 0.2 秒看一次；agent 在問之前與之後各清一次。只交沒 `--queue`、沒圖、不是 `/` 開頭的；`ctl retry` 重跑的一輪不交。沒被標記的話留在收件匣，下一輪照常收。
  - 每則寫進 CLI 的訊息帶自己的 uuid4、不帶 `priority`；一支 CLI 可能回好幾個 result，回覆是它們的本文用空行接起來。
