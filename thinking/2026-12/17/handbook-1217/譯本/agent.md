審閱用譯本，譯自 proto9/install/handbook/agent.md（未 commit 的工作樹，12-17），不是正本、不裝。

Agent：一隻跑著的 agent，你自己或別隻。你對它的根 X 送請求來跟它說話、操控它；你自己是 `$AOS_AGENT_SELF`。它的信、timer、hook 各有自己的頁。

# what

## agent

一個跑著的 proc，把模型、對話、工具、hook 放在一起。人和程式用 `X agent ...` 請求跟它說話、操控它。
Spec: `iface/agent/readme.md`

## round

一輪從 agent 收進訊息開始，經過模型呼叫和工具呼叫，直到訊息都答完。一輪進行中說的話會併進這一輪，除非用 `--queue` 送。
Spec: `iface/agent/main/main.md#/How many messages a round takes`

## from

誰說了這句話：由說話的人用 `--from` 自己給，沒人核對。不會有人替你填。
Spec: `iface/agent/from.md#/No --from, no from`

## extensions

agent 這一層在單純說話之外多帶的東西，例如 goal、compact、image。`X agent ext ls` 列出這些；`X ext ls` 列出這個根的領域。
Spec: `iface/agent/ext.md#/Two levels of ext`

## files

agent 把狀態放在 `X/agent/` 底下；怎麼存由 agent 決定。
Spec: `iface/agent/main/restart.md#/Carry on from the instance`

# req

## say

- Give X a message and go on:（給 X 一句話，不等）
  `aos req X agent say --from "$AOS_AGENT_SELF" 'look at the build'`
- Have it answered on its own, after the round running:（等這一輪跑完，單獨回這一句）
  `aos req X agent say --queue 'and then the tests'`
- Get the answer to message m3 later:（之後再拿訊息 m3 的回答）
  `aos req X agent listen m3`

Mind: 不給 `--from`，X 不知道是誰說的。`iface/agent/from.md#/--from`
Spec: `iface/agent/main/main.md#/say`
Spec: `iface/agent/main/main.md#/listen`

## ask

- Ask X and wait for the answer:（問 X 並等回答）
  `aos req X agent ask --from "$AOS_AGENT_SELF" 'is the build green'`
- Wait at most two minutes:（最多等兩分鐘）
  `aos req X agent ask -t 120 'is the build green'`
- Several messages, one a line:（好幾句，一行一句）
  `printf 'hi\nhow are you\n' | aos req X agent chat`

Mind: 退 3 表示收下了但還沒回答；不要再送一次，對最後一行的 id 用 `listen`。`iface/agent/main/main.md#/Exit code tells success`
Spec: `iface/agent/main/main.md#/ask`

## status

- See if X is idle, busy or paused:（看 X 是閒著、忙著還是暫停）
  `aos req X agent status`
- See what its model calls used:（看它的模型呼叫用了多少）
  `aos req X agent tokens`

Spec: `iface/agent/main/ctl.md#/agent status`
Spec: `iface/agent/tokens.md#/tokens`

## ctl

- Halt X between two steps:（讓 X 在兩步之間停下）
  `aos req X agent ctl pause -t 30`
- Go on after the pause:（暫停後繼續）
  `aos req X agent ctl resume`
- Drop the round running and the stopped ones:（丟掉正在跑的這輪和停住的那些）
  `aos req X agent ctl cancel`
- Run the rounds whose model call failed again:（模型呼叫失敗的那些輪再跑一次）
  `aos req X agent ctl retry`

Mind: `agent ctl` 沒有 stop；要停 X 是 `aos req X ctl stop`。`iface/agent/main/ctl.md#/agent ctl and proc's ctl are separate`
Spec: `iface/agent/main/ctl.md#/agent ctl`

## history

- See the last ten entries:（看最後十筆）
  `aos req X agent history ls -n 10`
- Add a note at the end:（在最後加一筆）
  `echo 'the build is green' | aos req X agent history append`
- Take entries 3 to 5 out:（拿掉第 3 到 5 筆）
  `aos req X agent history rm 3-5`

Mind: X 在跑時要改，先暫停它。`iface/agent/main/ctl.md#/ctl pause`
Spec: `iface/agent/main/ctl.md#/history`

## system

- Print its system text:（印出它的系統提示）
  `aos req X agent system`
- Replace it:（換掉它）
  `aos req X agent system set < new-system.md`

Spec: `iface/agent/main/ctl.md#/system`

## llm

- See which model X uses:（看 X 用哪個模型）
  `aos req X agent llm`
- Change it, from the next call on:（換掉，下一次呼叫起生效）
  `aos req X agent llm set $AOS_HOME/bin/aos req L llm call --model M`
- Let one model call take longer:（讓一次模型呼叫可以久一點）
  `aos req X agent llm timeout 600`

Mind: 呼叫失敗會停下這一輪，不會自己重試。`iface/agent/main/llm.md#/Failed llm call`
Spec: `iface/agent/main/llm.md#/llm`
Spec: `iface/agent/timeout.md#/llm timeout`

