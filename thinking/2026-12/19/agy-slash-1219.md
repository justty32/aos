agy（Antigravity CLI 1.6.0，ACP 回報 1.6.1）的 slash 指令 /status、/usage、/compact、/goal、/clear 與自動 compact 在 ACP 上能不能用、會回什麼，12-19 家機實測（線 agy-slash-1219）。

## 結論

- ACP 一開 session 就送 `available_commands_update`，列的是 goal、compact、schedule、browser、plan、grill-me、teamwork、learn、boost、agy-customizations、antigravity-guide、run-workflow、swarm、usage。**/status、/clear、/context 不在裡面**。
- 不在清單裡的指令從 `session/prompt` 送進去，會被當成一般文字交給模型：模型會照字面回答，甚至會用工具。
- **/compact 走 ACP 可以用**，但回覆裡沒有任何文字（沒有 agent_message_chunk），只有 `stopReason: end_turn` 和 usage。摘要全文在檔案裡：`~/.gemini/antigravity-cli/brain/<sessionId>/.system_generated/logs/transcript.jsonl`，type 是 `CHECKPOINT` 的那一行，放在 `content` 欄。
- session id 在 compact 之後不變，/clear 之後也不變。

## 各指令

| 指令 | 有沒有 | ACP 上 | 回什麼 |
|---|---|---|---|
| /usage（別名 /quota） | 有，ACP 有列 | 能用，不叫模型 | 一則文字：`Context: 12849 / 1048576 tokens (1%)`、Total tokens（input、cached read、output、thinking）、額度（Gemini 與 Claude/GPT 各自的週限與五小時限） |
| /compact [訊息] | 有，ACP 有列 | 能用，會叫一次模型 | 沒有文字；result 帶 usage（這次 output 678 token，就是摘要）。下一輪 cachedRead 掉到 0，表示 prompt 前綴換了 |
| /goal <目標> | 有，ACP 有列 | 有列；ACP 上沒實跑（省額度） | `-p "/goal"` 不給目標時，模型回「要做什麼？」，結尾帶 `<!-- GOAL_CANCELLED -->`。文件寫的是「一路跑到目標驗證完成、中間不停」 |
| /status | **沒有這個指令**（官方指令表沒有） | 當文字交給模型 | 模型自己去跑 `git status`（用了 run_command 工具），回一段像樣的「狀態」，內容是編的 |
| /clear（別名 /new） | 只在互動畫面有 | 當文字交給模型 | 模型回「Conversation cleared.」，**其實沒清**：下一輪問暗號照樣答出 ZEBRA-77。session id 不變。`-p "/clear"` 會直接報錯，並說明 print 模式本來就是新對話 |
| /context | 只在互動畫面有 | 沒列；沒實跑 | `-p` 報錯：not available in print mode |

其他指令的完整清單看官方 https://antigravity.google/docs/cli/reference.md，約 55 個，大多是互動面板。

## /compact 的摘要在哪

- `brain/<sid>/.system_generated/logs/transcript.jsonl`：一行一步。`{"type":"CHECKPOINT","source":"SYSTEM","content":"# Resuming from a compaction ..."}`。內容依序是：使用者歷次要求的原文清單、`<summary>`（Task Overview、Done、Files Already Read、Code Map、Key Findings、Active Context、Commitments、Next Steps）、agy 自己的 RESUME RULES。transcript_full.jsonl 也有一份。
- `conversations/<sid>.db`：在 `steps` 表 step_type=23 那一列，`step_payload` 是 protobuf，`<summary>` 是明文。用 jsonl 讀比較容易。
- `session/load` 重播歷史時**不帶**摘要，只重播使用者與模型的訊息。log（`log/acp-server-*.log`）裡也沒有。
- 所以公司機器上的舊筆記（「compact 之後沒有摘要文字」）只說對了一半：回覆裡確實沒有，但摘要寫進了檔案。

## 自動 compact

