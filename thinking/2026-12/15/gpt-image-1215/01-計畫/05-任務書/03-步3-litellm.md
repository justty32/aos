這檔是線 gpt-image-1215 施工步 3（litellm `--image-gen`、真 proxy 驗、試用單）的任務書：讀什麼、改哪些檔、怎麼驗、額度、回報什麼。

← [任務書入口](../05-任務書.md)（硬規則與共用段在入口，派工時一起貼）

## 要做的

步 2 交件之後才開工。照 [02-litellm](../02-litellm.md) 讓 `llm/litellm` 帶 `--image-gen` 時改打 proxy 的 `/v1/responses` 並把生圖工具交給模型；不帶時照舊。

1. **`oailib.py` 加三支**：`to_resp_input`、`to_resp_tools`、`from_resp`（名字定案，不另取）。送、收、`usage`（畫圖那份加進 `in`、`out`）照 02 的表。生圖工具只在 stdin 有 `"round"` 時給（寫摘要那次不給）。`to_messages`、`to_tools`、`from_reply` 不動（步 2 已改過 `to_messages` 那一支）。
2. **`llm/litellm`**：分路放在 `main` 第 106 行附近（白名單、`--models`、`--fresh`、`--timeout` 之後）；`USAGE` 加 `--image-gen`。
3. **放圖的夾**（必修 2）：系統暫存夾底下 `aos-litellm-media-<uid>`；**每次被叫都清**超過一小時的檔（帶不帶旗標都清）；不在就建、0700；已在的查擁有者是自己、0700、不是連結，不對就不用、回 1；檔名 `mkstemp`。
4. **失敗**：照 [04 失敗表](../04-驗法與施工.md)；新路**所有**失敗訊息帶上游原文（`status`、`error.code`、`error.message`、前 500 字）。沒畫成但有字：字後面加一行 `[litellm: the picture was not made: image_generation_call status <status>: <上游原文前 200 字>]`（必修 7）。
5. **文件**：`llm/litellm` 檔頭與用法、原型 `README.md` 講 litellm 那段，寫進[已知限制](../03-agent那側與改圖/01-改圖與已知限制.md)全部（含 namespace 隔開不要開、換腦前先 `compact -k 0`、要留用 `cp` 不要 `mv`、`--timeout 300` 的例子）。
6. **試用單**：`thinking/2026-12/15/gpt-image-1215/04-試用單.md`，給使用者的白話：怎麼開（`aos req X agent llm set <lib 底下 litellm 的絕對路徑> --model chatgpt-gpt-astra --image-gen`）、怎麼關、怎麼拿圖（回答最後一行；`say` 的用 `listen <id>`；`cp` 不要 `mv`；路徑在那一則被壓掉或刪掉前有效）、花費、已知限制、換腦前要做的事。

## 先讀

1. `wf/workflows/common/rules-card.md`、`wf/workflows/common/conventions.md`
2. 本線：`01-計畫.md`、`01-計畫/02-litellm.md` 與分件 `02-litellm/01-三次實測.md`、`01-計畫/04-驗法與施工.md` 與分件 `01-怎麼驗.md`（步 3 那段）、`01-計畫/03-agent那側與改圖/01-改圖與已知限制.md`、`02-審查.md`、`02-審查/01-裁定.md` 第 2、4、7、8 項；`00-調查細節.md`（proxy 的現況）
3. `thinking/2026-12/15/fsm-try-1215/README.md` 與 `細節.md`（第 1、2a、3a、5b 項，回歸要比的）
4. 程式：`proto9/experiments/agent-1207/llm/litellm`、`oailib.py`（步 2 改過的版本）

## 改哪些檔（領地）

`proto9/experiments/agent-1207/llm/litellm`、`oailib.py`、`README.md`（litellm 那段）；新檔 `thinking/2026-12/15/gpt-image-1215/04-試用單.md`、紀錄 `thinking/2026-12/15/gpt-image-1215/03-施工/03-步3.md`（都 8 KB 內，第一行一句話）。

## 怎麼驗（照 [01-怎麼驗](../04-驗法與施工/01-怎麼驗.md)「步 3 的驗」，先零額度、後真 proxy）

暫存子夾 `~/.aos/scratch/gpt-image-1215/step3/`，乾淨複本、暫存 home、自己的小樹，指令經清掉 `AOS_*` 的 bash 腳本。

1. **零額度**：本機假 HTTP 伺服器（只綁 127.0.0.1、自己記 pid）。不帶旗標時改前改後送出的網址與內容逐位元組相同（history 沒有 assistant 圖的幾份 stdin）；手寫的 `/v1/responses` 回覆（實測 2、3 的形狀、被拒、`status: failed`、200 帶 `error`、沒 `result` 有字／沒字、兩張圖、壞 base64）各對上失敗表；放圖的夾那幾格（`touch -d '2 hours ago'`、刪夾、換成連結或權限不對）；兩支同時寫不撞。
2. **真 proxy、不畫圖**（`chatgpt-gpt-astra`，約 8 次文字呼叫）：不帶旗標跑 fsm-try 的 1、2a、3a、5b，跟那份紀錄比；帶旗標跑 `說一聲 hi`（**紀錄寫明沒畫；畫了就停下回報，不往下花**）、叫 `now` 工具、`--image <小圖> 這是什麼顏色`、模型名寫錯。
3. **真 proxy、會畫圖**：01-怎麼驗 那張 7 格。第 6 格查寫摘要那次的請求裡沒有生圖工具（`--log` 或假伺服器）。

**額度**：**預算 7 張、硬上限 10 張，重試也算**；文字呼叫合計不超過 30 次。每張記檔名、秒數、像素、token。提示詞只用中性的幾何圖形與顏色（照表上的句子），不故意撞內容政策、不畫人物或真實品牌。碰到 429、額度用完、proxy 不在：不重試超過一次，停手回報 `BLOCKED`；不重起 proxy、不換帳號。真碰到被拒或失敗的上游原文，抄進紀錄、照實補失敗表的「示意」字（只補紀錄，計畫文件由窗口改）。

`--log` 與紀錄裡不留金鑰、conf 的值；base64 圖不整串貼進紀錄。

## 回報加寫

- 用了幾張圖、幾次文字呼叫；每格過或不過。
- 失敗表裡哪幾列是真碰到的、哪幾列只用假伺服器驗過。
- `oailib.py`、`llm/litellm` 做完幾行（都要 ≤ 300）。
- 試用單路徑；換版要窗口做的事（只列，不做）。
