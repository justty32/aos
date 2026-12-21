fable 第一版設計的後半（compact-fix-1221）：status 行、wca 警告、規範與測試、順序與待問；前半在 03-fable設計.md。

## 5. Status line

One line in the same position, still starting with `compacting`, rewritten at each phase change:

```
compacting: waiting for a stop between steps since <t>, asked <t0>, gives up at <t0+300s>
compacting: before_llm hooks since <t>, asked <t0>, gives up at <t0+300s>
compacting: waiting for the screen since <t>, asked <t0>, gives up at <t0+300s>
compacting: model call since <t>, asked <t0>, gives up at <t+llm limit>
compacting: replacing history since <t>, asked <t0>
```

Times use the log format (`2026-12-21T15:02:11Z`).

I chose timestamps over elapsed seconds. The status file is written on change and the user reads it through `~/aos/mnt`; a seconds count would be stale there or need a ticker. "gives up at" answers "is it hung?" without knowing any limit. No `status` event is added, since line 1 does not change.

## 6. wca warning

The texts are constant, so the "not added again" rule keeps working:

```
wca: a turn was over the page limit and was compacted (forced)
wca: a turn was over the page limit and forced compacting failed: <reason>
wca: a turn was over the page limit and there was nothing to compact
```

The first is unchanged. `<reason>` is compact's reply on one line; the status rule cuts it at 300 characters. "Already running" and the new timeouts fall under the second. `ctl retry` follows in all three, as now. `compact()` should return a kind (compacted, nothing, failed, refused) internally so wca does not parse text.

## 7. Spec diffs and tests

**Spec**

- `compact/main.md`:
  - "compact pauses first": own hold, halting at the same points as `ctl pause`; status line per agent impl; the simplified bullets from item 3.
  - "compact resumes": the paragraph from item 3.
  - "compact fails": add "not at the model call within the implementation's limit" and "asked from inside the agent's own round (refused, no event)".
- `compact/main-detail.md`, "compact fails": after "finish anyway", the result is in the events and `X/log`.
- `compact/impl.md`, new "Time limit" section: the 300 s, what it covers, the three texts; recognition by peer pid for direct callers only.
- `agent/impl.md`, "agent status": the five `compacting: …` forms.
- `wca/long.md`, "Forced compacting": the warning says which of the three happened.

**Tests** (fake llm, fifo barriers)

1. Resume during the summary: say a message, `ctl resume`; the fake llm's call count stays 1 until release, then the round runs.
2. `ctl pause` during compact: still paused afterwards. Paused before compact: still paused (existing test).
3. Self-compact from a tool and from a blocking hook: immediate exit 1 with the text, round finishes, history identical. From a notify hook: not refused.
4. Timeout in each pre-model phase (tool on a barrier; blocking `before_llm` hook on a barrier; screen opening held if the fake eca allows): exit 1, phase named, history byte-identical, `paused` as before in both starting states, `compact_failed` sent, status line gone, next round runs.
5. Status line matches the regex at each barrier.
6. Second caller: exit 1, reply names the phase.
7. Caller killed during the model barrier: compact completes; the log has the result and "caller had left".
8. wca: three warnings from three setups (success, fake llm fails, short history).
9. `ctl stop` in each pre-model phase: abandoned, no `compact_failed`.

## Sequencing

This touches files other lines hold:

- `agentcompact.py` and `agentround.py` are claimed by image-gen-1221.
- `agentwca.py` is claimed by agent-clear-1221.
- Also touched: `agent_state.py`, `aosserve.py` (peer pid to the handler), `agentecacall.py`.

Land it after those two lines submit.

## NEEDS-USER (only if no precedent exists)

Tests need the 300 s shortened. If the tool-limit tests already have a way, use it. Otherwise:

- **(a)** The harness patches the constant in its scratch install: no name. Recommended.
- **(b)** An undocumented env var read only by compact.
- **(c)** Run the test at the real 300 s.

Work can proceed on (a) either way.

## Questions (design holds under either answer)

1. Does `self.children` separate what the round waits on from notify hooks?
2. Is `X agent status` computed live or read from the file, and does anything match the bare `compacting` line exactly (tests, `compact_auto`, handbook, `clear`)?
3. What does compact do today on an eca whose screen is open rather than opening? This design leaves it alone.
4. Does a request handler have the connection in hand for SO_PEERCRED?
5. Does `X/log` already get a line per compact result?
6. Does a hook's exit kill what it detached? This matters only for the optional `compact_auto` change.
