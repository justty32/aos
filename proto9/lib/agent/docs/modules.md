# agent 夾幾個模組的完整說明：agentdecl、agentextkern、agentextllm、agenthist、agenthelptimer、agenttools。

- `agentdecl.py`：`X/.decl/` 的宣告（一個面向一個檔：`x.json`、`agent.json`、`eca.json`…）：`.sock` 開好之後整夾重寫，之後每次 ext 呼叫重寫變了的、刪拿掉的；字照 help 同一張表（`agenthelpwords.WORDS` 等，轉法在 `base/aosdeclw.py`）。
- `agentextkern.py`：X 那一級帶 kernel 時的 kernel 部分：執行中帶上與拿掉、做一次、開 `X/kernel/*.sock`、給工具的 `AOS_KERNEL`、停時讓它起的 proc 睡、起時叫醒。
- `agentextllm.py`：X 那一級帶 llm 時的那一塊（`lib/llm/kernel/llmkpart.py` 的 `LLMPart`）：`ext add llm` 當場開 `X/llm/.sock`、`ext rm llm` 像 llm kernel 停時、`X llm …` 不排 agent 的鎖、起時先能答再發 `started`、停時排在 timer 之後。
- `agenthist.py`：`agent history ls|append|rm|set|summarize`；宣告了 eca 的 agent 上，rm、set、summarize 一進門就拒（退 2，什麼都不改；`agenthelp.py` 在 eca 上也不列這三個）。
- `agenthelptimer.py`：timer 的 help 列，起來時從 timer 的宣告（`timer/timerdecl.py`）做出來；讀不到就一行說讀不到。
- `agenttools.py`：工具（給模型的 tooldef、叫工具、外面來的 `agent tools call`），與叫 llm 的 env（`llm_env`；eca-llm 沒拿到 `AOS_AGENT_SELF` 時擋不擋，`llm_selfless`）。
