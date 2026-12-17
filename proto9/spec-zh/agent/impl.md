這份是 agent 規範的實作檔：標準的 agent 預設的時間上限、status 第一行之後寫什麼、怎麼叫工具、為了被切斷什麼時候存、起來時丟掉哪些繼承來的環境變數。

# agent：實作

← [agent](readme.md)

這個檔裡的規範都不要求：別的實作可以選別的數字、別的行、別的做法。

## llm timeout

問模型一次的上限預設 300 秒。

## ask 等太久

沒給 `-t` 時，`ask` 最多等 600 秒。

## agent status

第一行之後照這個順序：

- `compacting`：擴充 compact 正在寫摘要時。
- `waiting: <ids> (…)`：有一輪停下、那幾句要跟下一句話一起送給模型時。
- `parked: <ids> (…)`：每個擱著的輪一行。
- `warning: …` 幾行。

這些行裡的原因縮成一行、最多 300 字。已經列著的警告不再加一次；只留最後 10 句，不會自己清掉。

## 叫工具

- 一支工具最多跑 300 秒，不能改。時間到就連同它起的全部一起殺掉，模型拿到的結果是 `error (exit 124): timed out after 300 s`。
- 工具失敗時給模型的結果是 `error (exit N): ` 接它的 stdout。
- 工具的 stderr 不給模型（aos規範/llm 的「結果只算 stdout」沒說它去哪）。它接到一個暫存檔；叫完在 `X/log` 寫一行 `tool <名>: N bytes on stderr, not given to the model …`，再把那個檔丟掉。工具要讓人看到錯誤，就印到 stdout。
- 驗 inputSchema 只認這幾個關鍵字：`type`（一個或一串）、`enum`、`const`、`properties`、`required`、`additionalProperties`（false 或一個 schema）、`items`、`minimum`、`maximum`、`minLength`、`maxLength`、`minItems`、`maxItems`。其他的不看。

## 被切斷

一輪裡每一步做完就存一次本體：一輪開始時（ids 定了、那幾句進了 history）、途中有新的話收進來時、模型回了帶 calls 的那則之後、每個工具結果進 history 之後。所以跑到一半被切斷的工具，history 裡有它的 call、沒有結果，跟正常停下時一樣。

`X/log` 那一行寫 `the round <ids> was running when the agent was cut off: it waits …`，結尾說它是等下一句話還是照舊擱著。

## 繼承來的環境變數丟掉

agent 一起來就把繼承來的 `AOS_AGENT_SELF`、`AOS_PROC_SELF`、`AOS_HOOK_EVENT`、`AOS_KERNEL` 拿掉，給工具、hook、llm 的只有它自己的。所以跑一次性 `S agent ask` 的 hook 不會把自己的值傳下去。
