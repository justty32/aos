# 002 查文件：Claude Code 的 prompt 快取與用量欄位

← [公司手冊](../../README.md)｜董事長 12-12 第 464、465 段（員工任期看 kv cache；可上網查、可實驗、多記）

12-12 14:45 前後一隻子 agent 查官方文件的結果（main/main 沒逐頁核對；標「文件沒寫」的就是沒查到，不是猜的）。要用來定員工任期的門檻，數字仍以實驗為準（alt/main 做）。

## 快取多久冷掉

- 訂閱（Pro／Max）且在方案額度內：互動與 `-p` 的**主對話**預設 **1 小時**。用 API key、雲端供應商，或超過方案額度改扣 credits 時預設 5 分鐘。
- **子 agent、壓縮（compaction）、session 標題這類請求預設 5 分鐘**。
- 文件沒寫依模型有差別。
- 讀到快取會**重新計時**，不另收費。
- 控制：`promptCacheTtl` 設定或 `CLAUDE_CODE_PROMPT_CACHE_TTL`（`5m`／`1h`，主對話）；`subagentPromptCacheTtl` 或 `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`；`ENABLE_PROMPT_CACHING_1H=1`（兩類都 1 小時）；`FORCE_PROMPT_CACHING_5M=1`（最優先）；`DISABLE_PROMPT_CACHING` 停用。
- 實際寫進去的是哪一種：看回傳 `usage.cache_creation` 裡的 `ephemeral_1h_input_tokens`／`ephemeral_5m_input_tokens`。

## 價錢（相對一般輸入）

- 寫快取：5 分鐘那種 1.25 倍、1 小時那種 **2 倍**。讀快取 0.1 倍（Opus 5.5、Sonnet 5.5 是 0.05 倍）。（出自 Claude Code 文件頁，沒對 API 定價頁。）
- 最短可快取長度：Opus 5.5／5、Sonnet 5.5、Haiku 5.5 是 512；較舊的型號 1024～4096。

## `claude -p --output-format json` 回傳什麼

- 文件沒完整列。明確提到：`result`、session id、`total_cost_usd`、每模型成本、`usage.cache_creation`。SDK 的結果訊息另列 `num_turns`、`duration_ms`、`duration_api_ms`、`usage`、`modelUsage`；文件沒說 CLI 的 JSON 一定相同（實際跑一次看）。
- `usage` 的欄：`input_tokens`、`output_tokens`、`cache_creation_input_tokens`、`cache_read_input_tokens`、`cache_creation.ephemeral_5m_input_tokens`、`cache_creation.ephemeral_1h_input_tokens`。
- **`total_cost_usd` 是客戶端估的；`--resume` 時回的是整個 session 的累計，不能逐次相加。**

## 壓縮與快取

- `/compact`（與自動壓縮）會讓對話那層的快取失效，之後要重建；CLAUDE.md、auto memory 也重載。
- 壓縮那次請求：快取還熱就讀前綴、便宜；閒置超過 TTL 才壓，是整段用沒快取的價重讀——**resume 一個放很久的 session 再壓最貴**。
- `idleCompaction` 可關掉閒置壓縮（v2.1.290 起）。`/rewind` 可回到還在快取裡的前綴。

## 每次請求的固定開場、怎麼縮

- 組成：system prompt、工具定義、MCP 工具、skill 描述、CLAUDE.md、auto memory、環境資訊、git status。
- `--tools`（可給 `""`）限制內建工具；`--disallowedTools "mcp__*"` 拿掉 MCP 工具；`--strict-mcp-config --mcp-config` 只載指定的 MCP。
- `--system-prompt` 整個換掉預設 prompt（`--append-system-prompt` 只是加在後面）；另有 `--disable-slash-commands`、`--setting-sources`、`--exclude-dynamic-system-prompt-sections`。
- `--bare` 會跳過 hook、skill、MCP、auto memory、CLAUDE.md，但文件說它不用訂閱登入、要 API key——我們用不了。不用 `--bare` 而跳過 CLAUDE.md 的設定：文件沒寫。
- `--resume` 時改 system prompt 的旗標不會馬上生效，要壓縮或新開 session 才換。

## 對員工任期的含意（main/main 的推論）

1. 沒畫面的員工主對話快取是 1 小時：**一小時內會再叫它，就留著別壓**；讀一次就續一小時。
2. 預期超過一小時才會再用：在最後一件活做完、還熱的時候先整理並壓縮（那次便宜），之後叫醒只付小小一段。
3. 寫 1 小時快取是 2 倍價：冷掉的長對話叫醒一次＝整段付 2 倍。對話越長、冷著叫醒越虧，這就是「長約要先壓」的理由。
4. 子 agent 的快取只有 5 分鐘：子 agent 適合短而密的活；中間會停超過 5 分鐘的活，交給有自己 session 的員工比較省。
5. 記錄員單輪 18～26 萬輸入多半是固定開場乘上往返次數：值得用 `--strict-mcp-config`、`--tools` 幫它砍（先量再砍）。

來源：code.claude.com/docs/en/ 的 prompt-caching、agent-sdk/cost-tracking、headless、cli-reference、context-window、agent-sdk/python；platform.claude.com/docs/en/build-with-claude/prompt-caching。
