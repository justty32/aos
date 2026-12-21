This file is the implementation file of the compact extension: the time limit before the model call, how a request from inside the agent's own round is recognized, the lines compact leaves in `X/log`, the two compacting hooks the standard implementation ships, where they are, and how their thresholds are set.

# compact: implementation

← [compact](readme.md)

Nothing in this file is required by the spec: another implementation may ship other hooks, choose other numbers, or ship none. For the llm time limit and "agent status": see "llm timeout" and "agent status" in the implementation file of aos-spec/agent. For `ctl stop`, the events and "compact fails": see main and its details.

## Time limit before the model call

compact waits at most min(the llm limit, 300 seconds) before the model call. The 300 cannot be changed; the llm limit is the one in force when compact is accepted, and the budget is fixed then (a later `agent llm timeout` does not move it). The time runs from acceptance and covers, in order:

- waiting for a stop between steps;
- picking and copying the range;
- the `before_llm` hooks, each hook's own limit cut to what remains (a hook cut this way is compact's timeout, not the hook's own failure);
- for an eca, the screen gate.

The model call keeps the llm limit; the wait before it does not eat into it. Replacing history waits on nobody and is not cut. So compact replies within the budget plus the llm limit.

When the time is up, compact fails: exit 1, `compact_failed` sent with the text after `compact failed: ` as the reason, history unchanged, and the hold dropped. One line per phase, with the seconds spent in each phase so far (printed like `2 s`, not `2.0 s`):

```
compact failed: timed out after 300 s before the model call, while waiting for a stop between steps (stop 300 s); history is unchanged. A request from a tool or hook of this agent's own round cannot work; ask from a notify hook, a timer, or after the round.
compact failed: timed out after 300 s before the model call, while running before_llm hooks (stop 212 s, hooks 88 s); history is unchanged
compact failed: timed out after 300 s before the model call, while waiting for the screen (stop 2 s, hooks 1 s, screen 297 s); history is unchanged
```

The second sentence, the hint, is only in the stop phase. The first number is the budget, not always 300. A `ctl stop` in any phase abandons compact first: no `compact_failed`. A model timeout keeps its own text and its `llm_failed` with `"timeout"`.

## A request from inside the round

A request is from inside the round when the calling process descends from what the round is waiting on now: its running tool, a blocking hook it runs, or its model call. compact reads the caller's pid from the socket (a request on this machine's socket) and follows its parent chain, the caller itself included, up to a fixed depth. A pid that is 0, missing or gone is not inside. Notify hooks are not what the round waits on, so a request from one (such as `compact_auto`) is not refused. A request from `agent tools call` on its own is not from the round either.

Such a request is refused before anything starts: exit 1, no event, nothing changed. The bracket is `(tool <name>)`, `(hook <name>)` or `(the model call)`:

```
compact refused: this request comes from inside this agent's running round (tool <name>), and compact can start only when that step is over. Ask from a notify hook, a timer, or after the round.
```

An eca's CLI tool or MCP server descends from the model call, so it gets the `(the model call)` form. A caller that is not recognized is not refused: it goes through a relay, or from another machine or pid namespace, or it is an eca whose screen is open (its CLI runs under tmux, not under the model call). It meets the time limit above and gets its hint.

## The second request and `X/log`

While one compact runs, another gets exit 1 and the time it has run, worked out when asked:

```
compact refused: one is running already (model call for 42 s, asked 95 s ago); it finishes by itself, and its result goes to the compacted or compact_failed event and X/log
```

The bracket names the phase and how long it has lasted (`waiting for a stop between steps for …`, `before_llm hooks for …`, `waiting for the screen for …`, `model call for …`, `replacing history for …`). A caller that gives up or disconnects does not cancel the compact.

Each result leaves one line in `X/log`: compacted, nothing to compact, or failed with the reason, with the seconds taken in all. Refusals leave no line.

## No automatic compacting

Two notify hooks ship in `$AOS_HOME/lib/agent/compact/`. Neither is registered by default. Register one with its absolute path or a replaced word (see "Words with $" in aos-spec/base/req), for example `X agent hook llm add $AOS_HOME/lib/agent/compact/compact_auto`.

### compact_auto

- Event: `llm`. When the call's usage `ctx` (`in` when there is no `ctx`) is over the line, it calls `X agent compact`.
- The line is the number in `X/agent/compact_at` (one line); 100000 when there is none.
- It leaves alone the summary's own call, a call with no usage, an agent on an llm run with `--fresh` (`eca-llm`, and the three direct programs in the implementation file of aos-spec/llm), and an eca whose CLI compacts by itself: one carrying claude, with the compact item, which it carries by default (see "Automatic compacting is the CLI's" and "compact is on by default" in aos-spec/agent/eca/claude). It asks the agent which case it is (`X agent compact --who`, not in its help).
- Right after a compact it waits until 12 entries follow the summary, unless the usage is over 1.5 times the line.

### compact_idle

- Event: `done`. Each `done` sets one timer on X, named `compact-idle`, that calls `X agent compact` after a time. A new round before then moves the timer.
- The time is in `X/agent/compact_idle` (one line, a timer duration such as `3600` or `1h`); 1 hour when there is none.
