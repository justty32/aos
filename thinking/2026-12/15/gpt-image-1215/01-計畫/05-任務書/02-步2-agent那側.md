這檔是線 gpt-image-1215 施工步 2（agent 那側收圖、fake-llm 假出圖）的任務書：讀什麼、改哪些檔、怎麼驗、回報什麼。

← [任務書入口](../05-任務書.md)（硬規則與共用段在入口，派工時一起貼）

## 要做的

讓 agent 收得下 llm 回覆裡的 `"media"`（模型回的圖），並讓 `fake-llm` 能假裝出圖，全用假模型驗。額度 0、不打 proxy。可以跟步 1 同時做；條文以 [01-介面與條文](../01-介面與條文.md) 的「改後」為準。

1. **擴現有的 `media_take`**（`agentmedia.py`），不另寫一支（必修 4）：加一個參數，決定訊息開頭（`--image:` 或 `llm reply:`）、回碼（給圖照舊 2；模型回的走第66條新字，不在這裡回 2）、要不要帶 `name`（模型回的不帶）。查法、上限、同內容同檔名、`media_pending` 的保護都沿用。沒有本體（一次性 ask）時：**只查、不抄**，回 llm 給的原路徑（必修 3）。
2. **`agentround.py` 的 `run_round`**：`llm_done(reply, sec)` 先跑（用量先記，必修 5），之後才叫 `media_take`；都過才把 `media` 記進 assistant 那則、存檔、`media_release`；有一張不過：整個回覆不算數，照第66條新字（`llm_failed`、exit 0、第14條停下），訊息英文寫第幾張、為什麼、檔在哪。回答的字後面每張一行 `[image png <N>B <路徑>]`；`done` 事件多帶 `media`；同一輪有 `calls` 時圖的那幾行併在最後回答後面。
3. **`agentround.py` 做完要 ≤ 300 行**（必修 8）：把第67條那段（`llm_limit`、`h_llm_timeout`，約 37 行）搬到 `agentcalls.py`（它第 168 行已經在分派 `llm timeout`），行為一字不變。
4. **`agent.py` 的 `ask_once`**（第 300 行附近）：模型回的圖照第 1 點只查不抄、印原路徑；給的圖照舊問完清。檔不變長。
5. **`agenthist.py`**：`history append --role assistant --image` 放行，`--role tool --image` 回 2。
6. **`agentcompact.py`**：寫摘要的回覆帶 `media` 算失敗（compact 第6條），history 不改。
7. **`oailib.py` 的 `to_messages`**：assistant 那則帶圖時不再丟 `MediaError`，改成在那一則（與它的 calls 收尾）之後補一則 user：一句說明是 assistant 上一則回的第幾張，加 `image_url`。其他分支一行不動（`llm-kernel` 也用這支）。
8. **`fake-llm`**：測試字 `drawpic`、`drawpic N`（回 1 張／N 張 1×1 png）、`badpic`（回一個不是圖的檔）、`sumpic`（寫摘要那次回一張圖）；圖寫在系統暫存夾底下 `aos-fake-llm-media-<uid>/`（0700、`mkstemp` 取檔名；測試用，不清）。`--no-media` 碰到 history 裡任何角色的圖都照舊失敗。檔頭那一長句補上這幾個字。
9. 原型 `proto9/experiments/agent-1207/README.md` 的檔案表、`fake-llm` 測試字那段跟著改（只改相關幾行）。

## 先讀

1. `wf/workflows/common/rules-card.md`、`wf/workflows/common/conventions.md`
2. 本線：`01-計畫.md`、`01-計畫/03-agent那側與改圖.md` 與分件 `03-agent那側與改圖/01-改圖與已知限制.md`、`01-計畫/04-驗法與施工.md` 與分件 `04-驗法與施工/01-怎麼驗.md`（步 2 那張表）、`02-審查.md`
3. 條文：`proto9/iface/agent/06-給圖.md`（第62～66條）、`agent/07-llm上限.md`（第67條）、`proto9/iface/llm/README.md` 第3、4、8條
4. 程式（`proto9/experiments/agent-1207/`）：`agentmedia.py`、`agentround.py`、`agentcalls.py`、`agent.py` 的 `ask_once`、`agenthist.py`、`agentcompact.py`、`oailib.py`、`fake-llm`

## 改哪些檔（領地）

`proto9/experiments/agent-1207/` 的 `agentmedia.py`、`agentround.py`、`agentcalls.py`、`agent.py`、`agenthist.py`、`agentcompact.py`、`oailib.py`、`fake-llm`、`README.md`；紀錄寫 `thinking/2026-12/15/gpt-image-1215/03-施工/02-步2.md`（新檔，8 KB 內，第一行一句話說這檔是什麼）。

## 怎麼驗

- 開工前確認 home-ref 的補丁已在 HEAD（`git log --oneline -3 -- proto9/experiments/agent-1207/agentbase.py` 看得到 home-ref-1215 那一筆）；不在就停手回報 `BLOCKED`。
- 在 `~/.aos/scratch/gpt-image-1215/step2/`：`git archive HEAD` 抄乾淨複本、套上你的改動、裝暫存 home、起自己的小樹，fake-llm 當腦。指令經清掉所有 `AOS_*` 的 bash 腳本。
- 跑 [01-怎麼驗](../04-驗法與施工/01-怎麼驗.md)「步 2 的驗」那張表**每一格**，含審查加的：換成 `fake-llm --no-media` 後每句失敗、`compact` 也失敗、`history rm` 後恢復（必修 6）；`ask badpic usage 10 20` 用量照記（必修 5）；`media_pending` 擋住 `media_gc`（必修 4）；一次性 ask 印 fake-llm 的原路徑、沒有留下 `aos-media-` 夾（必修 3）；`agent compact -k 0 sumpic` 回 1。
- 沒有圖的對話：改前改後的存檔與送給 llm 的 stdin 逐位元組相同；`oailib.to_messages` 對沒有 assistant 圖的幾份 history，跟 `git show HEAD:…/oailib.py` 的輸出相同。
- `agent llm timeout`（查、設、`default`、錯的值）搬家前後輸出與回碼相同。
- `wc -l`：`agentround.py` ≤ 300；`agent.py` 不比開工時長；其他改的檔 ≤ 300。
- 腳本留在暫存子夾，不收進 repo。

## 回報加寫

- 每格的結果（貼進紀錄檔，回報只寫幾過幾錯與錯的那幾格）。
- `media_take` 新參數的名字與預設值；搬到 `agentcalls.py` 的是哪幾行。
- 有沒有碰到計畫沒想到的（例如 `listen`、`chat` 印圖那行的位置），怎麼做的。
