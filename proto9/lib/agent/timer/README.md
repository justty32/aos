agent 的 timer：跟著 agent 起的 timer proc，與 agent 跟它講話的那半。

# lib/agent/timer

← [lib](../../README.md)｜規範：[spec/agent/timer](../../../spec/agent/timer/readme.md)

## 入口

- `timerproc X`：agent X 自己起的 timer proc，有 timer 才起（不是 kernel 起的：不在任何 kernel 的 procs 裡，沒有自己的 ctl、state、log）。跟 agent 用 stdin、stdout 講話，一行一個 JSON：agent 交給它 `X agent timer add|rm|ls …`，它回結果、起好時說 `{"ready": true}`、叫不起來時請 agent 發 `timer_failed`。

## 模組

- `agenttimer.py`：agent 這邊（`TimerLink`）：有 timer（或有人叫 `agent timer …`）才起 `timerproc`、轉交、它結束了再起；沒有 timer 時 `ls` 自己答。
- `timercmds.py`：timer proc 裡 `add`、`rm`、`ls` 的做法、用錯時印的 usage（`timerusage.py` 的表）、時間的印法。
- `timerclock.py`：timer proc 的鐘：哪些 timer 到點、叫它們（`due`、`call`）、log 行與失敗時的 `timer_failed`。
- `timerlist.py`: reads the kept `list.json` and says why it cannot be used; the agent (which then does not start) and the timer proc both use it. It never writes. It also tells the agent whether there is anything to time (`holds`, `from_source`).
- `timersrc.py`: applies the timers in `S/agent/timer/timers.json` (S: the agent's source folder) to the list, by name.
- `timerwhen.py`：`add` 的 D（多久）與 T（時刻）怎麼讀。
- `timerusage.py`：timer 的字寫成純表：每個字的 usage、一句話、各參數的說明；agent 的 help 列（`agenthelpagent.py`）與 timer proc 用錯時印的 usage 都從它來。

## 這夾自己的做法

規範不要求的做法也寫在規範的 `impl.md`（`spec/agent/timer/impl.md`）。

- 清單存在 `X/agent/timer/list.json`。
- `ls` 的「上次返回碼」那一欄：還沒叫過印 `-`（規範定的）；上次到點叫不起來（沒有返回碼）印 `cannot-be-called`（規範 `main-detail.md` 定的）。`ls -j` 兩種的 `"last"` 都是 null，靠多的一個 `"cannot_call"`（true／false）分；清單裡每筆也存這個欄。
- 數字（在 `agentbase.py`）：timer 的指令最多等 timer proc 起好 15 秒（`TIMER_WAIT`）；起來 5 秒內就結束、或沒說起好就結束，算沒起成（`TIMER_FAILED_START`）；連三次沒起成就不再起（`TIMER_TRIES`）。閒著 60 秒就請 agent 收掉它（`timerclock.py` 的 `IDLE`）。
- The timer proc gets S as its second argument and applies `S/agent/timer/timers.json` before `ready`; when a request starts it, S is empty and nothing is applied; a timer from it has a `source` key in `list.json`; the names of source timers taken out with `rm` are kept there as `removed`.
