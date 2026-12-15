這檔是線 gpt-image-1215「三種 fsm」計畫的第 1 分檔：三支 llm 各做什麼、打 proxy 的哪個介面、收到自己不收的東西怎麼表態、共用的程式怎麼切、`llm-kernel` 與現有 `llm/litellm` 怎麼辦（已照審查 04 必修改過；只擬計畫，程式沒動）。

← [入口](../03-三個等級.md)

## 結論

> **待重排**：使用者 12-15「對，走 llm kernel，派人去查實再重排」——範本改指 llm kernel 的 preset、模型名只在 llm kernel 的設定；這一節的內容以重排後的為準。

- 現在的 `llm/litellm` **拆掉**，換成同一夾裡的三支：`llm/litellm-text`、`llm/litellm-image`、`llm/litellm-image-gen`。舊檔名不留（原型不寫遷移）。
- 前兩支打 proxy 的 `/v1/chat/completions`（fsm-try 約 65 次都走這條，穩）；第三支打 `/v1/responses`（調查的 E：chat 那條會把模型畫的圖丟掉，只有這條拿得到）。
- 純文字那支**沒有讀圖、轉圖、寫圖的程式**，也不 import 有這些的模組。它只有一段「這則帶圖，我不收」：這是 llm介面第8條（不准偷偷丟掉）要的表態，放在三支共用的 `oailib.to_messages`，只有一份字。
- 今天下午 fsm-fix（commit `09675ef5e`）在 `llm/litellm`、`oailib.py` 修好的東西，搬家時**原樣帶著**，不另寫。

## 三支各是什麼

| | `litellm-text` | `litellm-image` | `litellm-image-gen` |
|---|---|---|---|
| 一句話 | 只有字與工具呼叫 | 字、工具、看圖 | 字、工具、看圖、畫圖 |
| proxy 介面 | `/v1/chat/completions` | `/v1/chat/completions` | `/v1/responses`，帶工具 `{"type":"image_generation","output_format":"png"}` |
| history 裡 user 那則帶 `media` | 不收：返回碼 1 | 交給模型（data URL，跟現在一樣） | 交給模型（`input_image`） |
| history 裡 assistant 那則帶 `media`（模型先前畫的） | 不收：返回碼 1 | 交給模型：緊跟在那一則後面補一則 user，寫明是上一則回覆的圖（01-介面與條文 第8條改後的字） | 同左（實測 3 通，模型回 `action: edit`） |
| 回覆帶 `media` | 不會 | 不會 | 會：圖寫成檔、回路徑（llm介面第4條改後） |
| `--timeout` 預設 | 120 秒（照舊） | 120 秒 | 300 秒（一張 14～30 秒，複雜的更久） |

三支共用的參數與白名單 `AOS_LITELLM_ALLOW` 照現在（`--model` 必給）；連線 10 秒上限（fsm-fix 毛病 7）三支都有。`--url` 給的仍是 chat completions 的位址，第三支自己把結尾換成 `/responses`（同現有 `models_url` 的做法），三支的 `--url` 才能寫同一個值。

**`--image-gen` 這個旗標不用了**：要不要畫圖由「用哪一支」決定。寫摘要那次（stdin 沒有 `"round"`）第三支不給生圖工具，照 01 計畫。

## 卡住時的出路：照原因分，一件事一條路（審查必修 3）

| 原因 | 誰說 | 出路 |
|---|---|---|
| 某張圖壞了、被模型拒、抄本讀不到 | `litellm-image`、`litellm-image-gen`（fsm-fix 的 `media_note` 與「讀不到」那段，照現在 `llm/litellm` 的字搬） | `history rm N`，從大號開始；停著的那輪用 `ctl cancel` |
| 這支 llm 根本不收圖（`litellm-text`、`fake-llm --no-media`、webchat、kernel 裡沒登記 `image` 的模型） | `litellm-text` 等 | `X agent ext rm image`（拿掉全部的圖），或換成收圖的 llm |

`litellm-text` 收到帶圖的 history：返回碼 1、不送 proxy，stdout 一行英文，把帶圖的每一則都列出來：

```
litellm-text: this llm takes no pictures; history entries 1, 7, 13 carry pictures. Use litellm-image (X agent llm set ...) or take the pictures off (X agent ext rm image).
```

agent 收到非 0 就是第14、66條的沒問成。這句寫了 agent 的指令，原型先接受（審查設計問題第 2 點）。

## 程式怎麼切

