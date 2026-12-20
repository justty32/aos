This file continues the alt-audit-1220 item 1 part A findings (agent core vs spec) with the attention extension and the unverified leads.

# 01 agent core: code vs spec (part 2 of 2)

Part 1 is `01-agent-core.md`. Severity is ranked within this file.

## MED

### M4. A note the user has already seen still counts as open, so an identical later note is silently dropped
- **Spec:**
  - `proto9/spec/agent/attention/main.md:86`: "A note ends when it is shown."
  - `main.md:39`: the same title and text get the first id back only "while the first still waits".
  - `main.md:55`: `ls` by default lists "those still open".
- **Code:**
  - `proto9/lib/agent/attention/attention_store.py:14`: `OPEN = ('queued', 'shown')`.
  - `attention_user.py:41-43`: `next` sets a notify to `shown`, which is still in OPEN.
  - `attention_calls.py:104-108`: the duplicate check scans `open_items()`.
  - `attention_store.py:134`: prune skips anything in OPEN.
- **What happens:**
  1. An agent sends `notify {"title":"build failed"}`.
  2. The user sees it in `next`.
  3. The build fails again and the agent sends the identical note. It gets the old id with exit 0, and nothing is queued, so the user never hears of the second failure.
  - Seen notes also stay in the default `ls` and are never pruned.
- **Confidence:** verified by reading.

### M5. The queue order does not put noted items behind the others of their level
- **Spec:**
  - `attention/standard.md:36`: "Noted items go behind others of the same level in the order."
  - `standard.md:74`: "well formed and not noted before marked or noted ones".
- **Code:**
  - `attention_queue.py:9`: `DEAR = ('translated',)`.
  - `attention_queue.py:44`: an item is sent back only when it is `fit False`, `unscreened`, or `translated`.
- **What happens:**
  - Two normal-level asks: u1 has the notes `long`, `no-figure`, `no-detail` and 100 chars; u2 has no notes and 150 chars. Sorting by chars puts u1 first.
  - The butler's `suspect` and `unsure` marks are not used in the order either.
- **Confidence:** verified by reading.

### M6. The limit is judged before the duplicate check, so a resend gets exit 5 instead of the first id
- **Spec:** `attention/main.md:39`: "The same sender sending the same title and text while the first still waits gets the first id back; nothing is queued twice."
- **Code:** `attention_calls.py:84-92` runs `limit.judge` and returns OVER before the duplicate lookup at `:104`.
- **What happens:**
  - A `waiting`/`each`/`now` limit is set with max 3.
  - An asker with 3 asks open resends one of them.
  - It gets exit 5 "over limit" and loses the id.
- **Confidence:** verified by reading.

## LOW

### L9. `ask -t S` on a duplicate returns 3 at once instead of waiting
- **Spec:** `attention/main.md:34`: "after the item is taken, wait up to S seconds for the answer as `listen` does."
- **Code:** `attention_calls.py:106-108` returns `TAKEN` before the wait at `:124`.
- **Confidence:** verified by reading.

### L10. The user-state line on `ask` and `notify` has the wrong form
- **Spec:** `attention/main-user.md:62`: `user-state afk since <time> (set by user: <note>)`.
- **Code:** `attention_calls.py:42-44` (`state_line(short=True)`) prints `user-state afk since T (note)`.
  - It drops "set by <by>:".
  - With no note, it drops the parentheses too.
  - The long form (`proto9/lib/llm/userstate.py:41`) is right, but only `status` uses it.
- **Confidence:** verified by reading.

### L11. Item checks are looser than the spec
- **Spec:**
  - `attention/main.md:20`: a figure is `{"type","text"}`.
  - `main.md:23`: "Any other key … is rejected".
  - `standard.md:20`: list every broken rule at once.
- **Code:**
  - `attention_item.py:46` also accepts `path` in a figure.
  - `attention_item.py:69-71` stops at the first failed `json` rule, so the other rules are not reported in the same reply.
- **Confidence:** verified by reading.

### L12. The language count skips more runs than the spec lists
- **Spec:** `attention/standard.md:53` skips only "a run that holds a digit or one of `_ / . : = $`".
- **Code:**
  - `attention_lang.py:9` also skips runs with `~` or `@`, and runs that start with `-`.
  - `attention_lang.py:35-37` counts each kana or hangul character as its own unit, where the spec counts "each run of another language's letters as one word".
- **Confidence:** verified by reading.

### L13. `tr_chars` with `per: run` adds up the whole translator ledger
- **Spec:** `attention/standard.md:96`, with the limit rule: a `run` reading counts this run only.
- **Code:** `attention_fwd.py:72-73` filters only for `per == 'day'`. It never compares against `A.started`.
- **Confidence:** verified by reading.

## Unverified leads

- **Hooks of a one-shot ask get `"agent": null`.** One-shot `S agent ask` fires its hooks with `"agent": null` (`agenthook.py:24` with `proc=None`), but `hook.md:15` says the event JSON "always has `"agent"`". The spec may not mean this to cover the one-shot.
- **A retried parked round that fails is then merged.** A parked round that `ctl retry` reruns, and that then fails with a non-3 exit, becomes a stalled round. It then goes along with the next message (`agentround.py:245-247`). `park.md:25-27` says parked rounds are not merged; whether that still holds after a failed retry is not stated.
- **`done`'s `"tools"` leaves out some calls.** It counts only calls that reached `run_capture` (`agenttools.py:130`). Calls that were blocked, failed inputSchema, or named no tool are not counted. goal's "progress" (`goal/main.md:54`) then sees 0.
- **`ask -k` on a parked message gives the wrong text at `-t`.** The timeout falls through to the "already taken into the current round" text (`agentask.py:66`). Exit 3 is correct; the English is wrong.
- **`S agent llm` prints a blank line when the source has none.** It prints `\n` (`agent-src` main, `print(d['llm_line'])`), but `source.md:28` says "Missing items print nothing".
- **Possibly a compact error with no `compact_failed`.** compact's pause wait can end with "resumed (by someone else)" (`agentcompact.py:58-61`). It then exits 1 without `compact_failed`, and the spec's failure list does not cover this case.
- **Possible orphan goal hook and tool after a reinstall.** `goal clear` matches its own hook and tool by realpath (`agentgoal.py:49-57`). If `$AOS_HOME` moved since `goal set`, they may be left behind.
- **The attention node's `standard.json` value types are not checked.** For example, `"batch": 5` may crash `next` and `ask` instead of giving "exit 1, say which file".
- **Plain-text `next` shows untranslated letters in full.** It prints the whole text (`attention_user.py:65`), but `as-attention.md:32` says such a letter is shown "never as its text".
- **Ended spoken rounds are marked as answered.** `attention_fwd.py:267`: a spoken round that leaves `parked` for any reason ends its item as `answered` with text None.
