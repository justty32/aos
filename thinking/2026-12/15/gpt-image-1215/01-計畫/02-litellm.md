這檔是線 gpt-image-1215 計畫的第 2 分檔：`llm/litellm` 怎麼改（兩條路並存、什麼時候走哪條、逐項影響）、模型怎麼決定要畫、我自己對 proxy 對過的三次（待審，程式沒動）。

← [計畫入口](../01-計畫.md)

## 結論

- **兩條並存，不整個換**。llm 那行**沒帶 `--image-gen`：一個位元組都不變**，照舊打 `/v1/chat/completions`。**帶了**才改打同一個 proxy 的 `/v1/responses`，並把生圖工具交給模型。
- **預設關**。開法用現成的機制：`aos req X agent llm set <litellm 的絕對路徑> --model M --image-gen`（agent 第14條：換參數就是同一路徑換參數）；關就是再 set 一次不帶它。不加新的 agent 指令或設定檔。
- 為什麼不整個換：現在靠 chat 那條路在跑的東西（各隻 fsm agent、`deepseek-`／`gpt-` 開頭的模型、`llm-kernel` 自己問上游）我沒辦法在這次的額度內全部重驗；非 chatgpt 的模型在 proxy 的 `/v1/responses` 上通不通也沒試過。並存的代價只是 `oailib.py` 多一組轉換函式。
- 為什麼預設關：一張圖吃 3～5 倍文字回合的額度（官方）；而且**光是開著，每次問模型就多約兩千多個 input token**（下面實測 2：3980 對 1740）。

## 帶 `--image-gen` 時怎麼送、怎麼收

位址：把 `--url` 結尾的 `/chat/completions` 換成 `/responses`（同現有 `models_url` 的做法）。

| 我們的 | 送成 |
|---|---|
| `system` | `input` 第一項 `{"role":"system","content":[{"type":"input_text",…}]}`（實測 3 有照做；`instructions` 欄沒驗出來，不用） |
| user 的字、圖 | `{"role":"user","content":[input_text, input_image（data URL）…]}`，先字後圖 |
| assistant 的字 | `{"role":"assistant","content":[{"type":"output_text",…}]}` |
| assistant 的 `calls` | 一個 call 一項 `{"type":"function_call","call_id","name","arguments"}` |
| tool 那則 | `{"type":"function_call_output","call_id","output"}`；對不上 call 的、沒有結果的 call，照 `to_messages` 現在的補法 |
| **assistant 的 `media`** | 那一則的 calls 都收尾之後，補一則 user：`[picture k of n made by the assistant in the reply above]` 加 `input_image`（實測 3：模型認得、回 `action: edit`） |
| `tools` | `{"type":"function","name","description","parameters","strict":false}`（不寫 `strict` 上游會自己改成 true 並改 schema，實測 1） |
| 生圖工具 | `{"type":"image_generation","output_format":"png"}`，**只在 stdin 有 `"round"` 時給**（寫摘要那次沒有 round，不給，免得壓縮時畫圖） |
| `--effort` / `--temperature` / `--max-tokens` | `reasoning.effort` / `temperature` / `max_output_tokens` |

收：`output[]` 逐項看。`message` 的 `output_text` 接成 `text`；`function_call` 變 `calls`（id 用 `call_id`）；`image_generation_call` 有 `result` 的，解 base64、看檔頭認種類、寫成檔、進 `media`；`reasoning` 與不認得的項不理。

`usage`：`in`＝`input_tokens`、`out`＝`output_tokens`、`cached`／`cache_read`＝`input_tokens_details.cached_tokens`（鍵名照舊）。**畫圖另算的那一份（`tool_usage.image_gen` 的 input、output）加進 `in`、`out`**：不取新鍵名，`agent tokens` 才看得到畫圖花的（實測 2：主體 out 68、畫圖另有 515，不加就漏掉大半）。

圖檔放哪：系統暫存夾底下 litellm 自己的一個夾（名字見入口的新名字表），權限 0700；每次被叫先清掉裡面超過一小時的檔。

## 逐項：會不會弄壞現在能用的