> **待重排**：使用者 12-15「對，走 llm kernel，派人去查實再重排」——範本改指 llm kernel 的 preset、模型名只在 llm kernel 的設定；這一節的內容以重排後的為準。

現況（fsm-fix 交件後的 HEAD）：`oailib.py` 122 行、`llm/litellm` 188 行。

| 檔 | 放什麼 | 預估行數 | 誰用 |
|---|---|---|---|
| `oailib.py`（改） | chat completions 的字與工具：`to_messages(req, media=None)`、`to_tools`、`from_reply`、`MediaError`（含 fsm-fix 加的 `every`）。`to_messages` 碰到帶 `media` 的則：沒給 `media` 模組就收齊每一則、丟 `MediaError`；給了就叫它 | 約 100 | 三支、`llm-kernel` |
| `oaimedia.py`（新） | chat 那條路的圖：`MIMES`、`user_parts`（現在的 `user_content` 原樣搬來）、`after_assistant`（模型畫的圖補成一則 user）、`media_note`（fsm-fix：送了圖而失敗時說是哪幾則、怎麼拿掉、代理冷卻約 5 秒） | 約 75 | `litellm-image`、`litellm-image-gen`、`llm-kernel` |
| `oaicli.py`（新） | 三支共用的命令列與送出：參數、白名單、`--models`、`--fresh`、讀 stdin、`QuickConn`／`CONNECT_TIMEOUT`、POST、HTTP 錯誤與 HTTP 200 錯誤物件的字（fsm-fix 毛病 3、7，從現在的 `llm/litellm` 原樣搬來） | 約 165 | 三支 |
| `llm/litellm-text`（新） | 叫 `oaicli`，轉換用 `oailib`，不給 `media` | 約 40 | |
| `llm/litellm-image`（新） | 同上，`media=oaimedia`；讀不到的則那段訊息照現在的字 | 約 45 | |
| `llm/litellm-image-gen`（新） | 叫 `oaicli`、`oaimedia`；`/v1/responses` 的三支轉換 `to_resp_input`、`to_resp_tools`、`from_resp` **直接寫在這支裡**（審查必修 5，只有它用）；放圖的夾與清法 | 約 245（超過 300 才拆，拆了回報） | |
| `llm/litellm` | 刪 | — | |

查法：`litellm-text` 與它 import 的 `oailib.py`、`oaicli.py` 裡沒有 `base64`、沒有讀圖檔，講到圖的只剩 `to_messages` 那一處判斷與錯誤訊息。

**沿用審查 02 必修，比對基準改了**（審查 04 必修 2）：

- 位元組不變要說實話：`litellm-image` 送出的請求與成功的回覆，在 history 沒有 assistant 的圖時，跟 **fsm-fix 交件後的 HEAD**（`09675ef5e` 之後）的 `llm/litellm` 逐位元組相同；`litellm-text` 在 history 完全沒有圖時也相同。會變的：`USAGE` 那串（程式名）、assistant 帶圖那個分支。用假伺服器比。
- 清法：夾名照用 `aos-litellm-media-<uid>`；0700、查擁有者與不是連結、`mkstemp`、回覆後至少留一小時。只有 `litellm-image-gen` 被叫時清（另兩支不碰那個夾）。後果：一隻 agent 降等之後，它最後畫的幾張會留在暫存夾，直到同一個帳號下次有人叫 `litellm-image-gen` 或重開機。
- 沒畫成要說出來、新路所有失敗訊息帶上游原文：照用，在 `litellm-image-gen`。

## fsm-try 毛病在這幾支的落點

1、2、3、7 已由 fsm-fix 修好（見 [04](04-毛病與條文.md)），這次只搬家：`media_note` 進 `oaimedia.py`，`QuickConn` 與 HTTP 200 錯誤物件進 `oaicli.py`，`MediaError.every` 留在 `oailib.py`。拆完要把 fsm-fix 的那幾格驗再跑一次，證明搬家沒丟。**毛病 4（截斷）不在這條線做**：要不要做、做哪種（fsm-fix 寫的甲、乙、丙）是使用者還沒裁的題。

## llm-kernel、認檔名、誰會受影響

搬到 [01-三支llm/01-kernel與受影響的](01-三支llm/01-kernel與受影響的.md)：`llmksend.py` 改一處（`to_messages(req, media=oaimedia)`）；`agentcompact.py`、`builtin/compact_auto` 認檔名改成以 `litellm-` 開頭；公司活樹沒有指著舊 `litellm` 的，家機由窗口換版前查；repo 裡寫到舊檔名的幾處跟著改。
