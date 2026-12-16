這份是 llm kernel 規範的實作檔，寫標準的 llm kernel 自己的選擇：名單怎麼登記、出廠約定的三個模型名字、它的上限；`llm limit` 與 `L/llm/limits.json`、它量得到的讀數、什麼時候判斷、寫一串模型的 preset、後面回的 5；細項在檔尾。

# kernel：實作

← [kernel](readme.md)

這個檔裡的規範都不要求：別的 llm kernel 可以選別的，也可以完全不設上限（見 aos規範/impl/std）。

讀數、三種讀數、`limit`、`limits.json`、「怎麼判斷」「被上限擋下」「表壞了就都不放行」見 aos規範/impl/std/limit。`llm call`、preset、`--model`、`--from`、排隊、`llm presets`、「llm call 的返回碼」見主線；流水帳見支線 tokens；`before_call` 見支線 hook。下面的 L 是標準的 llm kernel 的根基。

## 模型名單

標準的 llm kernel 的名單寫在它原始碼夾的 `llm/conf.json`，起來時讀一次：改了要重起才算。一個模型一項：

| 鍵 | 是什麼 |
|---|---|
| `"name"`、`"about"` | 模型名字、`llm models` 印的那一句話 |
| `"media": ["image"]` | 收圖；沒寫就不收 |
| `"media_out": ["image"]` | 回圖；沒寫就不回。跟 `"media"` 各寫各的，只回不收的也登記得進 |
| `"openai": {"url", "model"}` | L 自己去問上游：整個端點的網址與上游的真名。這條路不回圖 |
| `"llm": [程式, 參數...]` | 後面接另一個 llm；要回圖的模型接 aos規範/llm 實作檔的 `openai-image-gen` |
| `"flags"`、`"efforts"` | 這個模型收哪些旗標、哪些思考程度 |
| `"key_file"`、`"key_env"`、`"key_to_env"` | 金鑰從哪個檔或哪個環境變數讀；接另一個 llm 時用哪個環境變數傳給它 |
| `"timeout"` | 後面最多等幾秒 |

## 模型名字

出廠的 fsm 原始碼夾只寫能力名，哪一隻 llm kernel 用 `$AOS_LLM_KERNEL` 給（見 [main-detail.md](main-detail.md) 的「llm call 問一次模型」）。要給它們用的 L 就登記這三個名字，別的名字隨 L 取：

| 名字 | 要會什麼 | 用它的原始碼夾 |
|---|---|---|
| `smart-good` | 只要文字 | `$AOS_HOME/src/fsm-text` |
| `smart-and-can-see-image` | 要收圖 | `$AOS_HOME/src/fsm-image` |
| `smart-and-can-draw-image` | 要收圖、回圖 | `$AOS_HOME/src/fsm-image-gen` |

- 出廠的 llm kernel 原始碼夾不帶這三個名字：真名、網址、金鑰每台不同，不放 `$AOS_HOME`（見 aos規範/base/home 的「金鑰與機器的設定不放」）。
- 取名的建議：英文小寫與 `-`；先講多強，再講會什麼；不寫廠牌、型號、版本。

## llm limit

標準的 llm kernel 在它的 `llm` 領域名底下收上限：`L llm limit ls`，檔是 `L/llm/limits.json`。

沒有這個檔就沒有上限：用量只記，不因為用量拒絕誰。

## llm kernel 的讀數

每一次呼叫都經過 L，所以這幾樣 L 自己量。

| 讀數 | 哪一種 | 從哪來 |
|---|---|---|
| `running` | 佔著的 | 同時在送的呼叫 |
| `calls` | 用掉的 | 流水帳的行數 |
| `in`、`out` | 用掉的 | 流水帳的 `in`、`out` |
| `sec` | 用掉的 | 流水帳的 `sec` |
| `stdin` | 一次的 | 這次呼叫的 stdin 幾個 byte |

## llm kernel 什麼時候判斷

叫法不對的先回 2；之後、在 `before_call` 的 hook 與進隊伍之前，L 判斷這次呼叫。

- 被上限擋下：返回碼 5。這次呼叫不進隊伍、不送。流水帳記一行，`rc` 是 5，`in`、`out` 是 null。
- 佔著的讀數到了上限、寫的是 `wait`：這次呼叫在隊伍裡等，先來先送。
- 用量最多會超過上限「那時正在送的那幾次」：L 算的是流水帳裡已經有的。

## preset 寫一串模型

preset 可以寫好幾個模型，有順序。用這個 preset 的呼叫，用第一個沒被上限擋住的模型。

- 全部被擋住：這次呼叫被上限擋下。
- L 不自己挑模型。`--model` 給的模型不換。只寫一個模型的 preset 不換。
- 回覆多帶一個鍵 `"model"`：實際用的模型名字。

## 後面回的 5 原樣轉回

模型名字背後的東西回 5 時（例如另一個 llm kernel 擋下了這次呼叫），L 把 5 原樣轉回，stdout 也原樣，不加自己的那一行。

主線的「llm call 的返回碼」只把 3 與 2 原樣轉回，其他非 0 一律轉成 1。標準的 llm kernel 連 5 也留著，上面那個 kernel 擋下的呼叫才不會被當成晚點再試可能會好的。

## 細項

### llm kernel 的讀數

- 一條上限可以多帶一個鍵 `"model"`：只算那個模型的呼叫。
- `"who"` 的名字是 `--from` 報的名字。它是自己報的，所以這種上限只擋失手。
- `"run"` 從 L 這次起來算起；`"day"`、`"total"` 從流水帳的檔加起來。
- 回覆沒帶用量的呼叫，`in`、`out` 加 0。從來不回用量的模型，改用 `calls` 設上限。
- 刪掉流水帳的檔，加總就變少，上限算過的也就還回去了。

### llm kernel 什麼時候判斷

- `before_call` 的 hook 看到的是挑好的那個模型。
- `llm queue` 裡等著的呼叫，等的是 `running`。

### preset 寫一串模型

- `llm presets` 與 `L/llm/presets` 裡，模型名字照順序用 `,` 接起來。寫在這種串裡的模型名字不含 `,`。
- 串裡每個模型都要收這個 preset 帶的旗標。有一個不收的 preset 不登記，L 的 log 記一行。
- 呼叫時給的旗標，實際用的那個模型要收；不收就是叫法不對（2）。
