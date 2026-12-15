這份是 07 審查的必修 2：使用者 12-15 15:25 否決了 `litellm-*`。這裡定直連三支的新名字，逐項裁現有 `llm/litellm` 裡綁 LiteLLM 的東西留不留，並列出 06 其他地方把「走本機 LiteLLM proxy」當前提寫死的。

← [07 入口](../07-審查-介面三版.md)

依據：使用者 12-15 15:25 前後（逐字）「litellm？喵的，要是以後換成別的openai api格式怎麼辦？」；714 段「直接對接openai api格式的」。

## 名字定案：`llm/openai-text`、`llm/openai-image`、`llm/openai-image-gen`

- 他講的是「OpenAI API 格式」，名字就跟著格式走，不跟某一家 proxy 走。換成別的伺服器，只要講的是同一種格式，名字就不用改。
- 這跟現有的取法同一個字根：llm kernel 的 conf 用鍵 `openai` 表示「自己打 OpenAI 式網址」，程式庫叫 `oailib.py`，06 的共用模組叫 `oaicli.py`、`oaimedia.py`。
- 程式名用全字 `openai-`，不用縮寫 `oai-`：人會在 `llm set` 那行打它，全字比較好認。模組是內部的，照舊用 `oai`。
- 後半 `-text`／`-image`／`-image-gen` 跟範本名、`llm models` 的三個詞同一組，留。
- 跟著改：暫存夾 `aos-litellm-media-<uid>` 改成 `aos-openai-media-<uid>`；repo 裡兩份教學的檔名、`doc/agent.md` 的寫法也一起改。

## `llm/litellm` 裡的東西逐項裁

`A/` ＝ `proto9/experiments/agent-1207/`。

| 東西（`A/llm/litellm`） | 是 OpenAI API 格式本身的，還是這台 proxy 的特例 | 裁定 |
|---|---|---|
| `DEFAULT_URL = http://localhost:4000/v1/chat/completions`（:8） | 特例：這台 proxy 開在 4000 埠 | **拿掉預設，`--url` 變必填**。給的是基底網址（到 `/v1` 為止），程式自己接 `/chat/completions`、`/models`；生圖那支接 `/responses`。網址跟真模型名一樣，由寫 exec 那行的人給（718：fsm 自己知道）。這也合安裝佈局第13條：每台的設定不放進程式裡 |
| `AOS_LITELLM_ALLOW`、`DEFAULT_ALLOW`（`chatgpt-`、`gpt-`、`deepseek-`）（:9-10、:58-66、:127-130） | 特例：防止誤用這台 proxy 上的本機模型 | **拿掉**。網址和真名都是叫的人自己給的，該用哪個是他的事；`--models` 也不再印「allowed／not allowed」 |
| `--models`（:82、:115） | 格式本身有（`GET /v1/models`） | **留**，從 `--url` 的基底接 `/models`，一行一個名字 |
| 不送 Authorization（:162 註解寫「proxy 不用金鑰」） | 特例：真的 OpenAI 端點和大多數相容伺服器都要 Bearer 金鑰 | **改成可給**：`--key-env <變數名>`，從 env 讀金鑰，放進 Authorization。金鑰不准出現在 argv 和輸出裡，錯誤字裡換成 `***`，照 llm kernel 第6～10條的現成做法。不給就照舊不送 |
| 錯誤字「the proxy answered…」「proxy may turn this model away for about 5 s」（:54-55、:176-179） | 「冷卻 5 秒」是這台的特例；HTTP 200 帶錯誤物件，很多相容伺服器都會這樣 | **改字**：proxy 改成「the server」；拿掉「約 5 秒」，只說「HTTP 429：等一下再試」。HTTP 200 帶錯誤物件的處理留著 |
| 連線 10 秒上限、一次列出所有壞圖 | 通用 | 留（搬進 `oaicli.py`／`oaimedia.py`，06 已這樣擬） |
| 例子字 `chatgpt-gpt-luna`（:127） | 這台的真名 | usage 裡不舉真名，改成 `<model>` |

## 06 其他寫死 LiteLLM 前提的地方

- **生圖用 `/v1/responses` 加 `image_generation` 工具**：這是 OpenAI 官方 Responses API 的一部分（[00-調查細節](../00-調查細節.md)「官方現況」第 28 行），不是 proxy 的特例，留。下面幾件才是這台 proxy 的特例，條文和程式都不能當成格式的一部分：
  - chat completions 會把圖丟掉；
  - `size`、`quality` 不照做；
  - proxy 會在前面塞 codex 的系統指示（約 3900 token）。
  - 所以 `openai-image-gen` 收到 `size` 之類的參數要照格式送出去，不要因為這台不照做就不送。
- **02 分檔最後一段**寫「直連那幾支不送 Authorization（只走本機 proxy）……真的打 OpenAI 要金鑰這次不做」：改成照上表，第二步就加 `--key-env`（約 10 行）。06 原本留著 llm kernel 自己打 URL 那條的理由是「只有那條會帶金鑰」；`--key-env` 加了以後這理由不成立了。不過那條還是留，因為 llm kernel 第1條本來就准兩種接法。
- **03 分檔的 conf 範例** `"llm": ["$AOS_HOME 裡的 litellm-image", "--model", …]`：改成 `["<home 的絕對路徑>/lib/agent-1207/llm/openai-image", "--url", "<基底>", "--model", "<真名>"]`。網址也是每台自己的設定，寫在這台 conf 的複本裡（另見 01 必修 5）。
- **04 分檔的 exec 那行**：改成 `…/llm/openai-text --url <基底> --model <真名>`。列真名：`openai-text --url <基底> --models`。
- **06 分檔的驗法和額度表**：表頭「真 proxy」改成「真端點（這台是本機 proxy）」。逐位元組比對的基準照舊：舊 `litellm` 加上 `--url` 之後，送出去的 body 要相同。
- **入口、01、05、06 分檔的 `litellm-*` 字樣**共約 39 處：全部換成新名字。「`litellm` 刪掉」那列照舊，那是舊程式本來的名字。
- **條文**：llm介面第9條草稿寫的是「直接對接上游的 llm：上游的真名」，沒有綁哪一家，不用改。llm介面第2條的名單裡沒有 litellm，也不用改。
