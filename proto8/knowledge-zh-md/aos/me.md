# `knowledge/aos/me.md` 的中文映照版，給人看；正本是 `knowledge/` 那份

> 正本：`proto8/knowledge/aos/me.md`，跟到正本 commit `10a3456ec`（正本這頁最後一次改動）。英文譯成繁體中文，鍵名、指令、路徑、程式碼、錯誤代號照原樣；每個標題前一行的粗體 `#/…` 是那一節在正本裡的尋址，別頁寫的 `aos/me.md#/…` 對的就是它。改請改正本，再照 [README](../README.md) 的做法跟上這份。

---

**`#/Who am I`**

# 我是誰

找出你自己的名字、你的 stack 裡有什麼，以及你可以改什麼。

你是一個 daemon 上的一個 proc。daemon 的表裡有一列是你：你的名字、你的 phase（running、stuck、stopped、sleeping ……；見 `aos/status.md`）、你的工作區、你的定義、你的 stack。

你的名字：你從裡面是不知道的。指令 `aos-agent ctl who` 會看 `$AOS_STACK`，找出 stack 包含它的那一列，印出名字。對你動作的工具（例如 `self_tools`）會幫你做這件事，所以你很少需要自己來。

你的 stack 裡有什麼：`aos/me.md#/What is in your stack`。

你可以改什麼：只有你 stack 裡你自己的複本，而且只能透過 `self_*` 工具。它們從不改你的定義：

- 你的工具箱：工具 `self_tools`，像這樣呼叫 `{"op": "add", "name": "<name>", "path": "tools/<name>"}`；所有呼叫和規則在 `aos/me/self_tools.md`。
- 你的腦的設定：工具 `self_llm`，像這樣呼叫 `{"op": "ls"}`；所有呼叫和規則在 `aos/me/self_llm.md`。
- 你的系統文字：工具 `self_system`，像這樣呼叫 `{"op": "get"}`；所有呼叫和規則在 `aos/me/self_system.md`。
- 你的對話歷史：工具 `self_history`，像這樣呼叫 `{"op": "ls"}`；所有呼叫和規則在 `aos/me/self_history.md`。
- 你對話裡的一件工作，做完時摺成一份摘要（只有 agent-fsm）：工具 `do_task`，像這樣呼叫 `{"op": "start", "task": "..."}`；所有呼叫和規則在 `aos/me/do_task.md`。
- 壓縮你的 agent-fsm 對話：怎麼回應 `[aos] compact:`、什麼會留下，以及 context_wrap 的控制，在 `aos/me/compact.md`；`/clear` 信（你的對話重新開始）在 `aos/me/compact.md#/clear: start the conversation over`；`/status`、`/usage` 和 `/exit` 信在 `aos/me/compact.md#/status, usage, exit: other slash letters`。
- 你的 hook（你身上發生某件事時會跑的程式）：工具 `self_hook`，像這樣呼叫 `{"op": "ls"}`；所有呼叫和規則在 `aos/me/self_hook.md`。
- 你要不要繼續：工具 `self_ctl`，像這樣呼叫 `{"op": "stop"}`；所有呼叫和規則在 `aos/me.md#/Stopping yourself: self_ctl`。

用內建範本做出來的 agent-fsm，這些裡面一開始只有 `self_tools`、`self_state` 和 `do_task`；`self_llm`、`self_system`、`self_history` 和 `self_ctl` 是關著的，`self_hook`（工具包的事件）不在裡面，直到你加上一個：`self_tools` `{"op": "add", "path_json": {"$env": "AOS_HOME", "$path": "/lib/tools/agent/self_llm"}}`（`self_tools` `{"op": "ls", "long": true}` 會顯示哪些是關著的）。用內建範本做出來的 eca 既沒有 `self_hook` 也沒有 `do_task`（`self_hook` 用同樣的方式加），同樣那四個 self 工具是關著的。

要看看你自己（名字、phase、工具、對話歷史大小、信箱、子 agent、資源），用 `{}` 呼叫 `self_state`；見 `aos/me.md#/Looking at yourself: self_state`。

你不可以改的：你的定義夾（`self_*` 工具改的是你的複本）、其他 agent 的 stack、daemon 的檔案、手動改 `history.jsonl`。規則：`aos/rules.md`。

如果你需要知道你到底有沒有在 daemon 底下跑：需要 daemon 的工具在你沒有時會回 `DaemonMissing` 或 `InstanceMissing`。`DaemonMissing` 表示 `AOS_DAEMON` 沒設，或它的資料夾不存在。`DaemonFailed` 表示 daemon 有設定、它的資料夾也存在，但在時限內沒有回覆（忙碌、暫停或掛了）。有設 `AOS_KERNEL` 時，查表會先問 kernel 表在哪裡（一封 `procs_state_path` 信）；3 秒內沒有回覆＝`KernelFailed`，而且工具不會退回去用 `AOS_DAEMON`。這時 `self_tools`、`subagent`、`agents_ctl` 和 `do_task` 之類的功能暫時不能用；要說出來。不要馬上重試；你可以晚一點再試一次。

**`#/What is in your stack`**

# 你的 stack 裡有什麼

你的 stack 是 `$AOS_STACK`，你存放狀態的資料夾。

