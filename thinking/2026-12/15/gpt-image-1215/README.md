這檔是線 gpt-image-1215 的調查紀錄：用使用者現有的 ChatGPT 訂閱能不能生圖、哪幾條路通、怎麼接進 aos（只調查與小量實測，程式沒動）。

## 現在的狀態（12-15 14:50）

- **方向定了**：使用者 12-15「接在 llm 那層，走 proxy，派人去擬計畫」。也就是「接進 aos 的幾種做法」（搬到 00-調查細節）的第 2 種，經本機 proxy，不走 codex。
- **計畫已審、必修已改**：[01-計畫](01-計畫.md)（入口；分檔在 `01-計畫/`）擬好後過了 [02-審查](02-審查.md)（改完再過，必修 9 條），9 條都改進計畫本文了，名字照審查定案（`drawpic`、`sumpic`、`to_resp_input`，擴 `media_take`）。不用再審整份，施工步 1 交件時一起看。
- **還沒施工**。程式、規範、活樹都沒動。三步的任務書在 [01-計畫/05-任務書](01-計畫/05-任務書.md)。
- **施工排在 home-ref 的補丁之後**：等 `~/.aos/scratch/home-ref-1215/step1.patch`（線 `home-ref-1215`）套上、交件，才在它之上開工；之後步 1、2 可同時，步 3 等步 2，步 3 做完換版後使用者可以試。
- **使用者 12-15 再定：llm 分三支（純文字、看圖、生圖），agent 本體一份、差別在範本**（逐字：「應該說，你得做兩種fsm和兩種llm。一個是簡單純文字的，另一種是有多媒體的。好吧，可能要三種，有多媒體的也分可以看圖、可以生圖」「agent本體一份，差別在範本，派人去擬計畫」）。照這個重排的計畫在 [03-三個等級](03-三個等級.md)（待審、未施工）。
- **03 取代 01 的哪些**：「同一支加 `--image-gen`、兩條並存」、施工三步與任務書被取代；01 的條文改字、收送對照、agent 那側、失敗表、驗法與審查必修照用。
- **等使用者確認**：往 `$AOS_HOME` 加的清單在 [03-三個等級/03](03-三個等級/03-三種範本與升降.md)（審過再拿給他）。
- **沒有要使用者裁的題**：原本的「模型畫的圖要不要另留一份」審查裁成不另留（回答最後一行印路徑、`listen <id>` 也印得到，要留就 `cp`）。
- 調查的實測紀錄、官方現況、三種做法的後果、當時要他決定的題，搬到 [00-調查細節](00-調查細節.md)，字沒改。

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
