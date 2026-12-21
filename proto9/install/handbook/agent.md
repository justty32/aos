Agent: a running agent, you or another. You talk to it and steer it with requests to its root X; yourself is `$AOS_AGENT_SELF`. Mail, timers, hooks: own pages.

# what

## agent

A running proc that keeps a model, a conversation, tools and hooks together. People and programs talk to it and steer it with `X agent ...` requests.
Spec: `iface/agent/readme.md`

## round

A round starts when the agent takes in messages and goes on through model and tool calls until they are answered. Messages said during a round join it unless sent with `--queue`.
Spec: `iface/agent/main/main.md#/How many messages a round takes`

## from

Who said a message, given by the speaker with `--from` and never checked. Nobody fills it in for you.
Spec: `iface/agent/from.md#/No --from, no from`

## extensions

What the agent level adds to plain talk: goal, compact, image. `X agent ext ls` lists them; `X ext ls` lists the domains of the root.
Spec: `iface/agent/ext.md#/Two levels of ext`

## files

An agent keeps its state under `X/agent/`; how it stores it is up to the agent.
Spec: `iface/agent/main/restart.md#/Carry on from the instance`

# req

## say

- Give X a message and go on:
  `aos req X agent say --from "$AOS_AGENT_SELF" 'look at the build'`
- Have it answered on its own, after the round running:
  `aos req X agent say --queue 'and then the tests'`
- The answer to m3 later; without an id, the earliest reply not heard yet (else it waits):
  `aos req X agent listen m3`
  `aos req X agent listen`

Mind: without `--from` X does not know who spoke. `iface/agent/from.md#/--from`
Spec: `iface/agent/main/main.md#/say`
Spec: `iface/agent/main/main.md#/listen`

## ask

- Ask X and wait for the answer:
  `aos req X agent ask --from "$AOS_AGENT_SELF" 'is the build green'`
- Wait at most two minutes:
  `aos req X agent ask -t 120 'is the build green'`
- Several messages, one a line:
  `printf 'hi\nhow are you\n' | aos req X agent chat`

Mind: exit 3 means taken in but not answered yet; do not send it again, `listen` to the id on the last line. `iface/agent/main/main.md#/Exit code tells success`
Spec: `iface/agent/main/main.md#/ask`

## status

- See if X is idle, busy or paused:
  `aos req X agent status`
- See what its model calls used:
  `aos req X agent tokens`

Spec: `iface/agent/main/ctl.md#/agent status`
Spec: `iface/agent/tokens.md#/tokens`

## ctl

- Halt X between two steps:
  `aos req X agent ctl pause -t 30`
- Go on after the pause:
  `aos req X agent ctl resume`
- Drop the round running and the stopped ones:
  `aos req X agent ctl cancel`
- Run the rounds whose model call failed again:
  `aos req X agent ctl retry`

Mind: `agent ctl` has no stop; stopping X is `aos req X ctl stop`. `iface/agent/main/ctl.md#/agent ctl and proc's ctl are separate`
Spec: `iface/agent/main/ctl.md#/agent ctl`

## history

- See the last ten entries:
  `aos req X agent history ls -n 10`
- Add a note at the end:
  `echo 'the build is green' | aos req X agent history append`
- Take entries 3 to 5 out:
  `aos req X agent history rm 3-5`
- Start a new conversation:
  `aos req X agent clear`

All the words, the range forms (`rm -1`, `rm -3-`, `rm --all`) and `clear`: the page `doc/handbook/agent-history.md`.
Mind: pause X first when you change it while it runs. `iface/agent/main/ctl.md#/ctl pause`
Mind: on an eca, `rm`, `set` and `summarize` are refused (its CLI keeps the conversation); use `compact`, `clear` or `ctl cancel`. `iface/agent/eca/main.md#/history rm, set and summarize are refused`
Spec: `iface/agent/main/ctl.md#/history`

## system

- Print its system text:
  `aos req X agent system`
- Replace it:
  `aos req X agent system set < new-system.md`

Spec: `iface/agent/main/ctl.md#/system`

## llm

- See which model X uses:
  `aos req X agent llm`
- Change it, from the next call on:
  `aos req X agent llm set $AOS_HOME/bin/aos req L llm call --model M`
  (no `--from` is needed: the agent tells L who it is in stdin)
- Let one model call take longer:
  `aos req X agent llm timeout 600`

