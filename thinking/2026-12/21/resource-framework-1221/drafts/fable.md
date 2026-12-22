fable's round-1 draft for resource-framework-1221: stat, format (kinds that fix add/sub), cost as a predicted diff, and one small lib.

# fable: draft 1

## 1. Summary

Three data shapes and one lib, no policy. A **stat** is a flat JSON object of readings at one moment. A **format** gives each field a **kind**; the kind alone fixes how two stats subtract and add. A **cost** is a stat too: the diff an object claims one call will cause, in the names of the kernel that measures it. `aosstat.py` does sub/add/merge on dicts and nothing else. Windows, limits, ledgers, discovery and enforcement stay with each kernel. A kernel using none of this is still a valid kernel.

## 2. Stat interface

One JSON object, one line. Two reserved keys, both optional: `at` (when read) and `since` (when its counters were zero), UTC strings. Every other key is a field named in the format.

```json
{"at":"2026-12-21T09:30:00Z","since":"2026-12-07T14:00:00Z","from":"sol","model":"smart-good","calls":41,"in":48000,"out":3100,"sec":97.2,"running":1}
```

- Exposing: a domain answers `aos req X D readings` with one stat per line, one line per source (each combination of label values); `readings format` prints the format.
- A kernel may also build a stat from what it measures itself: cgroup `cpu.stat`, `memory.current`, `memory.peak` map to counter, gauge, max.
- Today's ledger rows are already stats (the diff one call caused). They need a format, not a rewrite.

## 3. Interface of interfaces

A format maps field name to `{"kind", "unit"}`. The kind is the whole add/sub contract:

| kind | `sub(later, earlier)` | `add(a, then b)` | `merge` (side by side) | fits limit `per` |
|---|---|---|---|---|
| `counter` | later − earlier | a + b | sum | `day` `run` `total` |
| `gauge` | later | b | sum | `now` |
| `max` | later | larger | larger | — |
| `label` | must be equal | must be equal | kept if equal, else dropped | (`who`, `model`) |

- One law ties them when nothing reset: `add(e, sub(l, e)) == l`. A spec's decl may check it with two live reads; checking is optional.
- Keys absent from the format are not readings; the lib drops them.
- `KINDS` in the lib is an open dict (kind → three functions). A kernel may add a kind, e.g. `min` for a trust level. No registry.
- Home: a JSON file shipped beside the kernel's code, printed for `readings format`. Example, llm kernel:

```json
{"from":{"kind":"label"},"model":{"kind":"label"},
 "calls":{"kind":"counter","unit":"call"},"in":{"kind":"counter","unit":"token"},
 "out":{"kind":"counter","unit":"token"},"sec":{"kind":"counter","unit":"second"},
 "running":{"kind":"gauge","unit":"call"}}
```

Named kinds, not `add`/`sub` spelled per field: Prometheus precedent. Today each kernel hard-codes its "used / held / per call" lists; the format says it once.

## 4. Cost interface

A cost is a predicted diff: counters rise by this much, gauges are held this much while the call runs. `X/.cost` is plain JSON: call words → domain word → stat.

```json
{"exec":{"eca-kernel":{"running":1,"mem":900000000}},
 "req agent say":{"eca-kernel":{"running":1},"llm":{"calls":3,"out":4000}}}
```

- The domain word scopes names: `running`, `sec`, `cpu` differ between llm and eca-kernel. Units and kinds come from that domain's format.
- Reading: a kernel whose request names X reads `X/.cost` itself; otherwise the caller hands the stat in the request. Which one is that kernel's spec. A caller that lies is the caller's business.
- A cost that depends on input is not a file: the domain answers a dry-run word, as `attention check` already prints `cost {...}`.
- Versus old cost: one value form (a number) instead of five; names belong to a measuring kernel instead of being free; no `.cost` program, no lookup variants, no `aos cost` command; and it has a consumer. Kept: optional, a claim, missing is not zero, longest whole-word prefix picks the entry.
- Estimate vs actual: both are stats in one format. Actual is `sub(after, before)` or the ledger row. Before the call a kernel may `merge` the cost with the current stat and compare with a limit; after it, compare actual with cost field by field. What to do with the gap is policy.

