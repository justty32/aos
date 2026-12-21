This file contains main of the compact extension: the four parts of being an extension, five compacting steps (hold, select, summarize, replace, resume), failure, events, automatic compacting, and usage.

# compact: main

← [compact](readme.md)

`ext` and the meta of the source folder: see aos-spec/base/ext. How times are written: see "Format" in the log of aos-spec/proc. timer: see aos-spec/agent/timer. ctl pause, ctl resume, the reply on ctl stop, "agent status" and its implementation file, history summarize, llm, a failed llm call, parking, `"round"`, `before_llm`, `llm_failed`, `parked`, the `llm` event, emit, usage, "Carry on from the instance", and the llm time limit: see aos-spec/agent. `"media"`: see aos-spec/agent/image. Below, X is the endpoint of an agent.

## As an extension

### Who can add compact

An agent can carry compact at the agent level (`X agent ext`); there are no other preconditions.

### Adding and removing compact

- To carry compact from the start, list `compact` in `"ext"` in the source folder's agent-level meta (by default `S/agent/meta.json`).
- While running, `X agent ext add compact` adds it immediately.
- `X agent ext rm compact` removes it immediately, preventing further calls to `X agent compact`. Do not remove hooks or timers others set up to call it. A compact in progress still finishes.

### Where compact's things are

Requests: `X agent compact …`, a request to agent. There is nothing to save or store in the instance.

### compact when X stops and starts again

Nothing is saved in the instance. After a stop and a start, an unfinished compact does not continue, and history stays as it was at stop. For `ctl stop` during a compact, see "compact fails".

## Compacting once

### compact

`X agent compact [-k|--keep K] [instructions]`: compact once and reply only when done.

- Instructions can also come through stdin. They are for the summary-writing model, for example "keep file paths and unfinished work".
- When instructions follow argv, split them from flags as in agent's say, treating the instructions as that rule's message.

### compact pauses first

compact holds the agent by itself and halts it at the same two points as `ctl pause`: if idle, at once; if a round is in progress, at the next point between steps. Keep accepting new messages while held, but take them into a round only after compact finishes.

- During compact, the first line of `X agent status` is `paused`, with an extra `compacting…` line (see "agent status" in the implementation file of aos-spec/agent).
- compact does not change whether the agent is paused by `ctl pause`.
- A pause asked for before but not reached yet (for example `ctl pause -t` that returned 3) is no matter: compact waits for the stop itself, so a round's model call and compact's never run at once.
- Run only one compact at a time. If one is already running, return a non-zero exit code, explain in English on stdout, change nothing, and send no event.
- A request from inside this agent's own running round (a tool, a blocking hook, or the model call of that round) is refused at once the same way, when the implementation can tell (see its implementation file): compact can start only when that step is over.
- Before the model call, compact waits at most the implementation's limit. Not reaching the model call in time is "compact fails".

### Which part is replaced

Keep the last K entries (default 6); replace earlier entries with one summary entry.

- Do not split an assistant entry containing calls from its tool results (see details).
- Do not replace unanswered messages (in the current, stopped, or parked rounds): end the replacement range before the first unanswered message.
- Rewrite any earlier summaries in that range into the new summary.
- If fewer than 2 entries would be replaced, do nothing, return exit code 0, print one line `nothing to compact` on stdout, and send no event. Continue per "compact resumes".

### Writing the summary

Ask the agent's own llm once (the one printed by `X agent llm`, with arguments recorded by `llm set`), as in a normal agent llm call. For stdin, see details.

- Include no `"round"` (this is not a round) or extra marker: to the llm, this is an ordinary call (it carries `"agent"` like any agent llm call). Do not put the final request entry in history.
- Send the replacement range unchanged, including `"media"` in entries with images. If the llm takes no images, treat it as a failed llm call under "compact fails" and leave history unchanged.
- A reply carrying `"media"` (the model returned images while writing the summary) is like a reply containing calls: it counts as "compact fails", and the images are not taken in.
- Use the normal model-call path: send `before_llm` (which a `-b` hook can block) and `llm_failed`, with the extra key `"compact": true` in event JSON.
- Use the same llm time limit: on timeout, kill the call per agent's llm limit, write the log line, and send `llm_failed` with `"timeout"`. This counts as "compact fails".

### Replacing with the summary

Replace the range with one entry per `history summarize` (for its form, see details).

- The summary is plain text: do not keep images from replaced entries. Images in the last K retained entries stay unchanged.
- Do not keep the replaced original text.
- Read the range again before replacing it. If it differs from when the model was asked (changed by `history rm` or `set`, a round removed by `ctl cancel`, …), do not replace it; this counts as "compact fails". Compare first, then replace. If another change occurs between comparison and replacement, follow "When history is changed" in aos-spec/agent: whoever makes an inconsistent partial change handles it.
- On success, stdout is one line, for example `compacted 58 entries into 1, kept 7`.

### compact resumes

compact holds the agent by itself, apart from `ctl pause`. A `ctl pause` during compact is kept: the agent stays paused when compact is done. A `ctl resume` during compact takes back only a `ctl pause`: the agent goes on when compact is done.

### compact fails

If no llm is set, the llm call fails (any non-zero code, including 3), `before_llm` blocks it, the summary is empty, the reply contains calls or images, history changed, or the model call is not reached within the implementation's limit (waiting for a stop between steps, `before_llm` hooks, or the screen), leave history entirely unchanged. Return exit code 1 with the reason in English on stdout. Continue the earlier work per "compact resumes". For edge cases, see details.

## Events and usage

### The two compact events

compact sends two events with emit; the names are not reserved:

- `compacted`: `{"agent", "replaced": <entries replaced>, "kept": <entries kept>}`
- `compact_failed`: `{"agent", "reason": <reason>}`

There is no `before_compact`. To block compact, register a `-b` hook on `before_llm` and check `"compact": true`.

### No automatic compacting

The spec does not compact automatically. To do so, register a hook that watches usage (for example on agent's `llm` event) or use timer to call `X agent compact`. One such hook ships as syntactic sugar. Its location, threshold settings, and prevention of duplicate triggers are up to the implementation. It does not call compact for an agent where every round is a new conversation.

To judge conversation size from usage, use `ctx` if present; otherwise, use `in`. `in` may sum every trip in one call and be several times the conversation size, causing false triggers. The shipped hook checks usage this way.

### compact's usage

- last: exclude the summary-writing call. After compact replaces the conversation, last becomes unknown until the next model call.
- total: include compact calls.
- Built-in event `llm`: send it for the summary-writing call too, with the extra key `"compact": true` in event JSON.
