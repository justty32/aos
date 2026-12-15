這檔是線 gpt-image-1215 外審第三輪：追問「哪裡還綁著某一家」的提示與 astra 回覆原文（一字未改）。

← [入口](../08-審查-astra.md)

## 提示（窗口的隊員寫的）

```text
謝謝。第 (3) 題你講了「同格式」的範圍與用量，但「哪裡還偷偷綁著某一家（包括 LiteLLM proxy 特有的行為）」沒有逐項講。請不要再讀檔，就用你已讀的內容與你對 OpenAI API 格式的了解，逐項回答下面每一點「是 OpenAI API 格式本身就有的／只是某些服務或 proxy 才有的／不確定」，一點一兩句，並說設計該怎麼寫才不綁：
a. HTTP 200 回應裡帶 error 物件（02-實作擺法.md 說「很多相容伺服器都會」而保留處理）。
b. usage 裡的 prompt_tokens_details.cached_tokens 與 Responses 的 input_tokens_details.cached_tokens。
c. --effort 送成 reasoning_effort（現行 litellm）。
d. --models 靠 GET <基底>/models 列名字。
e. <基底> 一律到 /v1 為止、程式自己接 /chat/completions、/models、/responses。
f. Responses 的 image_generation 工具、output_format、圖在 output[] 的 image_generation_call.result（base64）。
g. 看圖用 chat completions 的 image_url 帶 data URL。
h. 金鑰放 Authorization: Bearer、從 --key-env 指的環境變數讀。
i. 429 與 Retry-After；proxy 的「cooldown」。
j. 其他你看到的。
繁體中文，1500 字內。最後一行寫：這一題你最沒把握的是哪一點。
```

## 回覆原文

這些要分清楚：「OpenAI 有定義」不等於「所有相容服務、所有模型都支援」。以下依已讀內容與既有 API 知識判斷，未重新查文件。

a. **只是某些服務或 proxy 的行為。** OpenAI 一般以非成功 HTTP 狀態搭配 `error`；不能把 HTTP 200 帶頂層 `error` 當標準成功回覆，但可防禦性辨識。設計寫「相容性錯誤檢查」，不必宣稱「很多服務都會」。（`06-重排-介面三版/02-實作擺法.md`「現有那支裡綁這台的東西」）

b. **兩個 cached_tokens 欄位都是 OpenAI API 本身有的。** 但服務可能省略，應有值才記；它是總輸入 token 的子集，不要再加進總數。aos 的 `cached`／`cache_read` 是本地轉換名稱。（`oailib.py` 的 `from_reply`；`01-計畫/02-litellm.md`「usage」）

c. **`reasoning_effort` 是 OpenAI Chat Completions 有的，但只適用部分模型。** `--effort` 是 aos 自訂旗標；Responses 對應 `reasoning.effort`，支援程度及合法值不能對所有模型寫死。（現行 `llm/litellm` 的 `main`；`01-計畫/02-litellm.md` 轉換表）

d. **`GET /models` 是 OpenAI API 本身有的。** 但列表不保證模型支援看圖、生圖或工具；相容服務也可能沒實作。設計應把它定位成列上游名字，失敗時不能阻止使用者直接指定模型。（`llm/litellm` 的 `list_models`）

e. **`/v1` 是 OpenAI 官方路徑慣例，不是所有相容服務必須採用的部署路徑。** 設計改成「`--url` 是 API 基底，原樣保留其路徑，只接資源後綴」，不要驗證或強加 `/v1`。（`06-重排-介面三版/02-實作擺法.md`「每一節 × 兩條路」）

f. **這些是 OpenAI Responses 生圖工具本身有的格式。** 但只適用支援該工具的服務與模型，不能由「支援 Responses」推得一定能生圖；設計應明列這項必要能力，並檢查結果與失敗狀態。（`01-計畫/02-litellm.md`「帶 `--image-gen` 時怎麼送、怎麼收」）

g. **是 OpenAI Chat Completions 本身有的圖片輸入方式。** 仍須模型支援視覺，且各服務的 MIME、尺寸限制可能不同；保留轉換、明確回報拒絕即可，不要宣稱所有模型都收。（`oailib.py` 的 `user_content`）

h. **Bearer 標頭是 OpenAI 的認證方式；`--key-env` 是 aos 的取鑰設計。** 這不綁 LiteLLM，但也不是所有相容服務唯一的認證方式；應明訂本版支援可選 Bearer，需要其他認證的服務不在這項相容承諾內。（`06-重排-介面三版/02-實作擺法.md` 金鑰列）

i. **429 與 `Retry-After` 是 HTTP 標準，不是某家專有；固定 cooldown 是服務特有行為。** 429 不保證帶等待時間，也可能是額度問題；有合法標頭就提示，沒有就不猜秒數，不能一律說稍等便會好。（現行 `llm/litellm` 的 `media_note`）

j. **其餘仍需分開處理：** `tool_usage.image_gen` 的額外加總**不確定**是否通用，不能未確認便相加；模型前綴白名單、本機4000埠、固定五秒冷卻都是部署特例，06 已要求刪除。`strict:false` 是 API 選項，但「省略便自動改 schema」、chat completions 丟圖、忽略 size／quality、額外塞系統提示，只能記為該端點觀察，不能變成通則。（`01-計畫/02-litellm.md` 轉換表與 usage；`07-審查-介面三版/02-名字與LiteLLM.md`「其他寫死前提」）

這一題我最沒把握的是 j 的 `tool_usage.image_gen`：未核對官方定義，無法確認其來源及是否與頂層用量重疊。