## 5. Diff across time

`sub` returns a stat with `at` = later's `at` and `since` = earlier's `at`: a diff says which span it covers.

- Restart or reset: if `since` differs, or any counter went down (a deleted ledger file looks the same), the source began again. The result's counters are later's values and its `since` is later's `since`, null if unknown. The reader sees the gap; nothing is guessed (Prometheus reset rule, OpenMetrics `created`).
- A reset already grown past the earlier value shows only in `since`, so a source that can reset should carry it.
- Day roll-over is not a reset. A window is the kernel's choice of two snapshots: `day` is now minus the 00:00 UTC snapshot, or a fold of that day's ledger file. The lib has no clock.
- Missing fields: a counter absent in earlier counts as 0 (it first appeared). Null or absent in later gives null, never 0. `add` skips null, as llm sums do today.

## 6. The shared lib

`proto9/lib/base/aosstat.py`: pure functions on dicts, no I/O, no clock.

- `check_format(fmt) -> list[str]` problems, empty if fine
- `check_stat(fmt, stat) -> list[str]`
- `sub(fmt, later, earlier) -> dict`
- `add(fmt, a, b) -> dict` b follows a in time
- `merge(fmt, stats, by=()) -> list[dict]` group by the labels in `by`, total each group
- `cost_for(table, words, domain) -> dict | None`
- `limit_reading(fmt, row, used, cand) -> float | None` the number to compare with `max`: `call` → cand; `now` → used + cand; else used
- `KINDS`

Out: judging order, waiting, exit codes, windows, ledger storage and caches, sampling loops, finding a kernel. `aoslimit.py` and `limits.json` are kept as they are; `aosstat` sits beside them and only replaces the hand-written kind lists in the three validators.

## 7. The four users

- **llm kernel**: format above. Ledger rows unchanged; `llmkused` adding becomes `add`/`merge`; `tokens` stays as the human view, `readings` is added. It builds each call's cost itself (`calls` 1, `running` 1).
- **eca-kernel**: `running`, `mem`, `cpu` gauge; `cpu_sec`, `wait`, `sec` counter; `mem_peak` max; labels `from`, `cli`, `how`. `sub` does the `--again` rebase and the 10 s CPU rate. Reading the CLI's declared `mem` closes a gap: a new caller counts as zero memory today.
- **attention**: `asks`, `notes`, `high`, `do`, `chars_used`, `tr_chars` counter; `waiting` gauge; `chars`, `lines` in the candidate. `check` is already its cost word. A fronting agent reads the user's `readings` twice and subtracts to see what it spent.
- **trust kernel**: self-declared trust is worth nothing, so it keeps its own cost table about other objects in the same shape (`{"trust":{"risk":3}}`), limits `risk` per caller per day, and counts `checked` and `failed` decl requires.
- **Migration**: 1) add the lib and three format files, no behaviour change; 2) point the validators at the formats; 3) add `readings` words, read side first.

## 8. Left out on purpose

Ranges, nulls and prose in costs; one currency across units; rates, histograms, sliding windows; reserving estimated usage; verifying claims; cost inheritance; any registry of formats or kernels; how a proc finds its kernel; what a kernel does when over.

## 9. Forks for the user

1. **The word for a stat.** (a) `readings`, recommended: already in the limit spec, and `stat` is a base operation with its own metatable. (b) `stat`, your word: shorter, but one name with two meanings. (c) `usage`: wrong for gauges.
2. **Where a declared cost lives.** (a) `X/.cost` again, plain JSON only, recommended: beside `.exec`. (b) A new name such as `X/cost.json`: no confusion with the removed one. (c) No file, costs travel only in requests: smallest, but an object at rest declares nothing.
3. **One number or a range.** (a) One number per field, recommended: plain arithmetic; the kernel learns the gap from actuals. (b) `[low, high]`: more honest, but every function doubles and each kernel must pick an end.
