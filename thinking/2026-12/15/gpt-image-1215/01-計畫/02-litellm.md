這檔是線 gpt-image-1215 計畫的第 2 分檔：`llm/litellm` 怎麼改（兩條路並存、什麼時候走哪條、逐項影響）、模型怎麼決定要畫、我自己對 proxy 對過的三次（在分件；02 審過、必修已改進來；程式沒動）。

← [計畫入口](../01-計畫.md)

## 結論

- **兩條並存，不整個換**。llm 那行**沒帶 `--image-gen`**：照舊打 `/v1/chat/completions`；**history 裡沒有 assistant 的圖時**，送出的請求與成功的回覆逐位元組不變。**帶了**才改打同一個 proxy 的 `/v1/responses`，並把生圖工具交給模型。
- **不帶旗標也會變的兩處**（審查必修 1）：`USAGE` 那串（參數錯時印的字）多一個旗標；`oailib.to_messages` 的 assistant 帶圖分支（現在丟 `MediaError`）改成補一則 user——這支 `llm-kernel` 也用，所以 kernel 自己問上游的那條路也跟著變（見下表最後一列）。
- **預設關**。開法用現成的機制：`aos req X agent llm set <litellm 的絕對路徑> --model M --image-gen`（agent 第14條：換參數就是同一路徑換參數）；關就是再 set 一次不帶它。不加新的 agent 指令或設定檔。
- 為什麼不整個換：現在靠 chat 那條路在跑的東西（各隻 fsm agent、`deepseek-`／`gpt-` 開頭的模型、`llm-kernel` 自己問上游）我沒辦法在這次的額度內全部重驗；非 chatgpt 的模型在 proxy 的 `/v1/responses` 上通不通也沒試過。並存的代價只是 `oailib.py` 多一組轉換函式。
- 為什麼預設關：一張圖吃 3～5 倍文字回合的額度（官方）；而且**光是開著，每次問模型就多約兩千多個 input token**（[實測](02-litellm/01-三次實測.md) 2：3980 對 1740）。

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

收：`output[]` 逐項看。`message` 的 `output_text` 接成 `text`；`function_call` 變 `calls`（id 用 `call_id`）；`image_generation_call` 有 `result` 的，解 base64、看檔頭認種類、寫成檔、進 `media`；`reasoning` 與不認得的項不理。`image_generation_call` 沒有 `result`（被拒、畫到一半失敗）而有字時，字後面加一行英文 `[litellm: the picture was not made: image_generation_call status <status>: <上游原文前 200 字>]`（審查必修 7）。

`usage`：`in`＝`input_tokens`、`out`＝`output_tokens`、`cached`／`cache_read`＝`input_tokens_details.cached_tokens`（鍵名照舊）。**畫圖另算的那一份（`tool_usage.image_gen` 的 input、output）加進 `in`、`out`**：不取新鍵名，`agent tokens` 才看得到畫圖花的（實測 2：主體 out 68、畫圖另有 515，不加就漏掉大半）。

圖檔放哪（審查必修 2）：系統暫存夾底下 `aos-litellm-media-<uid>`。

- **每次被叫都清**裡面超過一小時的檔，帶不帶 `--image-gen` 都清（不影響送出的位元組；關掉旗標後才不會一直留著）。
- 夾不在就建、權限 0700；已經在的要查擁有者是自己、權限 0700、不是連結，不對就不用、回 1（`litellm: the picture folder … is not ours`）。
- 檔名用 `mkstemp` 取，好幾隻同時在跑也不撞。
- 新路**所有**失敗訊息都帶上游原文（`status`、`error.code`、`error.message`、前 500 字）。

## 逐項：會不會弄壞現在能用的

| 項目 | 不帶 `--image-gen` | 帶 `--image-gen` |
|---|---|---|
| 送出的請求 | history 沒有 assistant 的圖時，跟現在逐位元組相同（施工要用假伺服器比對，見 04） | 新路 |
| `USAGE`（參數錯時印的字） | 多一個 `--image-gen` | 同左 |
| 工具呼叫 | 不變 | 實測 1、2 通（歷史裡的一來一回、模型新發的 call、跟生圖工具並列） |
| 串流 | 現在就沒用串流，不變 | 一樣不用；一張圖 14～30 秒，整個等完才回 |
| usage | 不變 | 鍵名不變，數字多了畫圖那份 |
| 收圖（user 的圖） | 不變 | 改用 `input_image`（調查 C、實測 3 通） |
| 錯誤碼 | 不變 | 同一套：連不上、HTTP 非 200、回的看不懂都是 1；參數、模型名、白名單是 2；不用 3 |
| 白名單前綴、`--models`、`--fresh`、`--timeout` | 不變 | 不變（同一段程式，在分路之前） |
| 逾時 | 預設 120 秒不變 | 預設不改；文件寫具體例子 `llm set <litellm> --model M --image-gen --timeout 300`（agent 自己的上限預設 300 秒，第67條） |
| assistant 那則帶圖 | **會變**：`to_messages` 現在丟 `MediaError`（only a user entry can），改成補一則帶 `image_url` 的 user。這種則以前不存在，所以舊對話不受影響；`llm-kernel` 自己問上游也走這支，一起變 | 新函式 `to_resp_input` |

`llm-kernel`：它 import 同一份 `oailib.py`，只用 `to_messages`、`to_tools`、`from_reply`。這三支除了上面「assistant 那則帶圖」那一個分支，一行都不動；新的轉換是另外三支新函式（`to_resp_input`、`to_resp_tools`、`from_resp`），它不叫。kernel 程式本身不改。

**什麼時候收成一條**（審查裁定 2）：(a) fsm-try 的 1、2a、3a、5b 在 `/v1/responses` 上跑過、結果一樣；(b) 登記中的每一家前綴（`deepseek-` 等）在 proxy 的 `/v1/responses` 上都通。兩條都過才收；收了 `--image-gen` 仍是開關。

檔案大小：`oailib.py` 114 行，加約 110 行；`llm/litellm` 139 行，加約 45 行；都在三百行內，不用新檔。

## 分件

| 分件 | 涵蓋 |
|---|---|
| [01-三次實測](02-litellm/01-三次實測.md) | 我自己對過的（12-15 14:09～14:11，3 次，用掉 2 張圖）：三次送什麼、結果、對出來與沒對到的 |
