跑著的 agent 本身：原始碼夾的 `.exec`、Agent 類別與它的各部分；擴充與子領域的程式在底下各夾。

# lib/agent

← [lib](../README.md)｜規範：[spec/agent](../../spec/agent/readme.md)、實作的選擇在 [spec/agent/impl.md](../../spec/agent/impl.md)

## 入口

- `agent-src`：agent 原始碼夾 S 的 `.exec`（S/.exec 連到它）。kernel exec 起它、不帶字（`AOS_PROC_SELF` 是本體）：變成一隻跑著的 agent；帶字：一次性的 `S agent ask`，或唯讀印 S 的預設（`agent llm|system|tools ls|tools get|hook ls`）。

## 模組

`agent.py` 的 `Agent` 類別由下面這些 mixin 拼成，各管一塊：

- `agent.py`：Agent（state、status、警告）、`run`（跑著的那隻）與 `ask_once`（一次性）。
- `agentbase.py`：大家共用的 log（`log`）、回覆（`reply`）、讀字與檔的小工具；再匯入下面三個的名字，呼叫照舊用 `agentbase.X`，`write_file` 來自 `base/aosfile.py`。
- `agentbaseconst.py`：共用的常數（事件、env 名、返回碼、逾時、timer、mail、media、compact 的設定）。
- `agentbasecheck.py`：檢查：事件名、emit、絕對路徑、`--from`、範圍。
- `agentbasetext.py`：ask 逾時、停下、parked、agent 停時的英文字樣。
- `agentcalls.py`：`PROC/.sock` 與 `PROC/agent/.sock` 收的呼叫，分給各部分。
- `agentctl.py`：停，`agent ctl pause|resume|cancel|retry`。
- `agentdecl.py`：`X/.decl/` 的宣告（一個面向一個檔）；詳見 [docs/modules.md](docs/modules.md)。
- `agentext.py`：各級的 ext 清單（X、X agent、X eca、X wca），帶上與拿掉各名字的效果。
- `agentextkern.py`：X 那一級帶 kernel 時的 kernel 部分；詳見 [docs/modules.md](docs/modules.md)。
- `agentextllm.py`：X 那一級帶 llm 時的那一塊（`LLMPart`）；詳見 [docs/modules.md](docs/modules.md)。
- `agenthelp.py`：每一級的 `help`。
- `agenthelpwords.py`：各級收哪些字的表（`WORDS`），哪幾級由別的部分答。
- `agenthelpagent.py`：agent 那一域各級的列。
- `agenthelpflags.py`：say、ask、mail send、status 的旗標說明與型別欄位。
- `agenthelptimer.py`：timer 的 help 列（見 [docs/modules.md](docs/modules.md)）。
- `agenthist.py`：`agent history ls|append|rm|set|summarize`；eca 上 rm、set、summarize 一進門就拒（見 [docs/modules.md](docs/modules.md)）。
- `agenthook.py`：hook（notify 一列、blockable、before_tool 改參數、emit、`agent hook`）。
- `agentround.py`：主迴圈與一輪（收話、問 llm、跑工具、收尾）。
- `agentsave.py`：`PROC/agent/save.json` 的寫與讀。
- `agentsrc.py`：讀原始碼夾 S 的預設，與 S 和跑著的那隻共用的列表。
- `agenttalk.py`：say、listen；`TalkMixin` 繼承 `agentask.py` 的 ask、chat。
- `agentask.py`：ask（-t、-k；已交給 eca 正在跑的 CLI 那一輪的話逾時答 3）、chat。
- `agenttimeout.py`：llm 的時限與 `agent llm timeout`。
- `agenttools.py`：工具（tooldef、叫工具、`agent tools call`）與叫 llm 的 env（見 [docs/modules.md](docs/modules.md)）。
- `agentusage.py`：用量與 `agent tokens`。
- `image/agentmedia.py`：擴充 image 的圖（檢查、抄進 `X/agent/media/`、清掉）；`image/` 只有這個模組，沒有入口（規範 [spec/agent/image](../../spec/agent/image/readme.md)）。

- [attention/](attention/README.md)：擴充 attention（使用者前面的那條隊，規範 [spec/agent/attention](../../spec/agent/attention/readme.md)）；[butler/](butler/README.md)：執事那一側不叫模型的程式（抄信的 hook、確認文字、叫翻譯員）。各有自己的 README。

話與旗標怎麼切（第一個 `--` 之後全算話）用 `base/aosargs.py` 的 `parse_words`，say、ask、goal set、mail send、compact 共用。

## 這夾自己的做法

見 [docs/design.md](docs/design.md)：save.json 存什麼、被切斷時正在跑的那一輪、history 裡工具那則、子領域表（`agentext.DOMS`）、`X/meta.json` 的暫存檔。
