Agent history: the conversation of an agent, a list of numbered entries (1 is the first) you can read and change, and `clear`, which starts a new conversation. Ask the agent's root X; yourself is `$AOS_AGENT_SELF`. The short version is on the agent page.

# what

## history

The entries a model is shown each round: what was said, what it answered, what its tools returned. `agent history` reads and edits them; `agent clear` empties them and starts over.
Spec: `spec/agent/main/ctl.md#/history`

## range

A range is `N`, `A-B` or `A-`, and a negative number counts from the end: `-1` the last entry, `-3` the third from the end, `-3-` the last three, `2--2` from 2 to the one before the last. It is strict: a number outside the history is an error, not cut to fit (`ls -n 5` cuts, `ls -5-` does not).
Spec: `spec/agent/main/detail.md#/Ranges`

# req

## history ls, append

- `ls`: print entries with their numbers; a range or `-n 10` picks which:
  `aos req X agent history ls -n 10`
  `aos req X agent history ls -3-`
- What another agent X did last, each tool call with what it was given and gave back (without `--tools full`: one line a call):
  `aos req X agent history ls -n 10 --tools full`
- `append`: add one entry at the end, the text read from stdin (in a terminal it waits until Ctrl-D):
  `echo 'the build is green' | aos req X agent history append`

Spec: `spec/agent/main/ctl.md#/history`

## history rm

- `rm <range>`: take out a range of entries:
  `aos req X agent history rm 3-5`
  `aos req X agent history rm -1`
  `aos req X agent history rm -3-`
- `rm --all`: take out all of them, checking nothing:
  `aos req X agent history rm --all`

Mind: pause X first when you change it while it runs. `spec/agent/main/ctl.md#/ctl pause`
Mind: on an eca, `rm`, `set` and `summarize` are refused (its CLI keeps the conversation); use `agent compact`, `agent clear` or `agent ctl cancel`. `spec/agent/eca/main.md#/history rm, set and summarize are refused`
Spec: `spec/agent/main/ctl.md#/When history is changed`

## history set, summarize

- `set <n>`: replace entry n with the text read from stdin (in a terminal it waits until Ctrl-D):
  `echo 'fixed text' | aos req X agent history set -1`
- `summarize <range>`: replace a range with one entry holding the text read from stdin; no model is called, and `--role assistant` makes it an assistant entry:
  `echo 'we fixed the build' | aos req X agent history summarize 1-10`

Mind: for a summary written by the model, use `agent compact`. `spec/agent/compact/main.md#/compact`
Spec: `spec/agent/main/ctl.md#/history`

## clear

- Start a new conversation, the history emptied:
  `aos req X agent clear`
- A busy X: cancel its rounds first, then clear:
  `aos req X agent ctl cancel && aos req X agent clear`

It keeps X's goal, tools, hooks, timers, mail, token totals and the messages not taken in yet (they go into the new conversation); the last model call's token count becomes unknown. It prints nothing. On an eca the next round also starts a new CLI conversation (`eca close` first if its screen is open); on a wca, a new web chat session.
Mind: it refuses (exit 1, nothing changed) while a round is not answered yet (it names the message ids), while a compact runs, and while X is stopping; so an agent cannot clear itself inside its own round. `spec/agent/main/ctl.md#/clear`
Mind: `history rm --all` also empties the history, but checks nothing and changes nothing else. `spec/agent/main/ctl.md#/When history is changed`
Spec: `spec/agent/main/ctl.md#/clear`
Spec, an eca: `spec/agent/eca/clear.md#/clear on an eca`
