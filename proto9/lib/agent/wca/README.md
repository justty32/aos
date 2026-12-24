wca：拿一個網頁聊天（webchat proc W）當模型的 agent，它的 llm 轉接與 agent 這邊的那半。

# lib/agent/wca

← [lib](../../README.md)｜規範：[spec/agent/wca](../../../spec/agent/wca/readme.md)、實作在 [impl.md](../../../spec/agent/wca/impl.md)

## 入口

- `webchat-llm <W> [--model M] [--effort E] [-t S] [--keep]`：wca 的 llm（llm 規範的 stdin、stdout）。有 `AOS_AGENT_SELF` 又有 `round` 時接著同一段對話、只送新的幾則；不然（例如 compact 那一趟）整段貼進一段用完就丟的對話。`--keep`：這次 W 本來要從頁面刪掉的那段留著（換新對話時的舊那段、用完就丟的那段）。叫 W 時一律帶 `--from`。裝好在 `bin/aos-webchat-llm`；寫在 wca 的 llm 那行。

## 模組

- `agentwca.py`：agent 這邊的 wca（agent.Agent 的 mixin）：`X wca session [-j] | new`，與 `webchat-llm` 回來的警告、超過 W 上限時的強制 compact 再重試。
- `wcllmcall.py`：`webchat-llm` 對 W 的各個呼叫，共用一個總時限（`-t`）。
- `wcllmsession.py`：同一段對話接著送：決定送什麼、送出去、收回覆。
- `wcllmrecord.py`：紀錄 `X/wca/session.json`（哪個 W 的哪一段、送到哪）與這一趟接不接得上（指紋）。
- `wcllmtext.py`：字的那半：貼上去的字、工具說明與提醒、讀回覆裡的 `aos-calls` 區塊、照頁面上限從前面切；字數以 UTF-16 單位算。

哪一隻是 wca 看它自己的 ext 清單有沒有寫 wca（宣告），不看 llm。
