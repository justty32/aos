# Attention resource survey

Citation prefixes: S = `proto9/spec/agent/attention/`; L = `proto9/lib/agent/attention/`. L/README.md:25-34 identifies the item, queue, store, and call modules; those modules were outside this survey.

## 1. What is counted and in what unit

- Item `cost` has `chars`, `lines`, `terms`, `figures`, `options`. `chars` is a reading score: one per Chinese character or foreign word, excluding backticked code, name/path/number runs, punctuation, and blanks. It covers text, options, why, and steps; figures count only when mostly Chinese text. `lines` counts body lines, `terms` foreign words, and `figures` and `options` count entries (S/standard.md:49-68).
- Limit readings: item `chars` and `lines`; `waiting` asks; `asks`, `notes`, `high`, `do` in items taken; `chars_used` in item `chars`; `tr_chars` in characters translated for the user (S/standard.md:87-98).
- Charge `--origin` if present, else the absolute root in `--from`. Replies and notices still go to `--from`. Forwarded letters charge the sender; a forwarded parked round becomes an open ask from its speaker (S/main.md:25-34; S/as-attention.md:27-42).

## 2. Storage and format

- `X/attention/items/<id>.json` holds the item, cost, notes, state, when/how shown, and answer. `state.json` holds the next ID, handled letters/rounds, letters held for the butler, and totals. `ledger/<UTC date>.jsonl` holds one event per line: `in`, `bad`, `over`, `shown`, `answer`, `receipt`, `held`, `screened`, `proxied`, `state` (S/impl.md:11-23).
- A real documented fragment of shipped `standard.json` is `{"lang": null}`; ledger entry keys and the serialized totals shape are not shown in the inspected files (S/impl.md:13-27).
- Item/state changes are written as they happen. Calls share one lock; `listen` releases it while waiting. The sweep runs every 15 seconds and before a call if the previous sweep is over 2 seconds old. It prunes daily; ended items are kept 30 days and ledgers 90 (L/docs/notes.md:9-14; S/impl.md:23,57-58).

## 3. Counters, gauges, restart and roll-over

- `asks`, `notes`, `high`, `do`, `chars_used`, `tr_chars` accumulate within their accounting scope. `waiting` is a gauge: showing an ask does not remove it; answering, dropping, expiring, or withdrawing does. A note ends when shown. `chars` and `lines` are per-call samples (S/standard.md:89-98; S/main.md:75-86).
- Restart or removing/re-adding preserves queue, IDs, shown state and ledger. IDs are never reused. A cut-off `listen` must be reissued. Used rows accept `day`, `run`, `total`; held rows accept `now`; per-call rows accept `call`. The ledger rolls by UTC date. A `day` refusal can include a supplied reset time. The inspected files do not establish counter reset mechanics or whether `run` resets on restart (S/as-attention.md:44-46,62-66; S/impl.md:17,23; L/attention_limit.py:14-18,88-93).

## 4. Limits and admission

- Node `limits.json` replaces the shipped JSON array. Rows require exactly `cost`, `who`, `per`, `max`, `then`; `max` is numeric, not boolean. Shipped rows only warn. The spec reloads both config files each call; node `standard.json` overlays shipped keys, merging object values one level deep (L/attention_limit.py:14-55; L/attention_std.py:34-52; S/standard.md:9-16; S/impl.md:25-27).
- `judge` checks `used` alone for used rows, `used + add` for held/per-call rows. Equality passes. It gathers all exceeded warnings and returns the first exceeded non-warning row in file order. Held rows allow `wait`, but it acts as refusal, not deferred admission. Exit 5 prints `over limit N (cost who per): used X, max Y`, optionally with a day reset. Broken governed config exits 1, bad format 2. Admitted pending asks exit 3; notes exit 0 (L/attention_limit.py:16-18,68-93; S/main.md:38,66-73).
- Display caps are separate: shipped `next` gives up to 3 asks, 5 notes, and 500 `chars`. It always includes the first item; low notes are only counted; `--more` triples the caps (S/standard.md:83-85).

## 5. Read interfaces

- `U attention check ask|notify ...` gives the same exit code and first line without queuing or charging. On admission the first line is `cost {...}` (JSON); the real call adds notes, a user-state/queue/timing line, and the ID. `record ask|notify` judges and charges without queuing (S/main.md:38-46).
- `status [--from R]` prints user-state, wait counts, oldest ask age, and usual answer time; `--from` adds today's numbers for R. `get [-j] <id>` and `ls [--from R] [--state S] [-j]` inspect items without marking them shown. `limit ls` prints row number, TAB, JSON per line. `limit status` and `readings` are named but their output shapes are not shown (S/main.md:52-61; L/attention_limit.py:59-61).
- `X/attention/.sock` takes the same calls without the `attention` word. `user_ask`/`user_notify` relay stdout; taken asks map exit 3 to 0 (S/as-attention.md:15-19,56-60).

## 6. Addition, snapshots and diffs

`judge` takes a `(used, add)` callback and adds scalars for held/per-call rows. Persisted totals and ledger events are separate. `status` gives the median shown-to-answer time per kind over 30 days with at least five answers. No generic stat add/sub or snapshot delta is exposed in the inspected files (L/attention_limit.py:68-85; S/impl.md:15-17,62-63).

## 7. Quirks and inconsistencies

- A used row at its cap can admit a call that takes it past the cap. The code accepts a matching absolute root for `who` in addition to the spec's `all`/`each` and labels it `one` (L/attention_limit.py:48-49,64-93; S/standard.md:98).
- Duplicate pending title/text from the same sender returns the first ID; an unseen note can be replaced by key. These files do not say whether either affects charges. Forwarded mail is marked rather than rejected for bad form; parked rounds are not blocked (S/main.md:36-40; S/as-attention.md:33-42).