- 有自動 compact，門檻用環境變數 `AGY_CLI_AUTO_COMPACT_OVERRIDE` 設（可以寫 token 數、`800K`、`0.5M`、`80%`）。changelog 說 `agy acp` 會照每個 session 的模型去算這個門檻。
- 沒找到能設門檻的 settings.json 鍵或 ACP 參數；沒有 flag；也沒找到關掉的開關（大概只能把門檻設到 100%，沒驗）。預設門檻是伺服器替每個模型決定的，只看得到互動畫面的 /context。ACP 的 `usage_update.size` 給的是模型原始窗口（1048576），不是門檻。
- 實測（門檻設 20000，hydrogen-low）：當 context 超過門檻，下一輪一開始就先做 compact，再回答。ACP 上**沒有專門的事件**，只會在回答之前多出一個 `usage_update`（turnUsage 的 output 651），transcript 裡多一行 CHECKPOINT。摘要格式跟手動的一樣。
- 這次的摘要把第一則要求的原文整段抄進去，太長，被截斷並註明「truncated due to hitting max length」。
- 門檻設太小（14000，比系統提示的 12k 大一點而已）時，每一輪都回 `⚠ agent executor error: ... maxMessageTokens must be positive, got 0`。單則提示比預算大時，回的是 `no messages fit within the context token budget`。**兩種錯誤都以 agent_message_chunk 文字送回，stopReason 仍是 end_turn**；ecaagy 會把它們當成正常答案，rc 0。出錯那則提示仍然留在歷史裡。

## usage 與 aos

- ACP 每叫一次模型就送一個 `usage_update {used, size, _meta.antigravity.turnUsage}`，`used` 就是目前的 context 大小。ecaagy.py 現在不讀這個事件。
- `session/prompt` 回的 `result.usage` 是這一輪所有模型呼叫加起來的量，不是 context 大小。argon 的 usage.jsonl 記的就是這個，例如 03:08 那輪 totalTokens 401730。
- /usage 文字也能拿到 context 大小，而且不叫模型，但得自己解析文字。

## 對 aos compact 在 agy eca 上的意思（選項，不裁）

1. 送 `/compact` → 讀 brain transcript.jsonl 最後一行 CHECKPOINT，拿來當 aos 的摘要。缺點：檔案格式沒有公開；Windows 版 agy 的檔案在 Windows 的家目錄；摘要裡有 agy 自己的套話；aos 改不了 agy 寫摘要用的提示。
2. 讓 agy 自己 compact（自動或 /compact），aos 不換歷史、只記一筆「發生過」：看 CHECKPOINT 或 usage_update 的 used 掉下來就知道。門檻用 `AGY_CLI_AUTO_COMPACT_OVERRIDE` 加在啟動 `agy acp` 的 env 上（ecaagy 每輪都重開 agy，所以每輪都會生效）。
3. aos 自己做摘要：用普通的一輪請模型寫摘要，再 `session/new` 開新 session，並換掉 session.json。不靠 agy 的 compact。/clear 在 ACP 上不能用，開新 session 只能靠 session/new。
4. 不管選哪條，順手修：讀 `usage_update.used` 當 context 大小；以「⚠ agent executor error」開頭的文字算失敗。

## 排除與沒做

- 沒在 ACP 上跑 /goal 與 /context：/goal 會一路跑到底；Gemini 週額度只剩 5%，而且活的 argon 也用這份額度。
- 測試用 gemini-4-hydrogen-low（Orchestrator 拿 Hydrogen 當執行者，看來是 flash 級），叫模型約 13 次，每次都是小提示。Gemini 週額度從 8% 掉到 5%。
- 留在 agy 資料夾的測試對話：20304fa2、34e87ce3、379ff270、a97bc0e1、264c9b84、0c4b7492，加上 `-p` 跑的那幾個。可以用 `agy conversations clean` 清，這次沒刪。
- 草稿與原始 log 在 `/tmp/claude-1000/s/671661597345/scratchpad/agy-slash-1219/`（acpx.py、s1～s6.jsonl）。
