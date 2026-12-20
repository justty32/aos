Second-pass audit (item 1) of proto9/lib/agent/attention against proto9/spec/agent/attention, heading by heading; the butler part is in 10-attention-butler-2.md.

# 10 attention: code vs spec, second pass

Scope: all of `lib/agent/attention/` (core, store, item, lang, std, limit, queue, calls, user, fwd, plug, host, show, help, `me`, the two hooks, `standard*.json`, `limits.json`) and `lib/llm/userstate.py`, against all seven pages of `spec/agent/attention/` and `spec/impl/std/limit/main.md`. Not repeated: 01-agent-core-2 M4–M6, L9–L13; 07-call-contract-2 L6/L7; 07-crash F1/F6. Two of 01-agent-core-2's unverified leads are now verified (L6, L7 below). Checks were run in-process from a `mktemp -d` folder, with made-up items and a scratch `Store`.

## MED

### M1. A proxied ask has left "open": it can't be withdrawn or dropped, never expires, is never pruned, and drops out of `waiting`
- **Spec:**
  - `main.md:86`: "An ask stays open, counted as waiting, until it is answered, dropped, expired or withdrawn."
  - `butler.md:51`: "the user may still answer".
  - `main.md:53`: `rm` "withdraws an item that is still open".
- **Code:**
  - `attention_store.py:14` `OPEN = ('queued', 'shown')`; `proxied` is not in it.
  - `attention_calls.py:182` (`rm`) and `attention_user.py:171` (`drop`) answer 1 "not waiting".
  - `attention_user.py:206` `expire` walks only `open_items()`.
  - `attention_queue.py:92-95` `counts` and `:115` (the `waiting` reading) count only OPEN asks.
  - `attention_store.py:134` prune needs `ended`, which the proxied branch never sets (`attention_fwd.py:129`).
- **What happens:**
  1. The butler answers u4 with a `[note]`, and u4 becomes `proxied`.
  2. The asker's `attention rm u4` → exit 1 "is not waiting (proxied)".
  3. The user's `drop u4` → exit 1.
  4. Its `--by` passes, but it never expires and the asker gets no notice.
  5. It is missing from the default `ls` and from `status` "waiting N asks".
  6. It stays in `items/` for ever.
- **Confidence:** verified by reading.

### M2. Letters the copy hook will never copy are still held the full wait and then arrive marked `unscreened`
- **Spec:** `butler.md:19`: the letter is held "instead of queueing it at once, up to a fixed wait". The wait exists for B's note about the copy.
- **Code:**
  - `attention_fwd.py:175-178` holds every letter not from B whenever B runs.
  - `sweep` (`:248-260`) lets it go only when `late`. A copies.jsonl row with `copy: null` falls to `letter_item(..., True)`.
  - `butler/mailcopy.py:78-89` never copies these:
    - `own`: the user to itself.
    - `skip`: a sender on `skip.json`. `docs/mailcopy.md` says these letters "go straight to the user".
    - `rate`: more than 10 an hour from one sender.
- **What happens:** while a person is put straight through to sender S (S is on the skip list), each of S's letters reaches the queue 600 s late (shipped `butler_wait`) and is marked `[unscreened]`. A burst of 11 letters from one sender delays the 11th the same way.
- **Confidence:** verified by reading both sides.

### M3. With a broken `standard.json`, letters and spoken rounds that arrive then are never queued
- **Spec:**
  - `readme.md:9`: "nothing gets around it and nothing is lost".
  - `as-attention.md:34`: "A letter is never rejected".
  - `standard.md:16` lists the calls a broken file blocks; `forward` is not among them.
- **Code:**
  - `attention_core.py:139-140` calls `fwd.mail` and `fwd.talk` outside the `try … except stdlib.Broken` at `:149-153`.
  - `fwd.make` (`attention_fwd.py:79`) calls `A.std()`, which raises.
  - `aosserve.py:195-199` turns this into exit 1 "internal error: Broken(...)".
  - The hook is not retried, and `state['mail']` does not get the letter.
- **What happens:**
  - A letter that arrives while the user's own `standard.json` has a stray comma never becomes an item, even after the file is fixed. It comes back only if the node restarts while the letter is still unread (the startup `unread` list).
  - A parked spoken round never becomes an ask at all: the `parked` event is not sent again.
