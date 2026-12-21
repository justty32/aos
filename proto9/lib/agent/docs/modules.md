# agent 夾幾個模組的完整說明：agentextkern、agentextllm、agenthist、agenttools。

- `agentextkern.py`：X 那一級帶 kernel 時的 kernel 部分：執行中帶上與拿掉、做一次、開 `X/kernel/*.sock`、給工具的 `AOS_KERNEL`、停時讓它起的 proc 睡、起時叫醒。
- `agentextllm.py`：X 那一級帶 llm 時的那一塊（`lib/llm/kernel/llmkpart.py` 的 `LLMPart`）：`ext add llm` 當場開 `X/llm/.sock`、`ext rm llm` 像 llm kernel 停時、`X llm …` 不排 agent 的鎖、起時先能答再發 `started`、停時排在 timer 之後。
- `agenthist.py`：`agent history ls|append|rm|set|summarize`（`rm --all` 不檢查直接清空）和 `agent clear`（`h_clear`：停止中、eca 螢幕開著或正在開、compact 在跑、還有沒答完的輪就拒，退 1；過了才在鎖下清 eca 的 session／wca 的新對話標記、清 history、`usage.last` 變未知）；宣告了 eca 的 agent 上，rm、set、summarize 一進門就拒（退 2，什麼都不改；`agenthelp.py` 在 eca 上也不列這三個）。
- `agenttools.py`：工具（給模型的 tooldef、叫工具、外面來的 `agent tools call`），與叫 llm 的 env（`llm_env`；eca-llm 沒拿到 `AOS_AGENT_SELF` 時擋不擋，`llm_selfless`）。
- `image/agentmedia.py`：收模型回的圖（`media_reply`：全查過才抄；一次性 ask 只查、不抄；沒帶 image 就記 `not kept`）；`media_copy` 抄圖並暫保，`media_line` 排圖行，`media_note` 記沒留的圖行，`media_round` 收齊這一輪的圖與答案後的圖行。
