Facts for fable (opus summary of the sonnet collection), part 1: agent history today, and what clear and rm --all would touch.

# Facts 1: history, rounds, eca

The user's words (12-21): 「然後我發現竟然沒有aos agent clear，然後aos agent history rm，竟然沒有rm --all。派正規流程去做」. The names `clear` and `--all` are theirs (approved). Any other new user-visible name needs their approval.

## The request today

- Spec: `proto9/spec/agent/main/ctl.md` "### history": `ls`, `append`, `rm <range>` ("delete a range"), `set <line>`, `summarize <range>`. "Content replaced by rm, set, or summarize is not kept. If the conversation is changed while the agent runs, the change takes effect at its next model call. If a partial change leaves inconsistent content, whoever changed it handles that." `ctl pause` is the documented way to change history safely. `detail.md` gives the range forms `N`, `A-B`, `A-` (1-based) under `ls` only.
- Impl `proto9/lib/agent/agenthist.py`: `rm` takes exactly one positional range, deletes it under the lock, no output, no event, no pause; saved by the request's `finally`. `rm --all` is a usage error today. "Remove everything" is `rm 1-`, which fails on an empty history ("outside 1-0").
- Storage: one in-memory list, saved as key `history` in `PROC/agent/save.json` (with `n`, `goal`, `usage`, `tools`, `hooks`, `groups`, `inbox`, `known`, `answers`, ...). Entries: `role`, `text`, optional `from`, `media`, `calls`, `ids` (on an answering assistant entry), `id`/`name`/`ok` (tool).
- No `agent clear`/`reset` exists. Precedents: `goal clear` (delete goal, its hook and tool; emits nothing), `mail rm`, `tools rm`. Mutating `--all` exists once: attention `answer --all`. `-a/--all` on read-only listings (`history ls -a`, `hook ls -a`, `mail ls -a`).
- proto8 precedent (`thinking/2026-11/21/api-agent-clear-1121.md`): a `/clear` letter moved history to `history_removed.jsonl`, kept one Q&A pair, left the goal. proto9 keeps nothing removed.

## What touches history

- **Rounds.** Running, stalled, parked, retry-queued rounds hold their entries as objects (matched by identity), saved as indexes and dropped on load if gone. The existing `rm` ignores rounds entirely: a stalled/parked round keeps its ids and detached entries; `ctl retry` still runs it (the round's messages are rebuilt from its own entries) but the messages are no longer in history. `ctl cancel` (no id) cancels the running round and drops every stopped group: removes only the entries those rounds added, sets `answers[id]=(1,'cancelled')`, fires `cancelled {"ids"}`; "nothing to cancel" exit 1 when none.
- **While a round runs.** The model gets a deepcopy of history taken under the lock; nothing is held during the llm call, so `rm`/`append` are allowed mid-round; the reply is appended afterwards whatever happened. A cancel removes its own added entries by identity (safe if already gone).
- **compact** (extension): pauses, snapshots, re-checks, replaces older entries with one summary entry, sets `usage.last` to unknown, emits `compacted {agent, replaced, kept}` (an emitted, not built-in, event). If history changed meanwhile it fails "the history changed while the summary was being written". It refuses to replace entries of unanswered rounds.
- **goal:** separate key; independent of history. **tokens:** separate counters `usage` (`last`, totals); spec `tokens.md`: total since first start, "There is no reset command"; only compact resets `last`. Usage is never in entries.
- **images:** copies in `X/agent/media/`; any `save()` deletes files no history entry / inbox message references ("No entry, no image"). So clearing needs no image code.
- **answers/listen:** `answers` and `known` (message ids `m1..mN`) are independent of history; listen works after history changes.
- **events:** built-in (fired, reserved): `received`, `done`, `tool`, `llm_failed`, `status`, `cancelled`, `started`, `before_received`, `before_tool`, `before_llm`, `llm`, `parked`. Emitted (unreserved): `compacted`, `compact_failed`, `goal_*`, `new_mail`. No event for any history change today (`rm`, `set`, `summarize`, `append` emit nothing). A new built-in name could clash with names others already emit.
- mail, timer, attention: nothing refers to history entries.

## eca (brain is a CLI: Claude Code, agy, codex, pi)

- The CLI keeps the real conversation; aos history is aos's own record (written by aos; not mirrored). The CLI gets only the round's messages, plus a recap of the last few history entries when its conversation is lost.
- `eca/main.md`: the CLI changing its own conversation (person types `/clear`, `/compact`) does not change history. `history rm|set|summarize` are refused on every eca (exit 2, one line, before reading args): "its CLI keeps the conversation and aos does not change it ... instead, agent compact ... and ctl cancel". `compact` and `ctl cancel` still change history.
- Session: `X/eca/session.json` `{"cli","session"}`; no id → next round starts a new CLI conversation (claude: new `--session-id`; agy/codex/pi: ACP `session/new`); otherwise resume. Nothing deletes it today; the open screen's SessionStart hook rewrites it (a person's `/clear` in the screen gives a new id, source "clear").
- eca compact (claude with the compact item): asks the CLI `/compact`; refused `-k`; exit 1 while the screen is open; "nothing to compact" if no CLI conversation; history then becomes one summary entry.
- Slash messages: screen open → a `/` message is not typed into the screen; the round waits for the screen to close. Screen closed → passed as the CLI prompt. Untested whether `claude -p "/clear"` clears anything.
- agy (`thinking/2026-12/19/agy-slash-1219.md`): `/clear` over ACP is plain text, the model says "Conversation cleared." but does not clear (next round still knew the code word); session id unchanged; `-p "/clear"` errors. Only `session/new` starts fresh. `/compact` works over ACP.

## decl, tests, handbook

- decl v2 files (`spec/agent/decl/*.json`, `eca/decl/main.json`): `{"_note","use_way":"shell","requires":[shell snippets]}`, all read-only (they never call rm/set/append). Pattern: a bad form exits non-zero with English text and history unchanged; `eca/decl/main.json` loops refused forms (`rm`, `rm 1`, `set`, ...) expecting exit 2 and history unchanged.
- No test calls `history rm/set/summarize`. Handbook `proto9/install/handbook/agent.md` `## history` (example `rm 3-5`), `eca.md` `## history`.
- Help: `agenthelpagent.py` rows (`rm <range>` "take entries out"), eca help hides rm/set/summarize.
