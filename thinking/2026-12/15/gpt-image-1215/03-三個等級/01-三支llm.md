這檔是線 gpt-image-1215「三種 fsm」計畫的第 1 分檔：三支 llm 各做什麼、打 proxy 的哪個介面、收到自己不收的東西怎麼表態、共用的程式怎麼切、`llm-kernel` 與現有 `llm/litellm` 怎麼辦（只擬計畫，程式沒動）。

← [入口](../03-三個等級.md)

## 結論

- 現在的 `llm/litellm` **拆掉**，換成同一夾裡的三支：`llm/litellm-text`、`llm/litellm-image`、`llm/litellm-image-gen`。舊檔名不留（原型不寫遷移）。
- 前兩支打 proxy 的 `/v1/chat/completions`（fsm-try 約 65 次都走這條，穩）；第三支打 `/v1/responses`（調查的 E：chat 那條會把模型畫的圖丟掉，只有這條拿得到）。
- 純文字那支**沒有讀圖、轉圖、寫圖的程式**，也不 import 有這些的模組。它只有一段四行的「這則帶圖，我不收」：這是 llm介面第8條（不准偷偷丟掉）要的表態，不是處理圖。
- `llm-kernel` 的程式改兩行（多 import 一個模組、多傳一個參數），行為不變。

## 三支各是什麼

| | `litellm-text` | `litellm-image` | `litellm-image-gen` |
|---|---|---|---|
| 一句話 | 只有字與工具呼叫 | 字、工具、看圖 | 字、工具、看圖、畫圖 |
| proxy 介面 | `/v1/chat/completions` | `/v1/chat/completions` | `/v1/responses`，帶工具 `{"type":"image_generation","output_format":"png"}` |
| history 裡 user 那則帶 `media` | 不收：返回碼 1 | 交給模型（data URL，跟現在一樣） | 交給模型（`input_image`） |
| history 裡 assistant 那則帶 `media`（模型先前畫的） | 不收：返回碼 1 | 交給模型：緊跟在那一則後面補一則 user，寫明是上一則回覆的圖（01-介面與條文 第8條改後的字） | 同左（實測 3 通，模型回 `action: edit`） |
| 回覆帶 `media` | 不會 | 不會 | 會：圖寫成檔、回路徑（llm介面第4條改後） |
| `--timeout` 預設 | 120 秒（照舊） | 120 秒 | 300 秒（一張 14～30 秒，複雜的更久） |

三支共用的參數與白名單 `AOS_LITELLM_ALLOW` 照現在（`--model` 必給）。`--url` 給的仍是 chat completions 的位址，第三支自己把結尾換成 `/responses`（同現有 `models_url` 的做法），三支的 `--url` 才能寫同一個值。

**`--image-gen` 這個旗標不用了**：要不要畫圖由「用哪一支」決定，不再是同一支的開關。寫摘要那次（stdin 沒有 `"round"`）第三支不給生圖工具，照 01 計畫。

## 純文字那支收到圖：怎麼表態

返回碼 1、不送 proxy，stdout 一行英文，**把帶圖的每一則都列出來**（fsm-try 毛病 2：現在一次只報第一則，要試好幾次）：

```
litellm-text: this llm takes no pictures; history entries 1, 7, 13 carry pictures. Use litellm-image (X agent llm set ...) or take the pictures off (X agent ext rm image).
```

agent 收到非 0 就是第14、66條的沒問成，不另開機制。兩條出路見 [03](03-三種範本與升降.md) 的降等。

## 程式怎麼切

現在：`oailib.py` 114 行（三支轉換，圖的那段 `user_content`、`MIMES`、base64 混在裡面）、`llm/litellm` 139 行。

| 檔 | 放什麼 | 預估行數 | 誰用 |
|---|---|---|---|
| `oailib.py`（改） | chat completions 的字與工具：`to_messages(req, pics=None)`、`to_tools`、`from_reply`。圖的程式全搬走。`to_messages` 碰到帶 `media` 的則：沒給 `pics` 就丟 `MediaError`（帶全部則的號碼）；給了就叫它 | 約 95 | 三支都用、`llm-kernel` |
| `oaipic.py`（新） | chat 那條路的圖：`MIMES`、`user_parts`（現在的 `user_content` 原樣搬來）、`after_assistant`（模型畫的圖補成一則 user） | 約 60 | `litellm-image`、`llm-kernel` |
| `oairesp.py`（新） | `/v1/responses` 的三支轉換 `to_resp_input`、`to_resp_tools`、`from_resp`（審查定案的名字），usage 把畫圖那份加進 `in`、`out` | 約 150 | 只有 `litellm-image-gen` |
| `oaicli.py`（新） | 三支共用的命令列與送出：參數、白名單、`--models`、`--fresh`、讀 stdin、POST、HTTP 錯誤的字（從現在的 `llm/litellm` 原樣搬來） | 約 125 | 三支 |
| `llm/litellm-text`（新） | 叫 `oaicli`，轉換用 `oailib`，不給 `pics` | 約 40 | |
| `llm/litellm-image`（新） | 同上，`pics=oaipic` | 約 40 | |
| `llm/litellm-image-gen`（新） | 叫 `oaicli`，轉換用 `oairesp`；放圖的夾與清法 | 約 95 | |
| `llm/litellm` | 刪 | — | |

