這檔是線 gpt-image-1215 的調查紀錄：用使用者現有的 ChatGPT 訂閱能不能生圖、哪幾條路通、怎麼接進 aos（只調查與小量實測，程式沒動）。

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

## 實測紀錄（圖在 `~/.aos/scratch/gpt-image-1215/out/`，不進 repo）

共叫了 7 次會生圖的請求（上限 8）：

| 檔 | 路 | 花多久 | 大小 | 格式／尺寸 | 內容對不對 |
|---|---|---|---|---|---|
| （沒存，第一次試通） | A | 約 14 秒 | — | png | — |
| `proxy-images-apple.png` | A，紅蘋果 | 14.0 秒 | 1.6 MB | PNG 1312×1199（要的是 1024×1024） | 對 |
| `proxy-responses-shapes.png` | B，astra，藍圓黃三角綠方 | 14.6 秒 | 0.9 MB | PNG 2172×724 | 對 |
| `proxy-responses-edit-green.png` | C，把上面蘋果（先縮 512）改綠 | 26.0 秒 | 1.8 MB | PNG 1312×1199 | 對，其餘不變 |
| （沒圖回來） | E，橙色六角形 | 18.5 秒 | — | — | 上游大概畫了、被丟（不確定） |
| `proxy-responses-star.jpeg` | B，luna-low，要 1024 high jpeg | 15.3 秒 | 66 KB | JPEG 1254×1254 | 格式照做，尺寸、品質沒照做 |
| `codex-apple-cube.png` | F，蘋果與藍方塊 | 30.6 秒（整個 codex exec） | 0.8 MB | PNG 1752×897 | 生完 |

- 一張約 **14～30 秒**；B／C 每次另有約 3900 個 input token（proxy 會塞 codex 的系統指示）。
- codex 那張生完被我從 `~/.codex/generated_images/` 搬到 out，並刪掉這次才長出來的 `generated_images` 夾（`~/.codex` 的清單比對與跑之前相同）。codex 自己的 log、cache（`~/.codex` 底下的 sqlite、`models_cache.json`）照常被它更新，這是叫 codex 就避不掉的。
- codex `exec` 會警告「要核准的一律自動拒」；生圖不需核准，不影響。`-s read-only` 下它只回路徑、不抄圖。

## 官方現況（12-15 查）

- **Codex 內建生圖**用 `gpt-image-2`，「counts toward your general Codex usage limits」；一張平均吃掉同等文字回合 **3～5 倍**額度（看品質與尺寸）；**Free 方案沒有**，Plus、Pro、Business、Enterprise/Edu、API key 有；沒寫每方案幾張，超過可用 credits。CLI 用自然語言或 `$imagegen` 叫，`-i/--image` 帶參考圖來改。設 `OPENAI_API_KEY` 就改走 API 計費。
  - https://learn.chatgpt.com/docs/image-generation
  - https://learn.chatgpt.com/docs/pricing （由 developers.openai.com/codex/pricing 轉過去）
- **API（另外計費，不是訂閱）**：Image API 與 Responses API 的 `image_generation` 工具；現行圖模型 `gpt-image-2.5`／`2.6`（Sunburst 改圖、Flare 生圖），`gpt-image-2` 標 Deprecated。輸出 png／jpeg／webp，透明背景 `background: "transparent"`；尺寸三種標準或 `auto`、新模型可自訂（邊 ≤3840）；可多輪改圖；複雜的最多約 2 分鐘。
  - https://developers.openai.com/api/docs/guides/image-generation
  - https://developers.openai.com/api/docs/models/gpt-image-2
- **內容限制**：「All prompts and generated images are filtered in accordance with our content policy」，擋下時 `error.code = "moderation_blocked"`；API 有 `moderation: auto|low`。Codex 頁另要求真人肖像要有同意、不要仿特定品牌／藝術家。訂閱這條路（codex 後端）的 moderation 能不能調：**查不到**。
- 查不到：訂閱每週幾張的官方數字；`gpt-image-2-codex`（實測回的名字）官方頁沒提。

## 接進 aos 的幾種做法（只列後果）

現有給圖（agent 第62～66條）是「人給圖→抄進 `X/agent/media/`→history 那則帶 `media`→`oailib.py` 轉成 data URL 送 chat」。只有 user 那則能帶圖，llm 介面第8條寫明「回覆不帶 media：這版沒有模型回圖」。出圖能沿用的是**存法**（看檔頭認 png/jpeg、抄進本體、跟著那則 history 清），不能沿用的是**方向**（現在只進不出）。

1. **一支工具**（tooldef，名字未定）：工具自己打 proxy 的 B（或 A），把 base64 寫成檔，stdout 回檔的絕對路徑與尺寸。
   - 動：只加一支 `tools/` 下的工具，agent、llm、規範不用動。agent 的模型照一般工具叫。
   - 圖落在哪：工具自己定（暫存夾、或叫的人給的路徑）；工具回的是字，模型**看不到**畫出來的圖（tool 那則不能帶 `media`，第63條）。
   - `$AOS_HOME`：裝成出廠工具就多一支檔；圖若放 `X/` 底下就不歸第64條的清法管，要自己定誰清。
2. **接在 llm 那層，回覆帶圖**：`oailib.py`／`llm/litellm`（與 llm kernel 的 `llmksend.py`）從 chat completions 改打 `/v1/responses`（因為 E 會丟圖），回覆多一個 `media`。
   - 動：llm 介面第8條、agent 第63、64條（assistant 那則帶 `media`）、compact／wca／eca 各轉接；改的層最多。
   - 好處：模型下一輪看得到自己畫的圖、可以連續改圖（路 C）。圖照第64條存 `X/agent/` 底下。
3. **經 codex 當外部程式**（工具或 eca 裡叫 `codex exec`）：
   - 動：一支包 `codex exec` 的工具，或讓 eca 的 codex 自己生（eca 的 codex 轉接現在不收圖，第415段）。
   - 圖先落 `~/.codex/generated_images/` 要再搬；每張約 30 秒；會更新 `~/.codex` 的 log／cache。

三種都吃同一份 ChatGPT 訂閱額度（proxy 的 chatgpt provider 與 codex 都打 chatgpt.com 的 codex 後端）。

## 要使用者決定的（方向題）

1. 出圖要不要讓**模型自己看得到並接著改**（做法 2，動規範）還是**只要產出檔案**（做法 1 或 3，不動規範）。
2. 走 proxy（快、尺寸／品質不能指定）還是 codex（慢、圖先落 `~/.codex`）。
3. 生出來的圖要放哪、誰清（本體 `X/` 底下照第64條，還是另一個夾）。
