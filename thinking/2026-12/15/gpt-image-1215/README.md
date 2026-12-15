這檔是線 gpt-image-1215 的調查紀錄：用使用者現有的 ChatGPT 訂閱能不能生圖、哪幾條路通、怎麼接進 aos（只調查與小量實測，程式沒動）。

## 現在的狀態（12-15 15:20）

- **方向**：使用者 12-15「接在 llm 那層，走 proxy，派人去擬計畫」；再定 llm 分三種（純文字、看圖、生圖）、agent 本體一份、差別在範本（逐字：「應該說，你得做兩種fsm和兩種llm。一個是簡單純文字的，另一種是有多媒體的。好吧，可能要三種，有多媒體的也分可以看圖、可以生圖」「agent本體一份，差別在範本，派人去擬計畫」）。
- **三個等級的計畫已審**：[03-三個等級](03-三個等級.md) 過了 [04-審查-三個等級](04-審查-三個等級.md)（改完再過，必修 8 條）。**與 llm 接法無關的必修已改進本文**：毛病表與行數照 fsm-fix 之後的現況（毛病 4 拿掉、等使用者裁）、比對基準改成 fsm-fix 交件後的 HEAD、出路照原因分、`image-gen` 併進 `image`、`oaipic.py` 改名 `oaimedia.py`、`oairesp.py` 不另立、eca 0.20.2 檔頭加 `image`、現有 agent 換版時由窗口代掛 `image`。
- **名字定案**（[05-名字表](03-三個等級/05-名字表.md)）：附加功能只有 `image`、範本 `src/fsm-text`／`fsm-image`／`fsm-image-gen`、`oaimedia.py`、`oaicli.py`、`iface/agent/image.md`；三支 llm 的名字 `litellm-text`／`litellm-image`／`litellm-image-gen`，**擺法待重排後確認**。
- **使用者不接受範本寫死模型名，定了走 llm kernel**（逐字：「寫死模型名？」「乾，怎麼會這樣呢？這兩種做法我都不喜歡」「對，走 llm kernel，派人去查實再重排」）：範本改指 llm kernel 的 preset、模型名只在 llm kernel 的設定。正在查實三點——agent 指向 llm kernel 的寫法、圖經 llm kernel 通不通、三支 llm 與 llm kernel 的關係——查完重排「三支 llm 怎麼擺、範本的 `agent/llm` 那行、`$AOS_HOME` 清單、施工步驟」（各處已加「待重排」註）。
- **他排的框架（原話第 714～718 段）**：llm 呼叫是函數、介面規範是它的宣告，分三版（純文字 → 看圖 → 生圖）；每版兩條路——fsm 自己 exec 直接對接 OpenAI API 的（`model` 給真模型名）、走 `aos req` 找 llm kernel（`model` 給能力名，真名只寫在 llm kernel 一處，硬要求）；另加「llm kernel規範裡面，新增一個用法，用於列出有哪些模型可用。」。查實在 [05-查實-llm-kernel](05-查實-llm-kernel.md)。
- **照他的框架重排完（[06-重排-介面三版](06-重排-介面三版.md)），內部審過（[07](07-審查-介面三版.md)，必修 9 條已改）**：llm 介面一個檔分三節（純文字／看圖／生圖），`--model` 進宣告；直連三支 `openai-text`／`openai-image`／`openai-image-gen`、llm kernel 一支；能力名登記成 llm kernel 的模型名字；`llm models` 多印會什麼與 `-j`；出廠三個範本只寫能力名，llm kernel 的位置從 `AOS_LLM_KERNEL` 來。外面模型的審查：gpt astra high（08，在跑）、Argon（等 proxy 接通）。
- **直連那支的名字（他 12-15 的裁示，逐字）**：「litellm？喵的，要是以後換成別的openai api格式怎麼辦？」「你到底懂我意思沒有？litellm ?」窗口重講（直連的對接的是 OpenAI API 格式、體系不認得後面是哪一家）後「好，就是這樣」；再來「litellm 這個字不該出現在設計裡，最多應該作為範例。」→ 06 裡只剩兩處寫明的範例。
- **等他說兩件**（外面的審查回來後帶給他）：`$AOS_HOME` 清單（加 3 個範本夾、4 個程式檔、1 份條文，減舊的直連程式）；殼設定檔加一行 `AOS_LLM_KERNEL`、由窗口代加。
- **03 的六步與 01 的任務書作廢**，施工以 06 的五步為準；第一步是「fsm 指 llm kernel、能力名、純文字能跑」。各步任務書還沒寫。
- **還沒施工**，程式、規範、活樹都沒動。施工排在 home-ref 補丁（`~/.aos/scratch/home-ref-1215/step1.patch`）交件之後；fsm-fix 已交件。舊的三步任務書 [01-計畫/05-任務書](01-計畫/05-任務書.md) 先不要照它派。
- **要讓使用者知道的**：降成純文字時，模型畫過的圖會跟著 `ext rm image` 沒了（只存在 agent 裡那一份），要留得先抄走。
- 01-計畫（同一支 litellm 加 `--image-gen` 的版本）與它的審查 [02](02-審查.md) 留作出處：條文改字、收送對照、agent 那側、失敗表、驗法照用，做法被 03 取代。調查的實測紀錄、官方現況搬在 [00-調查細節](00-調查細節.md)。