## tools

- See the tools its model can call:（看它的模型能叫哪些工具）
  `aos req X agent tools ls`
- Give it one more tool:（多給它一支工具）
  `aos req X agent tools add $AOS_HOME/tool/base/now`
- Call a tool as its model would:（照它的模型那樣叫一支工具）
  `echo '{}' | aos req X agent tools call now`
- Take one away:（拿掉一支）
  `aos req X agent tools rm now`

工具的更多說明：`doc/handbook/tool.md`
Spec: `iface/agent/main/llm.md#/tools`
Spec: `iface/agent/tools-call/main.md#/tools call`

## compact

- Shorten X's long conversation into one summary:（把 X 很長的對話縮成一段摘要）
  `aos req X agent compact`
- Say what the summary must keep:（交代摘要一定要留什麼）
  `aos req X agent compact 'keep file paths and open work'`
- Shorten your own, a minute from now:（一分鐘後壓縮你自己的）
  `aos req "$AOS_AGENT_SELF" agent timer add --after 1m -t 600 -- $AOS_HOME/bin/aos req "$AOS_AGENT_SELF" agent compact`

Mind: 它會先暫停 X，所以絕不要在你自己那一輪裡對自己叫；兩邊會互等。`iface/agent/compact/main.md#/compact pauses first`
Mind: 帶 claude 的 compact 項的 eca，這行是請 CLI 壓縮，畫面開著時會失敗。`iface/agent/eca/claude/compact.md#/No compacting for them while the screen is open`
Spec: `iface/agent/compact/main.md#/compact`
Spec，不會自己壓縮：`iface/agent/compact/main.md#/No automatic compacting`
Spec，可以自己註冊的 hook：`iface/agent/compact/impl.md#/compact_auto`

## goal

- Give X a goal it is reminded of until done:（給 X 一個目標，做完前一直提醒它）
  `aos req X agent goal set 'make the build pass'`
- See the goal and its reminders:（看目標和它的提醒）
  `aos req X agent goal`
- Mark it done:（標成做完）
  `aos req X agent goal done`
- Drop it:（丟掉它）
  `aos req X agent goal clear`

Mind: X 要帶 goal；`agent ext ls` 裡沒有的話，先 `aos req X agent ext add goal`。`iface/agent/goal/main.md#/Adding and removing goal`
Spec: `iface/agent/goal/main.md#/goal set`

## ext

- See the extensions X carries:（看 X 帶了哪些擴充）
  `aos req X agent ext ls`
- Add one now:（現在加一個）
  `aos req X agent ext add compact`

Spec: `iface/agent/ext.md#/Two levels of ext`

## timer, hook, mail

- Run something later:（晚點跑某個東西）
  見頁 `doc/handbook/timer.md`
- Run something when an event happens:（事件發生時跑某個東西）
  見頁 `doc/handbook/hook.md`
- Write to another agent:（寫信給另一隻 agent）
  見頁 `doc/handbook/mail.md`
- Start an agent under you:（在你底下起一隻 agent）
  見頁 `doc/handbook/kernel-agent.md`

Spec: `iface/agent/index.md`

# works

## round

一句話怎麼被回答，照發生的順序：

1. 對 X 說的話併進正在跑的那一輪，或用 `--queue` 等自己的一輪。`iface/agent/main/main.md#/How many messages a round takes`
2. 每次叫模型之前，`before_llm` 的 hook 可以擋下。`iface/agent/hook.md#/Built-in events`
3. X 帶著對話和工具跑一次它的 llm 程式。`iface/agent/main/llm.md#/Calling the llm`
4. 模型叫的工具當成程式跑，env 裡有 `AOS_AGENT_SELF`。`iface/agent/main/llm.md#/Calling a tool`
5. 模型呼叫和工具呼叫一直跑到訊息答完，然後發出 `done`。`iface/agent/hook.md#/done`
6. 模型呼叫失敗會停下這一輪；訊息留著，跟下一輪一起，或等 `ctl retry`。`iface/agent/main/llm.md#/Failed llm call`

## restart

停下再起來會留下什麼，照發生的順序：

1. 停的時候，還在等的 `ask` 拿到退 3，訊息留著。`iface/agent/main/restart.md#/ask at stop`
2. kernel 的 start 或 wake 從實例接著跑：歷史、系統提示、llm、工具、hook、cwd。`iface/agent/main/restart.md#/Carry on from the instance`
3. 沒回答的訊息跟下一輪一起，X 回來時是閒著，不是暫停。`iface/agent/main/restart.md#/Messages unanswered at stop`
4. 停住的輪和還沒拿的回答都留著，所以 `listen` 照樣能用。`iface/agent/main/restart.md#/Stopped rounds and answers are saved too`
5. 先發出 `started`，然後 timer 重新開始。`iface/agent/timer/main.md#/timer when agent stops and starts`
6. 信和 timer 都叫不醒停著的 agent；它的 kernel 可以。`iface/agent/timer/main.md#/It cannot wake itself`