- `history.jsonl`：你的對話，一行一則 JSON 訊息。你的身體會往裡面加。絕對不要手動改它；要改就用 `self_history`。
- `queue/`：你的佇列。人和其他 agent 把信丟在這裡；你照順序回覆。
- `letters.json`：`pending`＝你的身體已經拿走、還沒回覆的信；`dropped`＝最後 50 封它不會回覆的信（`letter`、`reason`：`bad` 壞掉的信、被 hook `blocked`，或交出去之後 `failed`；`at`）。你的身體寫它；`aos-agent ask` 和 `listen` 讀它，配合對話歷史列的 `aos` 鍵（`aos/body.md#/System text, history`），來找到某一封信的回覆。不要手動改。
- `tools.json`：你自己的工具登記表。裡面只放和定義那份的差異（`"$override"` 指向那個檔案；你移除的工具是 `null`）。由 `self_tools` 寫，不要手動改。
- `llm.json`：你的腦的覆蓋層（例如你用哪個模型）。由 `self_llm` 寫。
- `system.txt`：你自己的系統文字，當你用 `self_system` 設了一份的時候。
- `hookeds.json`：你自己的 hook，由 `self_hook` 寫；`hookeds/<name>/`：每個 hook 自己的資料夾。
- `subagents.json`：你自己的配額修改（`max_subagents`），當有人類設了的時候。
- `mailbox/`：給你的信（`aos/mailbox.md`）。
- `observed.jsonl`（agent-fsm）：每個腦的回答、每次工具呼叫各一列 JSON。腦的那一列有 `kind`（`think`，或 /compact 摘要時是 `compact`）、`letter`、`endpoint`、`model`、`reasoning_effort`、`usage`、`elapsed_ms`；工具的那一列有 `kind` `tool`、`name`、`code`、`elapsed_ms` 和幾個大小。`reasoning_effort` 是請求信送出的推理力度（kernel 回覆裡有自己的值時用那個），你的腦設定沒設時是 null。`model` 是端點包的模型名，看不出推理力度。你的身體盡力寫它（best effort）；`context_wrap` 從它讀 `usage`。
- `tools/<name>/`：你呼叫的每個工具各有一個暫用資料夾（只有那個工具在裡面寫東西時才會建立）。

哪些定義檔在這裡有你自己的複本，以及各自放什麼：`aos/definition.md#/Your own copy (overlay)`。

**`#/Looking at yourself: self_state`**

# 看看你自己：self_state

工具 `self_state` 就是對準你的 `aos-agent ctl state`。它只讀；什麼都不改。它不會自己放進你的提示裡：你想知道時就呼叫它。

- 總覽，每個部分一行：`{}`
- 某些部分的細節：`{"parts": ["history", "mailbox"]}`
- 每個部分的細節：`{"parts": ["all"]}`
- 要一個 JSON 物件而不是文字：加上 `"json": true`

十一個部分：`who`（名字、定義、工作區、stack；`parent`＝要求加你的那個人的 stack；`notify_box`＝要回報到哪裡（`subagent add` 會把它設成上層的 `<stack>/mailbox`；null＝回覆給你工作的那封信的 `reply_to`）；這兩個都是提出要求的人在 add 時寫的，不能證明是誰啟動你的；沒寫時是 null）、`state`（phase、你佇列裡的信、最後一次回覆）、`tools`、`llm`（腦的設定）、`system`（你的系統文字從哪來、大小和第一行）、`hooks`、`history`（多少則訊息、多大、最後幾則）、`mailbox`（在等的信）、`subagents`（你用 `subagent` 啟動的 agent，以及你的配額）、`resources`（照計的對象分組的限制：每個行程、uid、整個 agent；整個 agent 用掉的記憶體、cpu 時間和行程數；例如 `limits each process: mem_mb=1024 cpu_s=60, whole agent: mem_total_mb=2048, whole uid: procs=64; whole agent uses memory 50.0 MiB, cpu 1.2 s, 3 processes`）、`time`（現在時間、你已經開了多久）。

它只給事實和數字，不給建議。讀不到的部分會寫 `not available` 和原因；其他部分照樣顯示。

要改你自己就用 `self_tools`、`self_llm`、`self_history`、`self_hook`；要停掉你自己就用 `self_ctl`（見 `aos/me.md#/Stopping yourself: self_ctl`）。

**`#/Stopping yourself: self_ctl`**

# 停掉你自己：self_ctl

工具 `self_ctl` 會停止、暫停、讓睡著或移除你，也就是呼叫它的那個 agent。要對另一個 agent 這樣做，用 `agents_ctl`（見 `aos/agents.md#/Any agent on the table: agents_ctl`）。每個 op 在請求送出後就立刻返回。

- `{"op": "stop"}`：你在這一步結束時停下，可能在你回覆之前。你的 stack 會留著。有人跑 `aos-agent ctl start`，你就從那裡接著做。
- `{"op": "pause"}`：你在這一步之後停住不動。只有別人的 `aos-agent ctl resume` 能讓你繼續。
- `{"op": "sleep"}`：你立刻停下，就算在這一輪的中間也一樣。`aos-agent ctl wake` 或 daemon 重新啟動會讓你回來。
- `{"op": "rm"}`：你立刻離開 daemon 的表；你的 stack 會留著。只有 `aos-agent ctl add` 能讓你回來。
- `{"op": "rm", "purge": true}`：也刪掉你的 stack（你的對話歷史和裡面所有東西）。這無法復原。

在你的工作做完了、或你不可以再繼續時用它。錯誤：ArgumentsBad、OpUnknown、PhaseBad、CtlRejected、DaemonMissing、InstanceMissing。