- **Confidence:** verified by reading.

### M4. The shipped, "language-neutral" standard notes every English item as `terms`
- **Spec:**
  - `standard.md:44`: `terms`: "too large a share of words in another language".
  - `standard.md:56`: "A shipped standard asks for no language".
  - `impl.md:27`: the shipped standard is "language-neutral".
- **Code:**
  - `attention_item.py:177-179` runs the `terms` test whatever `lang` is.
  - The test is `terms > terms_share * (zh + terms)`. With no Chinese, `zh = 0`, so any English word trips it.
- **What happens:** run against the shipped `standard.json`:
  - `{"title":"build failed","text":"The nightly build failed on the linker step, see the log for more."}` gives `note terms: 13 words of another language in 13`.
  - Every English ask and notify, and every passed-on English letter, carries this note in `cost`/`note` and in the item's `notes`.
  - Once 01-agent-core-2 M5 is fixed (noted items go behind), the ordering rule would put every English item behind.
- **Confidence:** verified by running a snippet.

## LOW

### L1. A low-level ask the butler answered turns back into an open `shown` ask at the next `next`
- **Spec:**
  - `butler.md:49`: the ask's state is `proxied`.
  - `main-user.md:17`: only low notes are counted and not listed.
- **Code:**
  - `attention_queue.py:39` `is_ask` is False for `proxied`, so `:69` puts a proxied `--level low` ask into `low`.
  - `attention_user.py:47` then sets `state='shown'` and `ended` on it.
- **What happens:**
  - A scratch store with one proxied low ask gives `got []`, `low ['u1']`.
  - After `next`, the asker's `listen` waits again and returns 3 instead of exit 1 `proxied`.
  - The ask counts as waiting again and can later "expire" and send a FAILED letter.
- **Confidence:** batch verified by running; the state change verified by reading.

### L2. One item the cap would skip anyway can end the batch early
- **Spec:** `standard.md:84`: at most N asks, N notes and N chars in a batch.
- **Code:** `attention_queue.py:75-76` breaks on the chars test before the ask/note cap test at `:77-83`.
- **What happens:**
  - Input: high asks of 100, 100, 100 and 400 chars, then a normal note of 10 chars.
  - Output: `['u1','u2','u3']`. The 10-char note is left out, although 310 chars and 0 notes leave room for it.
- **Confidence:** verified by running.

### L3. A `listen` cut off by `ext rm` or a node stop exits 1, the code for "ended"
- **Spec:**
  - `main.md:49`: exit 1 "when the item ended with no answer, the first line saying which way", and the ways are listed.
  - `as-attention.md:64`: "A `listen` cut off by the stop is made again by its caller."
- **Code:** `attention_calls.py:154-155` returns `1, 'attention stopped (...)'`.
- **What happens:**
  - The item is still queued.
  - A caller that follows the exit-code table treats it as ended and does not listen again. The first line is none of `withdrawn`/`dropped`/`expired`/`replaced`/`proxied`.
  - Exit 3, the code for "not answered yet", would tell the caller to listen again.
- **Confidence:** verified by reading.

### L4. A wrong value type in the node's `standard.json` gives "internal error" instead of naming the file
- **Spec:** `standard.md:16`: exit 1 "and say which file and why".
- **Code:** `attention_std.py:43-50` checks key names only.
- **What happens:**
  - `{"title_cols": "80"}` makes `item.check` raise `TypeError: '>' not supported between instances of 'int' and 'str'` (run).
  - Through `aosserve.py:195` this becomes exit 1 "internal error: TypeError(...)", and the file is not named.
  - The same happens for `"batch": 5` in `next`.
  - The sweep's `except` (`attention_core.py:114`) only logs it, so expiry stops too.
- **Confidence:** verified by running (the lead in 01-agent-core-2).

### L5. A spoken round that leaves `parked` for any reason ends its item as `answered`
- **Spec:** `as-attention.md:43`: "A round answered the old way (written on the human's desk directly) ends its item as answered."
- **Code:** `attention_fwd.py:267-270`: once 10 s have passed and the ids are not in `parked_ids()`, the item is marked `answered`, text None, via `hu`.
- **What happens:**
  - `ctl cancel`, or the speaker's own timeout, ends the round the same way. The item is then recorded as answered.
  - The `answer` ledger line counts toward `usual answer`, though it has no `sec`.
