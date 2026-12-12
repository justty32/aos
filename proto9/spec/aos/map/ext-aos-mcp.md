這份是 [ext/aos-mcp.md](../ext/aos-mcp.md) 的出處：UA 裡沒有條文，照原型寫；這裡以現行條號為鍵，列每一句從哪來、原型哪些沒寫進條文、檔頭的需要、還開著的拿不準。

依據使用者第 250 段（洞 166 照甲）；照的原型是 `proto9/experiments/agent-1207/aos-mcp` 與 `docs/自己定的.md`「第十四輪之三：aos mcp 與 eca」的 aos mcp 那段，只寫介面看得到的行為。

## 現行版本

看 [ext/aos-mcp.md](../ext/aos-mcp.md) 的檔頭（版號與「需要」只寫在那裡，這裡不抄）。

## 每條的出處

| 條 | 句 | 原型 |
|---|---|---|
| 開頭 | 開頭「一支MCP伺服器（stdio）…MCP的訊息怎麼收送照MCP」 | `aos-mcp` 是 stdio 的 MCP 伺服器（JSON-RPC 一行一則） |
| 第1條 | 第1條 只替一隻、參數沒給看 `AOS_AGENT_SELF`、都沒有不起來 | `aos-mcp [X]`；都沒有退 2、`error: aos-mcp: no agent root` |
| 第2條 | 第2條 每次重問 `tools ls -j`、不快取、照 name、description、inputSchema 給 | 每次 `tools/list` 都重叫；叫失敗回 -32603 |
| 第3條 | 第3條 `tools/call` ＝ `tools call`、0 成功、其他 isError、內容是 stdout | 0 → `isError: false`；4 或其他非 0 → `isError: true` |
| 第4條 | 第4條 同時叫、取消就斷掉那次、被取消的不回 | 每個 call 一條執行緒；`notifications/cancelled` 結束那次起的行程（原型原本起 `aoscall`，以後起 `aos req`） |
| 第5條 | 第5條 每次叫完重列、變了送 `notifications/tools/list_changed` | 同 |
| 開頭、第1條 | 開頭與第1條的名字寫成 `aos-mcp`（0.1.1；原本寫 `aos mcp`） | 原型的程式名就是 `aos-mcp`。第 386 段之後有一個 `aos` 指令，`aos mcp` 會被讀成它的子指令，照線 p9-root-1211 設計 2.6 ext/aos-mcp 更正，意思沒變 |

### 實作自己定的（沒寫進條文）

- `initialize` 回什麼（`protocolVersion` 照 client 給的、沒給用 `2025-06-18`；`capabilities.tools.listChanged: true`；`serverInfo`）、`ping`、不認得的方法回 -32601：照 MCP。
- 沒有 inputSchema 的補 `{"type": "object", "properties": {}}`：tooldef 本來就要有 inputSchema，這是原型的寬容。
- stdout 空的時補一句說明、問不到時回 -32603 帶的英文。
- stdin 關了等手上的 call 回完才結束。
- 怎麼叫 agent（原型原本用 `aoscall`；第 389 段照推薦拿掉後改起 `aos req`，一次工具呼叫一個行程，見線 p9-root-1211 設計 5.2）、CLI 怎麼把它接上（claude `--mcp-config`、codex `-c mcp_servers.aos.*`、pi 的擴充）：eca 的 CLI 轉接（eca 第5條）的實作。

### 檔頭的需要

- agent・執行中的本體 ≥ 0.2.0（第2條 `X agent tools ls -j`，第18條）、擴充tools-call ≥ 0.1.0（第3條 `tools call`、第4條 斷線就是取消）。
- 沒列的引用：tooldef（第2條「照tooldef的 name、description、inputSchema」，tools ls -j 印的本來就是 tooldef，說明而已）；env 的 AOS_AGENT_SELF 是誰給的（agent・執行中的本體第17條、擴充llm-self）沒寫進條文。

## 還開著的

1. **eca 列了這個擴充**：eca 第5條改成「經 aos-mcp（擴充aos-mcp）叫，它再經 X agent tools call 叫」，檔頭加 aos-mcp。理由：eca 的 CLI 叫工具現在就是靠它；沒定的話不同實作的 aos-mcp 可能不相容（洞 166 甲的理由）；拿掉這個引用，第5條就不知道 CLI 怎麼叫得到工具。後果：以後有不認 MCP 的 CLI，eca 要另改。
2. **返回碼4與其他非0都算 isError**：tools-call 第2條分「跑了但失敗」與「沒跑」，MCP 那邊不分；要分的看 stdout。
3. **「被取消的那次不回」**：原型不回，照寫；MCP 的取消通知本來就是叫對方不必再回那個請求。

## 歷史

沒有搬走的東西：這份從一開始就照句寫出處，沒有以舊版號為軸的對照表；以前的樣子看 git 歷史。
