Second-pass audit (item 1) of proto9/lib/agent/butler, which has no spec folder: what it does that no spec page covers, where it and attention lean on each other's (or mail's, eca's, the human desk's) internals, and the bugs found.

# 10 butler: uncovered behaviour, reliance on internals, findings

All 21 files of `lib/agent/butler/` were read end to end: README, leave.md, docs/*, butlerio, butlerwrap, mailcopy, mailtranslate, translatecheck, butlerleave, butlerleavestate, butlersail, the six programs, confirm.txt, and butler-words.json. Only `spec/agent/attention/butler.md`, `main-user.md:45` (the confirm text) and `impl.md:9,50,65` touch the folder. Not repeated: 07-crash F5 (translation cache written in place), F6 (mailcopy sends twice when killed), the `leave.json` read-modify-write lead, and 07-security-deep-2 (forged `from` against the skip list and the rate limit).

## What the butler does that no spec page covers

| Behaviour | Where | Closest spec |
|---|---|---|
| Skip list `<U>/agent/mail_copy/skip.json`; `own`, `butler`, `preexisting` reasons; `--mark-seen`; copy title `#<n> <title>`; `orig` key with `n,id,from,at,topic,re` | `mailcopy.py:37-109` | `butler.md:19` says only "sends each letter on with a `topic` of its own and records copy and original" |
| Per-sender letter brake, 10 an hour (the spec only has the brake for asks) | `mailcopy.py:22,87` | `butler.md:41` is about asks |
| How a translation is made, cached and charged (table below) | `mailtranslate.py`, `translatecheck.py` | `butler.md:55-57` says only that the ledger records the original, the sender and the characters produced |
| Fixed confirm text: head / `---` / tail, and a text already wrapped is not wrapped twice | `butlerwrap.py`, `confirm.txt` | `main-user.md:45` gives only the gist |
| Leave time and sailing (table below) | `butlerleave*.py`, `butlersail.py`, `leave_*` | none; `impl.md:50` has only the `me leave` row |

The translation row in full:
- The translator is found at `<butler>/translate.json` or, by default, `<kernel over butler>/kernel/procs/translator`.
- Letters over `max_chars` 6000 are cut to an opening of 1500.
- Each ask has a 120 s timeout. One retry is made.
- The check needs a 60 % Chinese share and the kept names, paths and numbers.
- `UNTRANSLATABLE` is a reply word the check knows.
- The cache is `translated/<n>.md`.
- The translator is not asked when the sender is not a running proc of this tree.
- `tokens` are taken from the translator's `eca/usage.jsonl`.

The leave row in full:
- `leave.json`, `leave-conf.json` and `leave-log.jsonl` live in the butler's folder.
- The ports default to `~/aos/peer/*/peer/.exec`.
- The sail timer starts 300 s before the leave time. A run may take 1500 s, and each port 700 s.
- A held port is not forced. The user gets an urgent note; an all-sailed result is a low note.
- The `leave-ask` timer runs every 30 minutes. It asks only once a day, and only after the user has been back for 3600 s since today.
- When attention is not carried, the note falls back to a `topic butler` letter.

## Where butler and attention rely on internals instead of request words

1. **attention reads proc state files.** `attention_fwd.running()` (`:47-52`) reads `<butler>/state`, the proc's own state file, to decide "is B running". `butlerio.runs_in_tree` (`:112-120`) does the same for the senders of letters.
2. **attention reads mail_copy's private record.** `attention_fwd.conf` (`:27`) reads `<U>/agent/mail_copy/copies.jsonl`, the record of the `mail_copy` hook, and depends on its keys `orig`, `copy` and `from`. Nothing in the attention spec names this file or its keys. It works only when the hook was hung by hand with the same butler root that attention resolves; nothing checks that. Without the hook, every letter waits 600 s and arrives unscreened (see 10-attention-butler M2).
3. **attention reads the butler's private ledger.** `attention_fwd.conf` (`:28`) and `translated`/`tr_used` (`:63-73`) read `<butler>/translated/ledger.jsonl`, a file inside the butler's folder, and depend on its keys `orig`, `from`, `ok`, `chars_out` and `at`. A copied ask is matched through `orig` = the item id (`u5`), and a letter through the mailbox number.
4. **attention_host goes straight into the agent's mailbox.**
   - `mail_seen` (`:49-53`) sets `row['seen'] = True` on the mailbox row in memory.
   - `mail_letter` and `mail_read` read `mail_row`.
   - `mail_unread` (via `attention_plug.py:37`) reads the unread list the same way.
   - These are mail internals with no request word behind them, so the mail rewrite under way today must keep `mail_row`, `row['dir']`, `row['seen']` and `mail_unread()` or attention breaks. Sending goes through `h_mail` with `send` words, which is fine.
5. **attention_host uses the human desk's files.** `talk_round` and `talk_answer` (`:59-70`) read `X/human-desk/pending/<ids>.json` and write `X/human-desk/answer/<ids>` (the human llm's private layout), then call `ctl retry`.
6. **mail_translate assumes the butler sits right under the user node.** It finds the user node as `kernel_over(butler)`. `the_copy` (`mailtranslate.py:95`) refuses any copy whose `from` is not `kernel_over(butler)`, and `butlerleavestate.conf` (`:40`) takes the user from the same place. attention, though, lets `conf.json` name a butler anywhere (`attention_fwd.py:23`, `impl.md:19`).
7. **mail_translate reads eca's private usage file.** `tokens` (`mailtranslate.py:77-83`) reads the translator's `eca/usage.jsonl` and its keys `kind`, `at` and `cli.usage`.
8. **`me leave` runs the butler's tool as the butler.** It runs the butler's tool program with `AOS_AGENT_SELF=<butler>` from the user's own shell (`me:142`). That process writes `<butler>/leave.json` directly and adds and removes the butler's timer, instead of asking the butler through a request word.
9. **The port list is guessed from a fixed host path.** `butlerleavestate.conf` (`:38`) finds the ports by globbing `~/aos/peer/*/peer/.exec`. That is a fixed host path, not the tree's handbook or `AOS_HOME`.

## Findings

### LOW-B1. Translations are always refused when `conf.json` names a butler that is not directly under the user node
- **Spec:**
  - `impl.md:19`: `conf.json` `butler` is "its root".
  - `butler.md:43,55`: the translation is a duty of the butler's.
- **Code:** `mailtranslate.py:95` compares the copy's `from` with `B.kernel_over(butler)`.
- **What happens:**
  - With `butler` set to `/t/kernel/procs/b2` and U = `/t/kernel/procs/u`, every `mail_translate` answers "not a copy made by the user's node".
  - Untranslated letters and rounds then reach the user only as one line.
- **Confidence:** verified by reading.

### LOW-B2. `leave_sail` can be killed before it tells the user
- **Code:**
  - `butlerleave.py:57`: the timer is `-t 1500`.
  - `butlersail.py:47`: ports are synced one after another, each up to `PORT_LIMIT` 700 s.
  - A timer-run `peer sync` waits `WAIT` = 120 s before loading (`peerconf.py:21`) when letters wait.
  - `spec/agent/timer/main.md:60`: "A run that takes longer than `-t` allows is killed."
- **What happens:**
  - Three slow ports, or many ordinary ones, pass 1500 s.
  - The run is killed before `tell` and `keep(sailed=…)` (`butlersail.py:50-61`).
  - The user, about to leave, gets no note about which ports did not sail. `leave_set` with no word still shows the time without "sailed already".
- **Confidence:** verified by reading. The timings were not run.

### LOW-B3. Under the shipped English standard, the butler's urgent fallback note is not urgent
- **Code:**
  - `butlersail.py:34-36`: when `attention notify` fails, the fallback letter is marked `[急]` or `[報備]` from `butler-words.json`.
  - `attention_fwd.mark_of` maps marks through the standard's `note_marks`. The shipped `standard.json:21` has only `[urgent]`, `[note]`, … The zh-hant overlay has `[急]`.
- **What happens:**
  - On a node that carries attention with the shipped standard, a "port held" warning that fell back to a letter (for example, notify exit 5 or 2) becomes a normal-level note.
  - Its title keeps the literal `[急]`.
- **Confidence:** verified by reading.

### LOW-B4. On a daylight-saving changeover day the sail time is off by the shift
- **Code:** `butlerleave.py:50-51`: `now().astimezone().replace(hour=…)` keeps the UTC offset in force at the moment `leave_set` runs.
- **What happens:**
  - Setting "18:00" at 01:00 on a day the offset changes at 02:00 puts the timer at a wall time one hour off. The `--at` stamp carries the old offset.
  - The "has passed" check uses the same wrong instant.
- **Confidence:** verified by reading. No DST zone was run.

### LOW-B5. Copied asks send attention's id prefix to the translator
- **Code:**
  - `mailtranslate.py:52-53` strips only `#<n> `, the `mail_copy` title prefix.
  - attention titles its copies `<id> <kind> <title>` (`attention_fwd.py:228`).
- **What happens:** the translator gets "u5 open …" as part of the text. `translatecheck` (`:36`) then requires the number `5` in the translation; a translator that drops the "u5 open" line fails the check and is asked again.
- **Confidence:** verified by reading.

## Unverified leads

- **A drop marks the original letter read.** `mail_copy` copies receipt letters (DONE/PROGRESS replies to attention's own letters) to the butler like any other. Attention also marks the original letter read on `drop` (`attention_user.py:107`), where the spec (`as-attention.md:36`) says this happens on answering. Harmless, but extra copies count against the sender's 10-an-hour brake.
