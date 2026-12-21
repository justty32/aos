fable's design (round 1) for clear, history rm --all, negative ranges and listen with no id; condensed by opus, decisions kept verbatim in substance.

# Design (fable, round 1)

## 1. `agent clear`

Starts a new conversation: the agent keeps what it is, forgets what was said. It is to `history rm --all` what `compact` is to `history summarize`.

- Changes: history emptied; `usage.last` becomes unknown (as compact); on an eca, the stored CLI session id is forgotten so the next round starts a new CLI conversation.
- Keeps: goal, token totals, `n`/`known`/`answers` (ids never reused; `listen m3` still works), inbox, tools, hooks, mail, timers, system prompt. Images: next save drops them.
- Unfinished rounds (running, stalled, parked, retry-queued): refuse, exit 1, nothing changed: `cannot clear: m4, m5 are not answered yet; wait for them, or run "agent ctl cancel" first`. Reasons: clearing under a live round leaves tool results without calls; an implicit cancel is hidden magic; compact also refuses on unanswered rounds; the full reset is two literal commands. So an agent cannot clear itself from inside its own round.
- Check and clear under one lock. A compact writing its summary then fails with its existing "history changed" error.
- eca: not a direction question (compact already acts on the CLI conversation). Empties the record and forgets the session id (the only way that truly clears on all four CLIs; `/clear` over ACP does not on agy). The CLI's own transcript is not deleted. Screen open: exit 1 `cannot clear: the screen is open; close it and run clear again`. eca help shows `clear`; the eca refusal of `history rm|set|summarize` also names `agent clear`.
- Event: none (no history change emits today; caller gets the exit code; cheap to add later). A later `cleared` would be a new name.
- No flags; extra arguments → `usage: agent clear`, exit 2. Success: no output, exit 0. Empty history: exit 0 (on an eca still forgets the session).
- Help row: `clear    start a new conversation: history emptied; goal, tools, mail and counters kept`.

## 2. `history rm --all`

The raw record edit with range "everything": no round checks, no event, no output, `usage.last` untouched. Empty history: exit 0 (unlike `rm 1-`). With a range: exit 2 `usage: agent history rm <range> | --all`. Only the exact string `--all` (no `-a`). eca: refused like every `rm`. Spec sentence: "`history rm --all` edits the record and checks nothing; `clear` starts a new conversation: it refuses while a round is unfinished, resets `usage.last`, and on an eca also starts a new CLI conversation."

## 3. Ranges

```
range = index | index "-" | index "-" index
index = digits  (1 is the first)  |  "-" digits  (-1 is the last)
```

A leading `-` is a sign; the separator is the first `-` after the first number. `-K` → N−K+1. Resolved under the lock. Examples (N=10): `3`, `3-5`, `3-`, `-1` last, `-3` third from the end (one entry), `-3-` last three, `2--2`, `-3--2` = 8-9. No "from the start to B" via `-3` (the user's own examples settle `-3` as one entry). `set` takes one index. `ls` always prints positive numbers.

Strict, no clamping: 1 ≤ start ≤ end ≤ N; zero never valid. Errors: `bad range "X": use N, A-B or A-; a negative number counts from the end (-1 is the last entry)`; `range "X" is outside 1-N`; `range "X": the history is empty`; `range "-1--3" ends before it starts (10-8)`.

Flags: "an argument that starts with `-` followed by a digit is a range, never a flag; no flag starts with a digit" (Unix: `head -5`, `kill -9`). The helper pulls it out before the flag parser; `--` still accepted. `-n` takes a count ≥ 0; `ls -n -3` → usage error `-n takes a count; for the last 3 use "-n 3" or the range "-3-"`.

Help rows: `ls [range] …`, `rm <range> | --all`, `summarize <range> …`, `set <n>`, plus a shared legend:

```
range: N, A-B or A-; a negative number counts from the end
  3     entry 3              -1    the last entry
  3-5   entries 3 to 5       -3    the third from the end
  3-    3 to the end         -3-   the last three
                             2--2  2 to the one before the last
```

Handbook: the table plus `rm -1`, `rm -3-`, `rm --all`, `summarize 1--11`, `set -1`; say `-n 5` clamps while `-5-` is strict. Spec: one "range" paragraph in detail.md that all four commands refer to.

## 4. `listen` with no id: NEEDS-USER

- A (recommended): the earliest reply not yet heard, one per call. "Heard" once any listen/chat/ask returned it. Lowest unheard answered id; if none but some waiting, wait and return the first that arrives. Nothing unheard and nothing waiting: exit 1 `nothing to listen for`. Output as `listen <id>`, plus one stderr line naming the id (and `--from`). Cost: a saved "heard" mark; on an old save all existing answers count as heard. Several say'ers may get each other's replies (still reachable by id).
- B: the reply to the oldest message still waiting; stateless; fails when the reply already came.
- C: stream every reply from m1, then follow; dumps everything each time, never exits.

Clear leaves answers and heard marks alone.
