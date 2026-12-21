這檔是線 image-gen-1221 計畫的第二次交件：agent 收下 llm 回的圖、`src/fsm-image-gen` 與測試。

← [01-計畫](01-計畫.md)

## 第二次交：agent 那側

1. **`agentround.py` 只加呼叫，邏輯寫進 `lib/agent/image/agentmedia.py`**（新方法，例如 `media_from_reply(reply)`）：
   - 帶 image、有本體：先記用量（`llm_done` 照舊在前），逐張 `check_one`；全過才抄進 `agent/media/`（同 `media_take` 的抄法，不帶 `name`），記進 assistant 那則的 `"media"`；有一張不過 → 整個回覆不算，走現有「llm failed」那條（`llm_failed` 的 `exit` 0，原因說哪張、為什麼、檔在哪），不抄任何一張。
   - 沒本體（一次性 `agent ask`）：查、不抄，印 llm 給的原路徑。
   - 沒帶 image：字與 calls 照常，不算沒問成，不抄、不進 history；答案後面每張一行 `[image png NB <原路徑> not kept: …]`（字照 image-gen.md 的例子），同一行寫進 X 的 log。
   - 這一輪收下的圖，答案（`finish` 的 text）後面每張一行 `[image png NB <本體裡的路徑>]`；一輪好幾次回覆的併在最後；`done` 事件多帶 `"media"`。存進 history 的字不帶這幾行。之後 `listen <id>` 印同一份（答案存在 `answers`）。
2. **`agentcompact.py`**：寫摘要那次回覆帶 `media` 算失敗（同帶 calls 那段）。
3. **`src/fsm-image-gen/`**：照抄 `src/fsm-image`，只改 `agent/llm` 的 `--model smart-and-can-draw-image`；`install/install-copy` 加一行抄 `system.md`、檔頭與 `install/install` 檔頭的清單、`install/docs/` 三處提到 fsm 夾的地方。
4. **測試** `test/misc/p-imagegen-agent.sh`（scratch home 起小樹、`fake-llm drawpic`，0 額度）：收下、抄進本體、history 那則有 `media`、`history ls` 的記號沒檔名、印圖行、`done` 帶 `media`；下一輪 llm 收到的 history 那則帶圖（`show history`）；`badpic` → `llm_failed` exit 0、什麼都沒抄；沒帶 image → `not kept` 那行且 log 有、不算失敗；一次性 `agent ask` 印原路徑；`sumpic` 寫摘要算失敗；從 `fsm-image-gen` 一行起得來、`S agent llm` 印能力名。跨節切換：生圖 → 看圖（換 `--model`、圖照樣交得到）→ 純文字（被拒、照出路修好）。