- **Confidence:** verified by reading (the lead in 01-agent-core-2).

### L6. "Asker is B" is judged by `--origin`, not by `--from`
- **Spec:** `butler.md:33`: "An ask whose asker is B itself is not copied and not held"; the asker is `--from` (`main.md:29`).
- **Code:** `attention_fwd.py:217-219` uses `queue.who(it)`, which is origin or from.
- **What happens:**
  - B asks `--from B --origin R`: the ask is copied to B and held 600 s for B's own look.
  - Another agent asks `--origin B`: the ask is neither copied nor held.
  - The hourly brake is keyed the same way.
- **Confidence:** verified by reading.

### L7. The butler's waits use the wall clock
- **Spec:** `butler.md:13`: attention "never waits for it longer than a fixed time".
- **Code:**
  - `attention_fwd.py:239` `hold = ts(t + wait)`.
  - `:249` `t - held_at >= wait`.
  - `:220` the hourly copy log `x[0] > t - 3600`.
- **What happens:**
  - If the clock is set back an hour, held letters and asks stay hidden about an hour plus 600 s.
  - A sender with 10 copies logged "in the future" gets none copied until the clock catches up.
- **Confidence:** verified by reading.

### L8. `per: "total"` sums only the kept ledger
- **Spec:** `impl/std/limit/main.md:104`: `"total"` is "Since the beginning".
- **Code:** `attention_queue.py:105-106` sums `store.days(keep + 1)`, where keep is 90 by default, and ledger files are pruned after that.
- **What happens:** a `{"cost":"asks","per":"total",…}` limit forgets everything older than 91 days.
- **Confidence:** verified by reading.

### L9. `attention limit set` does not exist
- **Spec:**
  - `impl/std/limit/main.md:29-33`: managers with limits accept `R D limit ls` and `R D limit set <number> <max>`.
  - `attention/main.md:61`: attention's `limit` calls "are the calls of aos-spec/impl/std/limit".
- **Code:** `attention_calls.py:242` takes `choices=('ls', 'status')`, so `limit set 3 5` → exit 2.
- **Confidence:** verified by reading.

### L10. Smaller mismatches
- **The user-state note is not kept as written.** `main-user.md:58`: the note "is kept as the user wrote it". `userstate.py:32` collapses whitespace (`' '.join(note.split())`).
- **A note read in the mailbox stays open and leaves no ledger line.** `attention_fwd.py:271-273` sets `shown` with no `ended` and no `shown` ledger line (`impl.md:17` lists `shown`). The note then stays open and unpruned, like 01-agent-core-2 M4.
- **`next -j` items are not whole.** `main-user.md:18` says `items` are "each item whole". `view()` (`attention_user.py:13-19`) drops `shown`, `answer`, `hold`, `later`, `rules`, `copy` and `replace`.

## Checked and matching (numbers)

- **Shipped standard:** title 80, figure 76×40, text 12, batch 3/5/500, `--more` ×3, notify 3 days, items 30 / ledger 90 days (`impl.md:23,27` ↔ `standard.json`).
- **Sweep timing:** a sweep every 15 s, and a call sweeps first when the last one is more than 2 s old (`impl.md:58` ↔ `attention_core.py:20,131`).
- **Butler numbers:** butler wait 600 s; 10 copies an hour.
- **Limits:** `wait` is judged as `refuse`; used vs held/per-call "over" rules; `resets` only for `day`; shipped rows all `warn`.
- **Letters:** habit words map as specified; receipts are not shown; answers carry the confirm text; expiry letters carry `FAILED: `.

## Unverified leads

- **Attention calls the butler's node directly.** `unread_at` (`attention_fwd.py:55-60`) is a request to B's node (`agent mail ls --new`, 5 s limit), made while A.cv is held. `butler.md:13` says attention "never asks the butler anything". This is a tension in the spec itself, since "reads the copy and writes nothing" can't be seen any other way. A slow B adds up to 5 s to the first attention call after a hold ends.
