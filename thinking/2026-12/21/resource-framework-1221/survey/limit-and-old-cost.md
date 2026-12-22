# Shared limits and removed declared cost

Source keys for line citations:

- Main, Readme, Ways: `proto9/spec/impl/std/limit/{main,readme,ways}.md`
- Table: `proto9/lib/base/aoslimit.py`
- LLM: `proto9/lib/llm/kernel/llmklimit.py`
- ECA: `proto9/lib/agent/eca/kernel/ecaklimit.py`
- Attention: `proto9/lib/agent/attention/attention_limit.py`
- Old, Cmd, Query, Screen: `proto9_spec_base_cost.md`, `proto9_spec_base_cmd_cost.md`, `proto9_lib_base_cmd_aoscost.py`, `as-eca-cost-section.md` in `thinking/2026-12/21/resource-framework-1221/old-cost/` (system removed in db355c0fa).

## 1. What is counted

Managers choose reading names and keep units separate (Main:9-24). LLM: `calls` (count), `in`/`out` (tokens), `sec` (seconds), `running` (concurrent sends), `stdin` (bytes) (LLM:11, 59-63, 91-95; Ways:38-41). ECA: `running` (slots), `mem`, `cpu`; the limit validator does not state units for the latter two (ECA:9-30; Screen:30). Attention: `chars`, `lines`, `waiting`, `asks`, `notes`, `high`, `do`, `chars_used`, `tr_chars`; a callback supplies the values (Attention:14-18, 69-81).

Old `.cost` did not count usage. ECA declared one held `slot` and unknown `mem` for `req eca open`; `req agent say` and `req agent ask` declared 0-1 slots and 0 to the LLM timeout in seconds, even without `AOS_ECA_KERNEL` (Screen:28-33).

## 2. Storage

`R/D/limits.json` holds configuration, not usage. Example from Main:42-57:

```json
[{"cost":"out","who":"each","per":"day","max":200000,"then":"refuse"}]
```

LLM uses `L/llm/limits.json` and reads usage from `L/llm/ledger/<UTC date>`, caching totals by model and caller. ECA uses `K/eca-kernel/limits.json`. Attention uses the shipped table unless its folder has one, which replaces it whole (LLM:1-5, 59-74; ECA:1, 40; Attention:1-6, 21-36).

Old: optional folder metatable `.cost`; no inheritance. With `AOS_MTPP=.aos`, lookup tried a mapped path first, then `.aoscost`, `.aos/cost`, `.cost`. An executable answered queries; otherwise the file was a JSON object keyed by call words, e.g. `{"req a say":{"calls":[1,50],"out":[1,32000]}}` (Old:11-42, 108-117).

## 3. Counter vs gauge

`used` grows within its window: `day` rolls over at 00:00 UTC, `run` starts at manager restart, `total` counts from the beginning. `held` is current allocation (`now`); `call` is measured for one request. The table does not reset counters. LLM uses `calls/in/out/sec` as used, `running` as held and `stdin` per call; it records a start time for `run`. ECA has only held readings. Attention uses `asks/notes/high/do/chars_used/tr_chars` as used, `waiting` as held, and `chars/lines` per call. Its judge gets values from a callback, not a shared windowing routine (Main:18-24, 95-104; LLM:11-13, 60-74; ECA:9; Attention:14-18, 69-81). Old declarations were neither counters nor gauges and could change at any time (Old:96-104).

## 4. Limits and admission

`who`: `all` combines usage, `each` counts separately, or name one caller. Used compares already measured usage; held and per-call include this call. Equality passes. Refuse beats wait, only held can wait, and warn logs without blocking. Refusal: 5, with limit, usage, max and, for `day`, next UTC midnight. Broken table: 1 for covered calls, with a reason; inspection and `set` stay available. Rejudge waits after edits (Main:50-84, 109-120).

LLM and ECA subclass `LimitTable` for loading, validation, listing and setting. LLM adds `model` and returns pass/wait/refuse/broken. The standard preset rule is first model not blocked in the configured list (Readme:7-11). ECA adds `cli` and `how` (`turn`/`screen`); `mem` and `cpu` require `all` and allow wait/warn, not refuse. Attention shares only `fmt` and treats `wait` as refusal (LLM:8-38, 49-57, 89-123; ECA:6-45; Attention:1-18, 69-87).

## 5. Read interfaces

`R D limit ls`: 1-based row number, TAB, JSON, in file order. `limit set <number> <max>` changes only that value via atomic replacement: 0 changed, 2 invalid input, 1 missing row or I/O failure. `llm queue` reports `running N/<max>` using the smallest global unfiltered non-warn running max, else the configured fallback (Main:26-40; Table:50-65, 116-161; LLM:78-87).

`aos cost X [words...]` was the archived reader; it did not call X. Longest whole-word prefix wins; `.` is exact-only; no words lists the table (`.` first, then sorted). Output: key, TAB, one JSON value per line. 0 answer, 1 no declaration (also broken table or timeout), 2 usage/missing X; other program codes pass through. Executables ran as the asker with empty stdin, `AOS_OBJ` set to X and `AOS_OP=cost`; no-word output was their choice (Old:64-94; Cmd:9-49; Query:49-98).

## 6. Diffs and snapshots

Main:9-16 defines cost as later minus earlier. Ways:25-35 describes, as advice, `readings` returning one JSON line; subtract numbers, leave other comparison to the reading. Table:109-114 snapshots configuration or `Broken`, not usage. LLM adds one to running; Attention adds the candidate's contribution for held/per-call. Neither is a generic stat diff; old cost had no usage arithmetic (LLM:104-106; Attention:69-81; Old:96-104).

## 7. Quirks and gaps

- Table treats JSON `null` like an absent file. Attention's row validator checks number type, not finiteness or sign; LLM/ECA check both and require `running` max >= 1 (Table:83-105; Attention:38-56; LLM:30-33; ECA:26-29).
- Old: names and units were object-chosen; a scalar could mean anything. Ranges, unknowns and prose were valid; missing did not mean zero. The program path did not validate output. Claims were unverified and did not establish call support. The archive shows a CLI reader and ECA declarations, not an admission consumer (Old:44-62, 86-104; Query:20-32, 81-92; Screen:28-33).
- Import findings are from targeted source reads, not a recursive grep; no shell was available.
