這份是 llm 介面的實作檔：標準實作自己出的幾支 llm，直接對接上游的三支、它們的旗標、圖寫在哪、測試用的兩支認的名字，與人來當 agent 時用的 llm `human-llm`。

# llm：實作

← [llm](readme.md)

這個檔裡的規範都不要求：別的實作可以出別的 llm、取別的名字、收別的旗標。

「argv：用哪個模型」「stdin 可以多帶別的鍵」見主線；「回的圖是 llm 寫的檔」「要畫沒畫成」見支線 image-gen。程式都在 `$AOS_HOME/lib/agent-1207/`。

## 直接對接上游的三支

三支都是程式，對接的是 OpenAI API 這種格式的端點。程式名的 `openai` 指這個格式，不指哪一家服務：後面是誰，只看起的人給的網址與金鑰，換一家同格式的不用改程式。

| 程式 | 哪一層 | 用的端點 |
|---|---|---|
| `llm/openai-text` | 純文字 | chat completions |
| `llm/openai-image` | 給圖 | chat completions |
| `llm/openai-image-gen` | 生圖，也收圖 | Responses，每次都帶它的生圖工具 |

- `openai-text` 裡沒有讀圖、轉圖的程式：history 有圖就照主線「stdin 可以多帶別的鍵」回 2。
- 只有 chat completions 端點的服務接得了前兩支，接不了生圖那支。
- 不做別種生圖的端點。

## 直連的旗標

| 旗標 | 是什麼 |
|---|---|
| `--url <端點>` | 必填，沒有預設。整個端點的網址，程式不替它接路徑 |
| `--model <名字>` | 必填，上游的真名 |
| `--key-file <檔>` | 金鑰在這個檔，權限只給自己 |
| `--key-env <變數名>` | 金鑰在這個環境變數 |
| `--fresh` | 只送這一輪的話：每一輪是一段新對話 |
| `--effort`、`--temperature`、`--max-tokens`、`--timeout` | 思考程度、取樣、最多吐多少、最多等幾秒 |

- 兩個金鑰旗標都沒給，就不送金鑰。指的檔讀不到、權限太開、變數不在：返回碼 2，不印金鑰。
- 印出去的字裡跟金鑰一樣的字串換成 `***`。
- 連線最多等 10 秒，跟 `--timeout`（等回答）分開算。
- 上游說太快了：有它給的等待秒數就照印，沒有就不猜。

## argv：用哪個模型

- 直連的三支：`--model` 的名字原樣交給上游；上游不認得，回它的錯。
- 測試用的 `fake-llm` 只認 `fake`，`human-llm` 只認 `human`：可以不給；給了別的名字，返回碼 2。

## 回的圖是 llm 寫的檔

`openai-image-gen` 把圖寫在系統暫存夾底下的 `aos-openai-media-<uid>/`，先寫暫存名、寫完改名。每次被叫時清掉超過一小時的。

## 要畫沒畫成

- 上游回的是網址而不是圖的內容：不下載，算沒畫成。
- 生圖工具的用量不加進回覆 `"usage"` 的 `in`、`out`，原樣放在 `"usage"` 的另一個鍵。

## human-llm

`human-llm --mode ack|park [--desk <夾>]` 是人來當的 agent 用的 llm：沒有模型，人用寄信答。出廠的原始碼夾 `human` 用它。

- `ack`（出廠預設）每一輪馬上回一句固定的英文：這是人、話收到了、回覆會用寄信回來。
- `park` 把那一輪放上桌面，成為 `pending/<ids 用 + 接起來>.json`，返回 3，agent 就把它擱著。`answer/<同一個鍵>` 在時，把它印成回答，再搬到 `done/`。桌面預設是 `$AOS_AGENT_SELF/human-desk`，所以那隻 agent 要帶 llm-self。
- 小幫手 `hu`（`X=<根基> hu …` 或 `hu -x <根基> …`）包人最常打的幾件：`wait`（擱著等你的輪與新信）、`answer <id> <字>`（寫答案再 `agent ctl retry`）、`cancel <id>`（`agent ctl cancel` 再拿下桌面）、`mode ack|park`（`agent llm set`；停了再起照舊）。沒經 `hu` 就被 cancel 的輪，下一次 `hu wait` 時拿下桌面。
