fable 第一版設計（compact-fix-1221）：compact 用自己的 hold 不再借 ctl pause、模型前 300 s、自呼叫靠 peer pid 立即拒絕、status 改時間戳；原文照錄。

# Design: compact-fix-1221

One change carries items 1, 3 and 4: compact stops using `ctl pause` and holds the agent with its own internal flag. No new flag, request word, conf key or file is needed; the only possible NEEDS-USER is a test knob (end).

## 1. Deadline

**What is bounded.** Two consecutive budgets:

- **Before the model call: 300 s, fixed.** It runs from acceptance and covers the stop between steps, picking and copying the range, `before_llm` hooks and the eca screen gate. It is the tool limit, the longest non-model step; a longer wait means "busy, try later".
- **Model call: the llm limit**, exactly as today; waiting does not eat into it.
- **Commit** (compare and replace) waits on nobody and is not cut off; a good summary is not thrown away.

So compact replies within 300 s + llm limit. The 300 lives in `compact/impl.md` ("cannot be changed", like the tool limit) and beside the other constants in code.

**Enforcement.** The stop wait is a timed wait. Each hook's limit is capped to what remains, with a check between hooks. `llm_begin('compact')` takes the deadline for its `screen_opening` loop.

**When it runs out.** This is "compact fails": exit 1, `compact_failed` sent (reason = the text after the prefix), history untouched. Exit 3 is not used, because nothing stays pending. One format, with the phase and per-phase seconds:

```
compact failed: timed out after 300 s before the model call, while waiting for a stop between steps (stop 300 s); history is unchanged. A request from a tool or hook of this agent's own round cannot work; ask from a notify hook, a timer, or after the round.
compact failed: timed out after 300 s before the model call, while running before_llm hooks (stop 212 s, hooks 88 s); history is unchanged
compact failed: timed out after 300 s before the model call, while waiting for the screen (stop 2 s, hooks 1 s, screen 297 s); history is unchanged
```

The second sentence appears only in the stop phase. A model timeout keeps today's text and its `llm_failed` with `"timeout"`.

**Withdrawing the pause.** Compact sets an internal hold; the round loop and `step()` wait `while paused or hold`. Compact never writes `paused`, so `was_paused` and its restore disappear. On every exit, `finally` drops the hold and notifies. A pause someone else asked for stays because compact never touched it.

## 2. Self-compact: refuse, immediately

**Recognition.** Read the caller's pid with SO_PEERCRED and walk the `/proc` parent chain. If an ancestor is the child the round is waiting on right now (the running tool, the blocking hook, or the round's llm child), refuse before starting. A vanished pid or a relayed caller counts as "not self".

Notify hooks must not match, or `compact_auto` breaks. If `self.children` does not tell them apart, the round records the pid it is waiting on.

**Reply.** Exit 1, no event, nothing changed:

```
compact refused: this request comes from inside this agent's running round (tool <name>), and compact can start only when that step is over. Ask from a notify hook, a timer, or after the round.
```

The bracket is `(tool <name>)`, `(hook <name>)` or `(the model call)`. An eca CLI tool or its MCP server descends from the llm child, so it gets the `(the model call)` variant at once as command output.

**Unrecognized callers** (relay, peer machine, via another agent) hit the 300 s stop limit and get the hint above. The design holds without recognition; recognition only makes the refusal instant and exact.

**Why not schedule.** It would need "accepted, result unknown" (exit 3) on compact, a new meaning, and the tool could not see the result anyway.

## 3. Resume vs compact

The hold is separate from `paused`; both stop rounds at the same two points. While compact runs:

| Request | Effect during compact | Reply |
|---|---|---|
| `ctl resume` | Clears only `paused`; rounds continue when compact is done | Unchanged, exit 0 |
| `ctl pause` | Sets `paused`; the agent stays paused after compact (it used to be resumed) | Unchanged; waits for the stop as today |
| `ctl retry` | Queued, taken after compact | Unchanged, exit 0 |
| New messages | Accepted, taken after compact | Unchanged |
| `ctl cancel` | Allowed; a changed range makes compact fail on compare | Unchanged |
| `ctl stop` | Abandons compact in every phase, no `compact_failed` | Unchanged |

- **No second model call:** both round waits use one predicate (`paused or hold`), so the brief's resume hole closes there.
- **Error that disappears:** "resumed (by someone else) before it came to a stop" can no longer happen.
- **Status line 1** stays `paused` while compact holds the agent, so nothing visible changes there.

**main.md sentence**, replacing "A `ctl pause` from someone else during compact cannot be distinguished … so still resume":

> compact holds the agent by itself, apart from `ctl pause`. A `ctl pause` during compact is kept: the agent stays paused when compact is done. A `ctl resume` during compact takes back only a `ctl pause`: the agent goes on when compact is done.

The "already paused when called" bullet becomes "compact does not change whether the agent is paused by `ctl pause`". `ctl.md` needs no edit; these sentences live on compact's page.

## 4. Caller timeout

Status shows a compact with times whether or not anyone still waits (item 5). The second-caller reply, exit 1, keeps today's substring:

```
compact refused: one is running already (model call since 2026-12-21T15:02:11Z, asked 2026-12-21T15:01:13Z); it finishes by itself, and its result goes to the compacted or compact_failed event and X/log
```

Every compact result also goes to `X/log` as one line with seconds taken. If writing the reply fails, add `compact: the caller had left before the reply`. Detection is at reply time only; nothing watches the socket.

Optional, no name needed: `compact_auto` can send its request detached and exit, so it stops holding the shared notify worker for up to 60 s.

後半（§5 起）在 [03b-fable設計續.md](03b-fable設計續.md)。
