這份是擴充 aos-mcp 的出處表：[ext/aos-mcp.md](../ext/aos-mcp.md) 在 UA 裡沒有條文，是照原型的做法寫的；這裡列每一句從哪來、原型哪些沒寫進條文、拿不準的。

## 由來

- 原型第十四輪之三碰到的洞 166（[洞164起-第十四輪](../../../../proto8/thinking/2026-12/09/洞164起-第十四輪.md)）：eca 第5條說 CLI 要用工具時經 `X agent tools call` 叫，沒說 CLI 怎麼知道有哪些工具、怎麼叫；三家 CLI 都認 MCP，規範沒有 aos mcp 的條文。推薦甲：另開一份擴充「aos mcp 0.1.0」，照原型寫。
- 使用者第 250 段（見 [../../aos-原話.md](../../aos-原話.md)）「這三題：1,2都按推薦」：洞 166 照甲。
- 照的原型：`proto9/experiments/agent-1207/aos-mcp` 與 `docs/自己定的.md`「第十四輪之三：aos mcp 與 eca」的 aos mcp 那段。只寫介面看得到的行為。
- 短名字 `aos-mcp`：AI 取的，跟原型的程式名一樣（擴充的短名字只用英文小寫、數字、`-`）。是 agent 的擴充，因為它做的事全是叫一隻 agent 的 `tools ls -j`、`tools call`。

## 每一句的出處

| 句 | 原型 |
|---|---|
| 開頭「一支MCP伺服器（stdio）…MCP的訊息怎麼收送照MCP」 | `aos-mcp` 是 stdio 的 MCP 伺服器（JSON-RPC 一行一則） |
| 第1條 只替一隻、參數沒給看 `AOS_AGENT_SELF`、都沒有不起來 | `aos-mcp [X]`；都沒有退 2、`error: aos-mcp: no agent root` |
| 第2條 每次重問 `tools ls -j`、不快取、照 name、description、inputSchema 給 | 每次 `tools/list` 都重叫；叫失敗回 -32603 |
| 第3條 `tools/call` ＝ `tools call`、0 成功、其他 isError、內容是 stdout | 0 → `isError: false`；4 或其他非 0 → `isError: true` |
| 第4條 同時叫、取消就斷掉那次、被取消的不回 | 每個 call 一條執行緒；`notifications/cancelled` 結束那次的 aoscall |
| 第5條 每次叫完重列、變了送 `notifications/tools/list_changed` | 同 |

## 實作自己定的（沒寫進條文）

- `initialize` 回什麼（`protocolVersion` 照 client 給的、沒給用 `2025-06-18`；`capabilities.tools.listChanged: true`；`serverInfo`）、`ping`、不認得的方法回 -32601：照 MCP。
- 沒有 inputSchema 的補 `{"type": "object", "properties": {}}`：tooldef 本來就要有 inputSchema，這是原型的寬容。
- stdout 空的時補一句說明、問不到時回 -32603 帶的英文。
- stdin 關了等手上的 call 回完才結束。
- 怎麼叫 agent（原型用 `aoscall`）、CLI 怎麼把它接上（claude `--mcp-config`、codex `-c mcp_servers.aos.*`、pi 的擴充）：eca 的 CLI 轉接（eca 第5條）的實作。

## 拿不準的

1. **eca 列了這個擴充**：eca 第5條改成「經 aos mcp（擴充aos-mcp）叫，它再經 X agent tools call 叫」，檔頭加 aos-mcp。理由：eca 的 CLI 叫工具現在就是靠它；沒定的話不同實作的 aos mcp 可能不相容（洞 166 甲的理由）；拿掉這個引用，第5條就不知道 CLI 怎麼叫得到工具。後果：以後有不認 MCP 的 CLI，eca 要另改。
2. **返回碼4與其他非0都算 isError**：tools-call 第2條分「跑了但失敗」與「沒跑」，MCP 那邊不分；要分的看 stdout。
3. **「被取消的那次不回」**：原型不回，照寫；MCP 的取消通知本來就是叫對方不必再回那個請求。
4. **需要 agent・執行中的本體 ≥ 0.2.0**：用的 `tools ls -j`（第18條）0.2.0 就有，不必 0.3.0。

## 檔頭的需要

- agent・執行中的本體 ≥ 0.2.0（第2條 `X agent tools ls -j`，第18條）、擴充tools-call ≥ 0.1.0（第3條 `tools call`、第4條 斷線就是取消）。
- 沒列的引用：tooldef（第2條「照tooldef的 name、description、inputSchema」，tools ls -j 印的本來就是 tooldef，說明而已）；env 的 AOS_AGENT_SELF 是誰給的（agent・執行中的本體第17條、擴充llm-self）沒寫進條文。
- 這是第一個需要別的擴充的擴充；README 的「擴充彼此不需要」跟著改。