依據：使用者 12-15「對了，我記得gpt也可以生成圖片，派一條線去調查看看。可以使用codex」。查的時間 12-15 13:56～14:05。

## 結論：能生圖，不用另外的 API 金鑰，走的是 ChatGPT 訂閱

| 路 | 通不通 | 怎麼叫（一行） | 卡在哪／備註 |
|---|---|---|---|
| A. proxy `/v1/images/generations` | **通** | `POST localhost:4000/v1/images/generations {"model":"chatgpt-gpt-6-astra","prompt":…}` → `data[0].b64_json` | `size`、`quality` 被忽略（回的一律 `quality: low`、尺寸模型自己定）；`model` 只能填 chatgpt-* 的聊天模型名，填 `gpt-image-1` 回 400 |
| B. proxy `/v1/responses`＋工具 `{"type":"image_generation"}` | **通** | `input` 必須是**清單**（給字串回 400 `Input must be a list`）；圖在 `output[]` 裡 `type: image_generation_call` 的 `result`（base64） | 上游實際用的圖模型是 `gpt-image-2-codex`；`output_format`（png／jpeg）有照做，`size`、`quality` 沒照做；luna、astra 都行 |
| C. 改圖：proxy `/v1/responses` 帶 `input_image`（data URL）＋同一個工具 | **通** | 同 B，`content` 多一項 `{"type":"input_image","image_url":"data:image/png;base64,…"}` | 回 `action: edit` |
| D. 改圖：proxy `/v1/images/edits` | 不通 | — | 500 `image edit is not supported for chatgpt`（litellm 的 chatgpt provider 沒做）；要通就改用 C |
| E. proxy `/v1/chat/completions` 帶同一個工具 | **不通（圖被丟）** | — | 200、`content` 空字串，圖沒回來（litellm 的 chat→responses 轉換不帶 `image_generation_call`）。**aos 現在的 `llm/litellm`、`oailib.py` 走的就是這條**，所以照現在的程式模型叫不出圖 |
| F. codex CLI（0.177.4，`auth_mode: chatgpt` 訂閱登入） | **通** | `cd <暫存夾> && codex exec --ephemeral --skip-git-repo-check -s read-only -C <暫存夾> --json "畫…，並告訴我存在哪"` | 內建工具 `image_gen`（features 的 `image_generation` stable、開著），圖**一定先存** `~/.codex/generated_images/<thread id>/exec-<uuid>.png`（`$CODEX_HOME` 底下，不能指定位置；要別處就生完再搬）；`--json` 事件裡看得到路徑；改圖用 `-i 圖檔` |
| G. 其他已有工具 | 沒有 | — | `convert`、PIL 只能縮放轉檔；不用新裝 |

正在跑的 proxy 是 repo 根那套（litellm 1.87.5、不用 key），沒改、沒重起。

實測紀錄、官方現況、接進 aos 的幾種做法、當時要使用者決定的題：見 [00-調查細節](00-調查細節.md)。
