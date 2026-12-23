擴充 compact：`agent compact` 本身，與兩支出廠不掛的自動 compact hook。

# lib/agent/compact

← [lib](../../README.md)｜規範：[spec/agent/compact](../../../spec/agent/compact/readme.md)、實作在 [impl.md](../../../spec/agent/compact/impl.md)

## 入口

- `compact_auto`：`llm` 事件上的通知 hook（sh）：上一次呼叫用掉的上下文超過 `X/agent/compact_at` 的數（沒有就 100000）時叫 `X agent compact`；CLI 自己壓的 eca（帶 claude、compact 項目沒拿掉，預設如此）與 `--fresh` 的不叫：問 agent `X agent compact --who`（help 裡不列）。
- `compact_idle`：`done` 事件上的通知 hook（sh）：每次 done 重設一個叫 `compact-idle` 的 timer，閒了 `X/agent/compact_idle` 那麼久（沒有就 1h）就叫 `X agent compact`。

兩支預設都不掛，要用就照 impl.md 給絕對路徑掛上。

## 模組

- `agentcompact.py`：`agent compact [-k K] [說明]`（agent.Agent 的 mixin）：自己攔住 agent（不用 `ctl pause`，回合在同兩個停點等）、等它停在兩步之間（最多 min(llm 時限, 300 s)，逾時就失敗、歷史不動）、請自己的 llm 寫摘要、`history summarize`、放開；從 agent 自己這一輪裡（工具、擋人的 hook、llm 呼叫）來的請求用 peer pid 認出、立刻拒絕；status 的 `compacting:` 行說到哪一段；`--fresh` 的 eca 或直接接上游的 llm 帶 `--fresh` 時沒東西可 compact、回 0；帶 claude 的 compact 那項的 eca 交給 CLI 自己 compact（開頭就定，給 eca-llm `--cli-compact`）；先看 `--fresh`，再看 `-k`、畫面；eca 答完還留著 CLI 時每一種 compact 都拒絕（退 1，不攔 agent、不發 `compact_failed`；plug `cli_stays`），回合那一通的 keeper 也算「從自己這一輪裡來的」（plug `call_procs`）；llm 是 eca-llm、寫摘要那一通送出時沒有 `AOS_AGENT_SELF`（沒帶 llm-self）就不叫，compact 失敗（`agenttools.llm_selfless`）。