都在三百行內。查法：`litellm-text` 與它 import 的 `oailib.py`、`oaicli.py` 三個檔裡沒有 `base64`、沒有讀圖檔，講到圖的只剩 `to_messages` 那一處判斷與錯誤訊息。

**沿用審查必修**：

- 必修 1（位元組不變要說實話）：`litellm-image` 送出的請求與成功的回覆，在 history 沒有 assistant 的圖時，跟現在的 `llm/litellm` 逐位元組相同；`litellm-text` 在 history 完全沒有圖時也相同。會變的：`USAGE` 那串（程式名）、assistant 帶圖那個分支。用假伺服器對 HEAD 的舊檔比。
- 必修 2（清法）：夾名照用 `aos-litellm-media-<uid>`；0700、查擁有者與不是連結、`mkstemp`、回覆後至少留一小時。**改一處**：原本「帶不帶旗標每次被叫都清」，現在只有 `litellm-image-gen` 被叫時清（另兩支沒有圖的程式，不碰那個夾）。後果：一隻 agent 降等之後，它最後畫的幾張會留在暫存夾，直到同一個帳號下次有人叫 `litellm-image-gen` 或重開機。
- 必修 7（沒畫成要說出來）、新路所有失敗訊息帶上游原文：照用，在 `litellm-image-gen`。

## 順手修的兩條（都在要搬的那幾行上）

- fsm-try 毛病 3：proxy 用 HTTP 200 回錯誤時，三支都印 `the proxy answered with an error: <error.message>`，真的看不懂才印 `not a chat completions reply`（寫在 `oaicli.py`）。
- fsm-try 毛病 4：回覆被截斷（chat 的 `finish_reason` 是 `length`；responses 的 `status` 是 `incomplete`）時，字後面加一行 `[litellm-text: the reply was cut off: <原因>]`。這台 proxy 造不出截斷，只能用假伺服器驗。

## llm-kernel

- `llmksend.py` 的 `ask_openai` 改兩行：`import oaipic`、`O.to_messages(req, pics=oaipic)`。有登記 `"media": ["image"]` 的模型照舊收圖，沒登記的照舊在 `llm-kernel` 第 107 行擋下。conf 不用改。
- 跟 01 計畫一樣會變的一處：assistant 那則帶圖，原本丟錯，改成補一則 user 交給模型。
- kernel 自己問上游的那條路不畫圖。要經 kernel 畫圖，是把 `litellm-image-gen` 登記成那個模型的 `llm`，回覆的 `media` 原樣交回（01 計畫 llm kernel 第3條改後的字）。

## 還有兩處認檔名的要跟著改

`agentcompact.py` 第 8～10 行 `fresh_litellm` 與 `builtin/compact_auto` 第 26 行，現在用「檔名是 `litellm` 而且帶 `--fresh`」判斷要不要壓縮。改成檔名以 `litellm-` 開頭。漏改的話 `--fresh` 的 fsm 會每輪白壓一次。

## 誰會受影響

- **公司這台的活樹**：`~/aos9/run` 底下 9 份 `save.json` 的 llm 全是 `eca-llm`，沒有一隻指著 `llm/litellm`；`run`、`persist`、`conf` 裡也沒有檔寫到這個路徑。換版後沒有東西壞。
- **家機**：沒查（這台看不到）。有指著 `lib/agent-1207/llm/litellm` 的 agent 的話，換版後它每句回「llm 跑不起來」，處理是一行 `X agent llm set $AOS_HOME/lib/agent-1207/llm/litellm-image --model <M>`（`litellm-image` 就是現在那支的行為）。
- 安裝佈局第15條：指進 `$AOS_HOME` 的路徑算介面，改名要重做用到它的樹。這次是明知改名，上面兩點要寫進換版單。
- repo 裡寫到舊檔名的：原型 `README.md` 第 81、142、192、252 行、`docs/自己定的.md` 第 217 行，施工時改；`docs/` 裡當時的紀錄不改。
- `fake-llm` 不拆：測試用的，`--no-media` 就是「純文字」、不帶就是「看圖」、測試字 `drawpic` 就是「生圖」。
