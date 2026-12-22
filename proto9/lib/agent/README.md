跑著的 agent 本身：原始碼夾的 `.exec`、Agent 類別與它的各部分；擴充與子領域的程式在底下各夾。

# lib/agent

← [lib](../README.md)｜規範：[spec/agent](../../spec/agent/readme.md)、實作的選擇在 [spec/agent/impl.md](../../spec/agent/impl.md)

## 入口

- `agent-src`：agent 原始碼夾 S 的 `.exec`（S/.exec 連到它）。kernel exec 起它、不帶字（`AOS_PROC_SELF` 是本體）：變成一隻跑著的 agent；帶字：一次性的 `S agent ask`，或唯讀印 S 的預設（`agent llm|system|tools ls|tools get|hook ls`）。

## 模組

`Agent` 由本體 mixin（見下）和各擴充 `PLUG` 的 mixin 拼成：

- `agent.py`：頂層：列擴充（`PLUGGED`）、拼 `Agent`、`run`（跑著的那隻）與 `ask_once`（一次性）。
- `agent_plug.py`：讀各擴充的 `PLUG` 表，鍵與掛點見 [docs/design.md](docs/design.md)。
- `agent_state.py`：Agent 的欄位、status、警告。
- `agentbase.py`：共用的 `log`、`reply`、讀字與檔的小工具；也匯出下面三個的名字與 `base/aos_file.py` 的 `write_file`，呼叫照舊用 `agentbase.X`。
- `agentbaseconst.py`：共用的常數（事件、env 名、返回碼、逾時、timer、mail、media、compact 的設定）。
- `agentbasecheck.py`：檢查：事件名、emit、絕對路徑、`--from`、範圍。
- `agentbasetext.py`：ask 逾時、停下、parked、agent 停時的英文字樣。
- `agentcalls.py`：`PROC/.sock` 與 `PROC/agent/.sock` 收的呼叫，分給各部分。
- `agentctl.py`：停，`agent ctl pause|resume|cancel|retry`。
- `agentext.py`：各級 ext 清單與帶上、拿掉的效果；本體的名字在 `EXT`，擴充的名字與開關在其 `PLUG` 的 `ext`。
- `agentextkern.py`：X 那一級帶 kernel 時的 kernel 部分；詳見 [docs/modules.md](docs/modules.md)。
- `agentextllm.py`：X 那一級帶 llm 時的那一塊（`LLMPart`）；詳見 [docs/modules.md](docs/modules.md)。
- `agenthelp.py`、`agenthelpwords.py`、`agenthelpagent.py`、`agenthelpflags.py`：各級 help：本體的列（`WORDS`，含 agent 域）、say 等的旗標說明；擴充的列由 `agent_plug` 併入 `Agent.WORDS`。
- `agenthist.py`：`agent history ls|append|rm|set|summarize`、`agent clear`；eca 上 rm、set、summarize 就拒（見 [docs/modules.md](docs/modules.md)）。
- `agenthook.py`：hook（notify 一列、blockable、before_tool 改參數、emit、`agent hook`）。
- `agentround.py`：主迴圈與一輪（收話、問 llm、跑工具、收尾）。
- `agentsave.py`：`PROC/agent/save.json` 的寫與讀。
- `agentfollow.py`：`X src diff`、`X src merge`（詳見 docs/modules.md）。
- `agentsrc.py`：讀原始碼夾 S 的預設，與 S 和跑著的那隻共用的列表。
- `agenttalk.py`：say、listen；`TalkMixin` 繼承 `agentask.py` 的 ask、chat。
- `agentask.py`：ask（-t、-k；已交給 eca 正在跑的 CLI 那一輪的話逾時答 3）、chat。
- `agenttimeout.py`：llm 的時限與 `agent llm timeout`。
- `agenttools.py`：工具（tooldef、叫工具、`agent tools call`）與叫 llm 的 env（見 [docs/modules.md](docs/modules.md)）。
- `agentusage.py`：用量與 `agent tokens`。
- `image/agentmedia.py`：擴充 image 的圖（檢查、抄進 `X/agent/media/`、清掉、收模型畫的圖）；沒有入口（規範 [spec/agent/image](../../spec/agent/image/readme.md)）。

- [attention/](attention/README.md)：擴充 attention（使用者前面的那條隊，規範 [spec/agent/attention](../../spec/agent/attention/readme.md)）；[butler/](butler/README.md)：執事那一側不叫模型的程式（抄信的 hook、確認文字、叫翻譯員）。各有自己的 README。

話與旗標怎麼切（第一個 `--` 之後全算話）用 `base/aos_args.py` 的 `parse_words`，say、ask、goal set、mail send、compact 共用。

## 這夾自己的做法

見 [docs/design.md](docs/design.md)：save.json 存什麼、被切斷的那一輪、history 裡工具那則、子領域表（`Agent.DOMS`）、擴充自己登記（`PLUG`）、`X/meta.json` 暫存檔。
