跑著的 agent 本身：原始碼夾的 `.exec`、Agent 類別與它的各部分；擴充與子領域的程式在底下各夾。

# lib/agent

← [lib](../README.md)｜規範：[spec/agent](../../spec/agent/readme.md)、實作的選擇在 [spec/agent/impl.md](../../spec/agent/impl.md)

## 入口

- `agent-src`：agent 原始碼夾 S 的 `.exec`（S/.exec 連到它）。kernel exec 起它、不帶字（`AOS_PROC_SELF` 是本體）：變成一隻跑著的 agent；帶字：一次性的 `S agent ask`，或唯讀印 S 的預設（`agent llm|system|tools ls|tools get|hook ls`）。

## 模組

`agent.py` 的 `Agent` 類別由下面這些 mixin 拼成，各管一塊：

- `agent.py`：Agent（state、status、警告）、`run`（跑著的那隻）與 `ask_once`（一次性）。
- `agentbase.py`：大家共用的常數（事件、env 名、返回碼、逾時、timer、mail、compact 的設定）、log、英文字樣與小工具。
- `agentcalls.py`：`PROC/.sock` 與 `PROC/agent/.sock` 收的呼叫，分給各部分。
- `agentctl.py`：停，`agent ctl pause|resume|cancel|retry`。
- `agentdecl.py`：`X/.decl/` 的宣告（一個面向一個檔：`x.json`、`agent.json`、`eca.json`…）：`.sock` 開好之後整夾重寫，之後每次 ext 呼叫重寫變了的、刪拿掉的；字照 help 同一張表（`agenthelpwords.WORDS` 等，轉法在 `base/aosdeclw.py`）。
- `agentext.py`：各級的 ext 清單（X、X agent、X eca、X wca），帶上與拿掉各名字的效果。
- `agentextkern.py`：X 那一級帶 kernel 時的 kernel 部分：執行中帶上與拿掉、做一次、開 `X/kernel/*.sock`、給工具的 `AOS_KERNEL`、停時讓它起的 proc 睡、起時叫醒。
- `agentextllm.py`：X 那一級帶 llm 時的那一塊（`lib/llm/kernel/llmkpart.py` 的 `LLMPart`）：`ext add llm` 當場開 `X/llm/.sock`、`ext rm llm` 像 llm kernel 停時、`X llm …` 不排 agent 的鎖、起時先能答再發 `started`、停時排在 timer 之後。
- `agenthelp.py`：每一級的 `help`。
- `agenthelpwords.py`：各級收哪些字的表（`WORDS`），哪幾級由別的部分答。
- `agenthelpagent.py`：agent 那一域各級的列。
- `agenthelpflags.py`：say、ask、mail send、status 的旗標說明與型別欄位。
- `agenthelptimer.py`：timer 的 help 列，起來時從 timer 的宣告（`timer/timerdecl.py`）做出來；讀不到就一行說讀不到。
- `agenthist.py`：`agent history ls|append|rm|set|summarize`；宣告了 eca 的 agent 上，rm、set、summarize 一進門就拒（退 2，什麼都不改；`agenthelp.py` 在 eca 上也不列這三個）。
- `agenthook.py`：hook（notify 一列、blockable、before_tool 改參數、emit、`agent hook`）。
- `agentround.py`：主迴圈與一輪（收話、問 llm、跑工具、收尾）。
- `agentsave.py`：`PROC/agent/save.json` 的寫與讀。
- `agentsrc.py`：讀原始碼夾 S 的預設，與 S 和跑著的那隻共用的列表。
- `agenttalk.py`：say、listen；`TalkMixin` 繼承 `agentask.py` 的 ask、chat。
- `agentask.py`：ask（-t、-k；已交給 eca 正在跑的 CLI 那一輪的話逾時答 3）、chat。
- `agenttimeout.py`：llm 的時限與 `agent llm timeout`。
- `agenttools.py`：工具（給模型的 tooldef、叫工具、外面來的 `agent tools call`），與叫 llm 的 env（`llm_env`；eca-llm 沒拿到 `AOS_AGENT_SELF` 時擋不擋，`llm_selfless`）。
- `agentusage.py`：用量與 `agent tokens`。
- `image/agentmedia.py`：擴充 image 的圖（檢查、抄進 `X/agent/media/`、清掉）；`image/` 只有這個模組，沒有入口（規範 [spec/agent/image](../../spec/agent/image/readme.md)）。

- [attention/](attention/README.md)：擴充 attention（使用者前面的那條隊，規範 [spec/agent/attention](../../spec/agent/attention/readme.md)）；[butler/](butler/README.md)：執事那一側不叫模型的程式（抄信的 hook、確認文字、叫翻譯員）。各有自己的 README。

說的話與旗標怎麼切（第一個 `--` 之後全算話，前面旗標在哪都認）用的是 `base/aosargs.py` 的 `parse_words`，say、ask、goal set、mail send、compact 共用。

## 這夾自己的做法

- **save.json 存什麼**：`agentsave.SAVED` 那幾樣（id 計數、llm、llm 時限、system、history、tools、`--desc`、hooks、goal、`cwd set`、用量、信箱），加上停下的輪（`groups`）。ext 清單不放這裡，放在各級的 `meta.json`。
- **被切斷時正在跑的那一輪**：存在 `groups` 裡，`"where": "running"`，另帶 `"kind": "stalled"|"parked"`；起來讀到它就照正常停下的那條路收。一輪正常結束後這一筆就不在了。
- **history 裡工具那則**：除了 id 與結果，多存 `name`、`ok` 兩欄。
- **子領域在一處列**：`agentext.DOMS` 一張表寫有哪些子領域（agent、eca、wca）與各自認得的擴充；`X ext ls`、`X <領域> ext …` 的分派、原始碼夾各級的讀法、本體各級 `meta.json` 都照這張表走，加子領域改這張表。各擴充自己的開關（eca-a2a 看 eca 那一級、goal 等看 agent 那一級）寫在各自的程式裡，不在表裡。
- **`X/meta.json` 的暫存檔**：寫 X 那一級的清單時，暫存檔放在 `X/agent/`，頂層不多出東西；寫時先讀檔、只換 ext 那四個鍵，別的鍵照留。
