這檔是線 gpt-image-1215「三種 fsm」計畫第 1 分檔的分件：`llm-kernel` 怎麼改、認檔名的兩處、拆掉舊 `llm/litellm` 誰會受影響（從 01-三支llm 逐字搬來）。

← [01-三支llm](../01-三支llm.md)

## llm-kernel

- `llmksend.py` 第 52 行改成 `O.to_messages(req, media=oaimedia)`（多 import 一個模組）。有登記 `"media": ["image"]` 的模型照舊收圖，沒登記的照舊在 `llm-kernel` 擋下。conf 不用改。`MediaError.every` kernel 那邊不用，照舊只用 `n`、`why`。
- 跟 01 計畫一樣：assistant 那則帶圖改成補一則 user 交給模型；kernel 自己問上游的那條路不畫圖（01 計畫 llm kernel 第3條）。

## 認檔名的兩處要跟著改

`agentcompact.py` 第 8～10 行 `fresh_litellm` 與 `builtin/compact_auto` 第 22、26 行（fsm-fix 改過這支，但沒動這兩行），現在用「檔名是 `litellm` 而且帶 `--fresh`」判斷要不要壓縮。改成檔名以 `litellm-` 開頭。漏改的話 `--fresh` 的 fsm 會每輪白壓一次。

## 誰會受影響

- **公司這台的活樹**：9 份 `save.json` 的 llm 全是 `eca-llm`，沒有一隻指著 `llm/litellm`。換版後沒有東西壞。
- **家機**：沒查。換版前由窗口查 `run` 底下 `save.json` 的 llm 檔名，指著舊 `litellm` 的換成看圖那支（審查必修 8；換成哪個路徑待重排）。
- repo 裡寫到舊檔名的：原型 `README.md` 第 81（fsm-fix 剛加了字，照新的那份改）、142、192、252 行、`docs/自己定的.md` 第 217 行；`thinking/2026-12/15/fsm-try-1215/README.md` 第 57～76 行「怎麼起一隻 fsm agent」整段換成一行 `kernel exec … src/fsm-text`。`docs/` 裡當時的紀錄不改。
- `fake-llm` 不拆（`--no-media`＝純文字、不帶＝看圖、`drawpic`＝生圖）。