| 項目 | 不帶 `--image-gen` | 帶 `--image-gen` |
|---|---|---|
| 送出的請求 | 跟現在逐位元組相同（施工要用假伺服器比對，見 04） | 新路 |
| 工具呼叫 | 不變 | 實測 1、2 通（歷史裡的一來一回、模型新發的 call、跟生圖工具並列） |
| 串流 | 現在就沒用串流，不變 | 一樣不用；一張圖 14～30 秒，整個等完才回 |
| usage | 不變 | 鍵名不變，數字多了畫圖那份 |
| 收圖（user 的圖） | 不變 | 改用 `input_image`（調查 C、實測 3 通） |
| 錯誤碼 | 不變 | 同一套：連不上、HTTP 非 200、回的看不懂都是 1；參數、模型名、白名單是 2；不用 3 |
| 白名單前綴、`--models`、`--fresh`、`--timeout` | 不變 | 不變（同一段程式，在分路之前） |
| 逾時 | 預設 120 秒不變 | 預設不改；文件寫「畫複雜的圖可能超過兩分鐘，要就加 `--timeout 300`」（agent 自己的上限預設 300 秒，第67條） |
| assistant 那則帶圖 | **唯一會變的地方**：`to_messages` 現在丟 `MediaError`（only a user entry can），改成補一則帶 `image_url` 的 user。這種則以前不存在，所以舊對話不受影響 | 同左（新函式） |

`llm-kernel`：它 import 同一份 `oailib.py`，只用 `to_messages`、`to_tools`、`from_reply`。這三支除了上面「assistant 那則帶圖」那一個分支，一行都不動；新的轉換是另外三支新函式，它不叫。kernel 程式本身不改。

檔案大小：`oailib.py` 114 行，加約 110 行；`llm/litellm` 139 行，加約 45 行；都在三百行內，不用新檔。

## 我自己對過的（12-15 14:09～14:11，3 次，用掉 2 張圖）

模型 `chatgpt-gpt-astra`，都打 proxy 的 `/v1/responses`，提示詞是幾何圖形。

| # | 送什麼 | 結果 |
|---|---|---|
| 1 | 歷史裡一組 `function_call`＋`function_call_output`、一支函式工具，請它再叫一次；不帶生圖工具 | 200，2.0 秒，回一項 `function_call`（`call_id`、`name`、`arguments`）。usage：`input_tokens` 1740、`output_tokens` 13、`input_tokens_details.cached_tokens`。沒寫 `strict` 的工具被改成 `strict: true`、schema 被加上 `additionalProperties: false` |
| 2 | 函式工具（`strict:false`）＋`image_generation`（png），請它畫白底藍圓再說一句 | 200，18.1 秒。`image_generation_call`：`action: generate`、png 1254×1254、998 KB、`quality: low`；**`message` 的字是空的**（沒說那一句）。`input_tokens` 3980、`output_tokens` 68；`tool_usage.image_gen` 另有 input 36、output 515 |
| 3 | `input` 第一項 system（要它每句以某個字結尾）、user 要畫、assistant 一句、**一則 user 帶實測 2 那張圖（`input_image`）並寫明是它上一則畫的**、user 請它把圓改紅；工具同 2、要 jpeg | 200，20.5 秒。`action: edit`、jpeg 1254×1254、64 KB，中心點是紅的、四角白的；字只有 system 要的那個結尾字（system 有照做，但它畫完幾乎不說話）。`input_tokens` 5963 |

對出來、跟調查不同或調查沒有的：

- 生圖工具跟函式工具可以並列（調查只試過單獨）。
- 模型畫完多半不說話，`text` 會是空的——所以介面要准「有圖時 text 可以是空的」，印給人看的那一行路徑不能省。
- 一張 1254×1254 的圖留在歷史裡，之後每次問模型多約兩千個 input token（5963 對 3980），直到被壓縮或 `history rm`。

沒對到、只能照程式防著的：內容被拒長什麼樣、額度用完長什麼樣、非 chatgpt 的模型走 `/v1/responses`、一次回多張。
