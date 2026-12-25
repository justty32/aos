出廠的幾支 llm：直接對 OpenAI 格式端點的兩支、測試用的假模型、人來當的 llm 與它的桌子。

# lib/llm

← [lib](../README.md)｜規範：[spec/llm](../../spec/llm/readme.md)（這幾支的旗標與名字見 [impl.md](../../spec/llm/impl.md)）

## 入口

都是 agent 的 llm 那行（或 llm kernel 名單裡的模型）叫的，stdin 一個 JSON、stdout 一個 JSON。

- `openai-text`：純文字，對 chat completions 端點。`--url`、`--model` 必給；歷史裡有圖就退 2、什麼都不送。`--response-format <檔>` 鎖輸出格式、`--tool-choice` 指定要不要叫工具（`openai-image` 也有）。`--tell-cwd` 在系統提示後面加一行工作夾路徑，不給就不加（直接對端點的幾支都有）。
- `openai-image`：同上，另把使用者訊息的圖讀出來、當 data URL 送。
- `openai-image-gen`：對 OpenAI 格式的 Responses 端點，每次都帶生圖工具；把畫出的圖寫成檔，在 `media` 裡回檔案路徑。
- `openai-step`：給弱到帶不動工具的小模型用，旗標同 `openai-text`（少那兩個）。程式一步一步帶：該讀哪個檔、能寫哪個檔、這封信要不要回，都由程式決定，模型每次只填一個鎖住格式的 JSON。做法與代價見規範 weak-model.md。
- `fake-llm`：不連網的假模型，只認 `fake`；看最後幾句使用者的話決定怎麼答（`echo:`、`use NAME {json}` 叫工具、`park` 退 3、`slow S` 等），給測試與例子用。出廠的 `src/llm` 名單裡的 `fake` 就是它。
- `human-llm`：人來當的 agent 的 llm，`--mode ack|park`；出廠的 `src/human` 用 `--mode ack`。`--help`（`-h`）印用法、不讀 stdin；旗標少了值、stdin 寫錯都說一行、退 2。
- `humandesk.py`：park 模式的桌子：一輪只收一次答（第一個贏，後來的說 already answered），丟掉一輪時那輪的每一句一起丟；也列得出停著等人回的幾輪；模組，attention 與 `me` 用。人用 `me`（[lib/agent/attention](../agent/attention/README.md)）看與回。
- `userstate.py`：`X/user-state.json`（使用者在不在）的讀寫與那一行狀態；模組，也可以直接跑：`userstate.py <根> [afk|back|bak [說明]]`。規範 [spec/agent/attention/main-user.md](../../spec/agent/attention/main-user.md)「user-state」。

## 模組

- `oaicli.py`：直接對端點的幾支共用的：旗標、金鑰（輸出裡一律 `***`）、一次 POST、上游的錯誤。`openai-text`、`openai-image`、`openai-image-gen` 與 llm kernel 用。
- `stepguide.py`：小模型那支的規矩：看這一輪的話與叫過的工具，決定下一步；不連網、不叫模型，字詞的規則（中英文）都在這裡。
- `oaistep.py`：小模型那支跟模型說話的部分：訊息、schema、信要不要回的那一問、把答案變成一次工具呼叫。
- `llmhelp.py`：`help` 這個字（規範 llm/main「help」）：各支 llm 程式共用；`help` 單獨出現在 argv（不是旗標的值）就印旗標清單、不讀 stdin、不呼叫模型、退 0。`fake-llm`、`human-llm`、`openai-*`、`eca-llm`、`webchat-llm` 用。
- `oaimask.py`：金鑰遮成 `***`：是不是 JSON 看原文（先判再遮）；是的話每個字串照原字與解開跳脫後各看一次，字串外的數字中了就改成遮過的字串，其他地方中了整段不給（太深讀不了的也照樣看，看不清就整段不給）；不是 JSON 原字照換。`oaicli`（上游的錯誤內容，只在出錯時才遮，照 `json.loads` 的解法去 BOM，先遮再截）與 llm kernel 用。
- `oailib.py`：llm 介面的 JSON 與 chat completions 互換（文字的部分）；`shape_why`：`system`、`text` 不是字串等寫錯的呼叫；每支 llm 都用。
- `oaimedia.py`：圖：從檔讀出來包成 data URL（每張由 `base/aos_pic.py` 檢查開起來的那個檔，一通合計最多 64 MiB），送不了時說哪一則、哪一張、為什麼。`openai-image`、`openai-image-gen`、llm kernel、`fake-llm`、`eca-llm`（只檢查）用。
