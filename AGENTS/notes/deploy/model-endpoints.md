← [回入口](index.md)｜上一份：[01-跨機與外部工具](machines.md)｜下一份：[03-換機](../../skills/setup-machine/SKILL.md)

## 模型端點

家機的 LiteLLM 已架好、跑在 `localhost:4000`（見 [01「外部工具與 env var」表](machines.md#外部工具與-env-var)），開工前仍先 `curl localhost:4000/v1/models` 看當下名單。公司 WSL 的 `:4000` 12-23 起是常駐的 systemd user unit `llm-proxy-4000.service`，歸 api-proxy 那隻 agent：別人不起、不停，連不上就回報；`/v1/models` 不用 key（12-23 看過），細節見同一張表。

**只走 LiteLLM `http://localhost:4000/v1`**。使用者 09-25 原話：「只許使用這個，想要啥模型都可以用，額度無上限，可以的話盡量用 codex／gpt 系；就是不能碰 LM Studio」。用之前先 `curl localhost:4000/v1/models` 看當下有哪些名字，強模型優先挑 gpt／codex 系。LiteLLM 沒開時才直連 `https://api.deepseek.com/v1`，金鑰只從環境變數 `DEEPSEEK_API_KEY` 讀，不印、不寫進檔。

**GPU 是他的**：他常在打遊戲，不准碰 LM Studio、不准用 LiteLLM 上的 `ollama-*`（本機、吃 GPU）、不准 `lms load`。`deepseek-*`、gpt、claude 這些雲端的不吃 GPU。

**aos 的 LLM 呼叫可以接真 AI**（使用者 2026-10-09 准許）：走同一個 LiteLLM，**不用 `lm-*`**（也不用 `ollama-*`），盡量用 gpt 系（`chatgpt-gpt-6-sol`、`chatgpt-gpt-6-astra` 等，帶 `-high`／`-max` 後綴可調推理強度）。token 額度、輸出長度、context 上限**全部拉到極限、不用省**；跑完一個大段落後再依實際消耗量訂限制。

`deepseek-chat` 是別名，回應的 `model` 欄寫 `deepseek-flash`；任何「回應 model 要等於設定」的檢查都要對它放行。

他明講可以用 LM Studio 時：一次只能載一顆，**換模型前先 `lms unload --all`**（VRAM 不夠會回看起來像端點壞掉的錯）；`lms ps` 看載了什麼（`/v1/models` 只代表下載了）；模型 id 用問的、不要猜。gemma 這類會先「想」的模型，想的字數算在 `max_tokens` 裡——冒煙測試不要設 `max_tokens`，要設就 1500 以上。

LiteLLM 的 `/v1/models` 有 `chatgpt-gpt-6-astra`、`chatgpt-gpt-6-sol`、`chatgpt-gpt-6-luna` 等（各帶推理強度後綴），不用 key；tools／`tool_calls` 驗過能通。真 agent 的試驗放 `~/aos/scratch/<線名-日期>/`（使用者 11-15 裁「4.a」，[aos-teams/06](../../skills/dispatch/hard-rules.md) 第 3 條）。

gpt 訂閱到期、是免費版，gpt 系只有 luna 能用（`chatgpt-gpt-6-luna`）；真模型實測一律指名 luna，等使用者說續訂了再改回來（原話第 355 段）。

**公司機只用 eca 驗真腦**：使用者 2026-11-11 原話「公司有lmstudio，但只有破爛小模型。所以建議都使用eca，實際的loop fsm agent需要回家測。」——公司這台的真腦驗收走 eca（haiku）；agent-fsm（loop／fsm）接真腦那段（gemma 等）記成回家測的續行點，不用公司 LM Studio 的小模型驗。假腦測試照跑。

需要帳號、付費、授權才能取得的：守鐵律 2（授權來源），當場問他，他不在就只記進度（見 [common/user.md](../../user.md)；進度記在 [progress.json](../../progress.json)、標「等使用者」）。
