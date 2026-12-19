eca 的程式：把一隻 agent 的 llm 換成一個 CLI（Claude Code、codex、pi、agy），與它的畫面（tmux）。

# lib/agent/eca

← [lib](../../README.md)｜規範：[spec/agent/eca](../../../spec/agent/eca/readme.md)（實作的選擇在 [impl.md](../../../spec/agent/eca/impl.md)）

子夾：[claude/](claude/README.md)、[eca-a2a/](eca-a2a/README.md)、[guard/](guard/README.md)、[steps/](steps/README.md)。

## 入口

- `eca-llm`：eca 的 llm，一個 CLI 轉接。寫在 agent 的 `agent/llm` 那行：`eca-llm claude|codex|pi|agy [--bin P] [--no-a2a] [--a2a-wait S] [--fresh] [CLI 的旗標]`，照 llm 介面讀 stdin、印一個回覆；退 0 答了、1 CLI 失敗、2 叫錯。裝好在 `bin/aos-eca-llm`。agent 叫它時還會在 CLI 名字後面加自己的旗標（不寫在用法那行）：`--a2a-unlisted`、`--claude-carried`（帶著 claude，`agentclaude.claude_on` 算的）、`--cli-compact`（這一通跑 `/compact`，`agent compact` 開頭定的）；eca-llm 不再自己讀清單判斷；llm 那行手寫的這幾個會被拿掉；沒有 `AOS_AGENT_SELF` 時不理 `--claude-carried`，給了 `--cli-compact` 就退 1、不起 CLI。
- `eca-attach`：每隻 eca 的 `X/eca/.exec`（`ecalib.eca_dir` 連的），在呼叫端跑 `aos exec X eca …`：`open -a` 開畫面再把這個終端機接上去，其他字原樣轉成請求 `eca <字>`。
- `eca-sleep`（還沒有規範）：給 eca 裡的 CLI 用的 `sleep`，要以 `X/eca/bin/sleep` 這個路徑被叫才生效：30 秒內照真的 sleep，30～600 秒在這裡睡、`X/agent/status` 有 `pending:` 行就提早退 75，超過 600 秒不睡、退 75；其他情況原樣交給 `/usr/bin/sleep`。這棵樹裡沒有誰幫 agent 做這個連結。

## 模組

- `ecalib.py`：`eca-llm` 與畫面共用：對話 id 的讀寫、畫面名、`eca-llm` 的旗標。
- `agentclaude.py`：agent 那邊（`agentext.ExtMixin` 的 mixin）：llm 照現在跑的樣子（`llm_seen`，`eca_cli`／`eca_a2a`／claude 的預設都看它）、帶不帶 claude 的唯一判斷 `claude_on`、叫 llm 的 argv（`llm_run_argv`：先拿掉行裡手寫的我們的旗標，再由 agent 自己加；整段在 agent 的鎖裡讀同一行）。
- `ecallmusage.py`：`eca-llm` 記用量的那段（`X/eca/usage.jsonl`、Claude Code 回的 usage 換成我們的欄位）。
- `ecaargv.py`：各 CLI 一次的 argv（一輪的、畫面的）與接上 aos-mcp 的旗標。
- `agenteca.py`：`X eca open|close|watch|peek` 的 mixin（`agent.Agent` 用）。llm 是 agy 的沒有畫面（`ecalib.NO_SCREEN`），`open` 先拒絕、退 1，不查 PATH。
- `agentscreen.py`：畫面開了以後：關（CLI 起的、關的這幾秒裡還是它子孫行程的，連它們這時起的，凍住再一起收掉；CLI 自己先結束、tmux 已經不在也照收；pane 的 pid 連開始時間一起記，不會打到換了人的 pid）、agent 停時關、畫面不在時把被它停下的那輪重跑；一輪每次問完模型後（`screen_after`）：被取消或逾時時給畫面裡它那一輪送一個 Escape，人按 Escape 停下了它那一輪時像 `ctl cancel` 一樣丟掉這一輪（`eca-a2a/ecaa2aesc.py`）。
- `ecamedia.py`：把這輪的圖交給 CLI（只有 claude）。
- `ecaagy.py`：agy 那條路：經 `agy acp`（JSON-RPC）跑一輪。
- `ecasleep.py`：`eca-sleep` 的共用部分。

## 這夾自己的做法

- **對話 id**：存在 `X/eca/session.json`，一行 `{"cli", "session"}`，先寫 `.session.json.tmp` 再改名；記的是別的 CLI 的就當沒有。claude、pi 的 id 由我們取（uuid），codex 的從它的 `thread.started` 事件讀回來。
- **擋下的字**：畫面開著而 `eca-llm` 這條路不答、eca-a2a 投不進去、或畫面在 CLI 答完前關了，印的英文都含 `ecalib.SCREEN_MARK`（`the eca screen`）；agent 看停下那輪的原因有沒有這幾個字，來決定畫面不在時要不要重跑（`agentscreen.py`）。
- **接 aos-mcp**：claude 寫 `X/eca/mcp.json`，加 `--mcp-config <它> --allowedTools mcp__aos`，不加 `--strict-mcp-config`，人自己的 MCP 伺服器照留；codex 用 `-c mcp_servers.aos.*`。
- **不改歷史**：對話在 CLI 那邊，eca 上的 `agent history rm|set|summarize` 由 `../agenthist.py` 一進門就拒（退 2），四種 CLI 同一條；壓縮（`agent compact`）與 `agent ctl cancel` 照舊。
- `eca-llm` 把每次 CLI 回的 usage 記在 `X/eca/usage.jsonl`（過 1 MiB 先挪成 `usage.jsonl.1`）。
