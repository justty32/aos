這份是 agent 規範的實作檔：標準的 agent 預設的時間上限。

# agent：實作

← [agent](readme.md)

這個檔裡的規範都不要求：別的實作可以選別的數字。

## llm timeout

問模型一次的上限預設 300 秒。

## ask 等太久

沒給 `-t` 時，`ask` 最多等 600 秒。
