帶隊實測：LiteLLM proxy 上的 `chatgpt-gpt-6-luna` 吃不吃圖（12-11 14:50，公司 WSL）。

## 怎麼測

- proxy：`~/repo/llm_proxy/start_litellm.sh`（litellm 1.87.5，127.0.0.1:4000），14:47 由本線起（原本 4000 沒人聽）；不帶金鑰（proxy 沒設 master key，`E/llm/litellm:52` 也不帶）。
- 圖：自己用 Python 產的純色 PNG，`red.png` 32×32 全紅（97 bytes）、`split.png` 48×24 左藍右綠（101 bytes）。
- 請求：OpenAI chat completions，user 訊息的 `content` 是陣列：一塊 `{"type":"text"}`＋一塊 `{"type":"image_url","image_url":{"url":"data:image/png;base64,…"}}`。共 3 個請求。

## 結果

| 請求 | 模式 | HTTP | 耗時 | 模型答 | usage |
|---|---|---|---|---|---|
| red.png「哪個顏色」 | 非串流 | 200 | 2.8 秒 | `Red` | prompt 1644、completion 5 |
| split.png「左半、右半各什麼色」 | 串流（`stream_options.include_usage`） | 200 | 1.2 秒 | `Blue, green` | prompt 1661、completion 7 |

| split.png 放在 **tool 結果**裡（assistant 先有 `tool_calls`，`role:tool` 的 content 是陣列：text＋image_url） | 非串流 | 200 | 1.6 秒 | `Left blue, right green.` | prompt 1711、completion 10 |

- 三次都看得到圖、答對（左右順序也對）。proxy log 沒有 warning／error。
- 第 3 次補測（帶隊加的一個請求）：OpenAI 官方文件說 tool 訊息只收 text（蒐集 04 §1），但經 LiteLLM 1.87.5 轉成 responses 的 `function_call_output`（蒐集 04 §2）後，luna 照樣看得到 tool 結果裡的圖。只在這條路（LiteLLM→chatgpt/）成立，直打 OpenAI chat 不保證。
- 一張幾十 px 的小圖，prompt 算到 1600 多 token（沒另外測純文字的基準，不知道圖本身佔多少）。
- 原始回覆留在 `~/.aos/scratch/p9-media-1211/t1-nonstream.json`、`t2-stream.txt`、`t3-tool-image.json`（不進 git）。

## 沒測的

- 圖放在 assistant 訊息裡、`https://` 網址的圖、多張圖、大圖、`detail` 參數。
- 其他模型（照規矩只准 luna）。