Mind: a failed call stops the round, and it is not tried again by itself. `iface/agent/main/llm.md#/Failed llm call`
Spec: `iface/agent/main/llm.md#/llm`
Spec: `iface/agent/timeout.md#/llm timeout`

## tools

- See the tools its model can call:
  `aos req X agent tools ls`
- Give it one more tool:
  `aos req X agent tools add $AOS_HOME/tool/base/now`
- Call a tool as its model would:
  `echo '{}' | aos req X agent tools call now`
- Take one away:
  `aos req X agent tools rm now`

More on tools: `doc/handbook/tool.md`
Spec: `iface/agent/main/llm.md#/tools`
Spec: `iface/agent/tools-call/main.md#/tools call`

## compact

- Shorten X's long conversation into one summary:
  `aos req X agent compact`
- Say what the summary must keep:
  `aos req X agent compact 'keep file paths and open work'`
- Shorten your own, a minute from now:
  `aos req "$AOS_AGENT_SELF" agent timer add --after 1m -t 600 -- $AOS_HOME/bin/aos req "$AOS_AGENT_SELF" agent compact`

Mind: it pauses X first, so never call it on yourself inside your own round. `iface/agent/compact/main.md#/compact pauses first`
Mind: an eca carrying claude (on Claude Code by default) asks the CLI (no -k), and fails while its screen is open. `iface/agent/eca/claude/compact.md#/compact is on by default`
Spec, its screen open: `iface/agent/eca/claude/compact.md#/No compacting for them while the screen is open`
Spec: `iface/agent/compact/main.md#/compact`
Spec, no compacting by itself: `iface/agent/compact/main.md#/No automatic compacting`
Spec, a hook you can register: `iface/agent/compact/impl.md#/compact_auto`

## goal

- Give X a goal it is reminded of until done:
  `aos req X agent goal set 'make the build pass'`
- See the goal and its reminders:
  `aos req X agent goal`
- Mark it done:
  `aos req X agent goal done`
- Drop it:
  `aos req X agent goal clear`

Mind: X must carry goal; if `agent ext ls` lacks it, `aos req X agent ext add goal` first. `iface/agent/goal/main.md#/Adding and removing goal`
Spec: `iface/agent/goal/main.md#/goal set`

## ext

- See the extensions X carries:
  `aos req X agent ext ls`
- Add one now:
  `aos req X agent ext add compact`

Spec: `iface/agent/ext.md#/Two levels of ext`

## timer, hook, mail

- Run something later:
  the page `doc/handbook/timer.md`
- Run something when an event happens:
  the page `doc/handbook/hook.md`
- Write to another agent:
  the page `doc/handbook/mail.md`
- Start an agent under you:
  the page `doc/handbook/kernel-agent.md`

Spec: `iface/agent/index.md`

# works

## round

How a message is answered, in the order it happens:

1. A message said to X joins the round running, or waits for its own round with `--queue`. `iface/agent/main/main.md#/How many messages a round takes`
2. Before each model call, `before_llm` hooks may block it. `iface/agent/hook.md#/Built-in events`
3. X runs its llm program once with the conversation and the tools. `iface/agent/main/llm.md#/Calling the llm`
4. A tool the model calls runs as a program, with `AOS_AGENT_SELF` in its env. `iface/agent/main/llm.md#/Calling a tool`
5. Model and tool calls go on until the messages are answered, and `done` fires. `iface/agent/hook.md#/done`
6. A failed model call stops the round; its messages stay and go along with the next one, or with `ctl retry`. `iface/agent/main/llm.md#/Failed llm call`

## restart

What a stop and a start keep, in the order it happens:

1. At a stop, an `ask` still waiting gets exit 3 and its message is kept. `iface/agent/main/restart.md#/ask at stop`
2. A kernel start or wake carries on from the instance: history, system, llm, tools, hooks, cwd. `iface/agent/main/restart.md#/Carry on from the instance`
3. Unanswered messages go along with the next round, and X comes back idle, not paused. `iface/agent/main/restart.md#/Messages unanswered at stop`
4. Stopped rounds and answers are kept, so `listen` still works. `iface/agent/main/restart.md#/Stopped rounds and answers are saved too`
5. `started` fires, then the timers start again. `iface/agent/timer/main.md#/timer when agent stops and starts`
6. A letter or a timer cannot wake a stopped agent; its kernel can. `iface/agent/timer/main.md#/It cannot wake itself`
