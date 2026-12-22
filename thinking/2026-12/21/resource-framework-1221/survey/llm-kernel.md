# LLM kernel resource accounting

L is the kernel endpoint or object carrying its llm part. The spec requires scheduling and accounting, not usage quotas. Standard L uses `LimitTable`, shared with eca (`proto9/spec/llm/kernel/tokens.md:39`, `proto9/lib/llm/kernel/docs/modules.md:10`).

## 1. What is counted

- `calls`: one per ledger row, including unanswered and blocked calls. Local invalid calls are excluded; downstream exit 2 is recorded. `in`/`out`: upstream input/output tokens; unknown usage sums as zero. `sec`: seconds from receipt to completion, including hooks and waiting (`proto9/spec/llm/kernel/tokens.md:17`, `proto9/spec/llm/kernel/tokens.md:48`).
- `running`: calls being sent, excluding queued calls. `stdin`: received bytes for this call. Queue output also shows waiting count, elapsed seconds and history message count (`proto9/lib/llm/kernel/llmklimit.py:11`, `proto9/spec/llm/kernel/queue.md:27`).

## 2. Storage

`L/llm/ledger/YYYY-MM-DD`: append-only JSON Lines by UTC completion date; no conversation or keys. `in`/`out` are null without usage; `rc` is null on disconnect without reply. Totals are not persisted. Example of the specified shape, with sample values (`proto9/spec/llm/kernel/tokens.md:15`, `proto9/spec/llm/kernel/tokens.md:37`, `proto9/spec/llm/kernel/tokens.md:48`):

```json
{"t":"2026-12-07T14:46:38Z","from":"sol","preset":null,"model":"smart-good","in":120,"out":30,"sec":2.4,"rc":0}
```

## 3. Counters, gauges and resets

- `calls/in/out/sec` accumulate on normal appends. `day` switches files at UTC midnight; `total` sums retained dated files across restarts; `run` selects files from the latest start date onward and rows with `t >= run_t` (UTC strings at second resolution). Deleting ledger files lowers totals; retention is unspecified (`proto9/lib/llm/kernel/llmkused.py:12`, `proto9/lib/llm/kernel/llmkused.py:55`, `proto9/spec/llm/kernel/tokens.md:52`).
- Running/waiting are gauges; `stdin` is per call. Restart loses the queue and resets numbering to 1. `L/llm/hold.json` preserves a hold until release or expiry; hold pauses dispatch, not admission (`proto9/spec/llm/kernel/queue.md:9`, `proto9/spec/llm/kernel/queue.md:38`, `proto9/spec/llm/kernel/queue.md:54`, `proto9/spec/llm/kernel/impl/main.md:90`).

## 4. Limits

`L/llm/limits.json`: ordered array; row keys `cost`, `who`, `per`, `max`, `then`, optional known `model`. `who`: `all` combined, `each` per caller, or exact name. `max`: finite and nonnegative (at least 1 for `running`). `running` takes `now` and `wait|refuse|warn`; `calls/in/out/sec` take `day|run|total`, `stdin` takes `call`, both with `refuse|warn` only (`proto9/lib/base/aoslimit.py:6`, `proto9/lib/llm/kernel/llmklimit.py:11`, `proto9/lib/llm/kernel/llmklimit.py:101`).

Judge before hooks and queueing, then again at the head. Compare running + 1, current bytes or recorded usage to max; equality passes. First refusal outranks wait: exit 5, `over limit ...: used ..., max ...` (daily reset time if applicable), ledger row with null tokens. Broken table: 1. Wait: FIFO unless moved, no timeout; head can block others. Warn: log only. Preset fallback skips refusal, not wait; downstream 5 passes through (`proto9/lib/llm/kernel/llmklimit.py:90`, `proto9/spec/llm/kernel/impl/main.md:65`, `proto9/spec/llm/kernel/impl/main.md:81`, `proto9/spec/llm/kernel/impl/main.md:105`, `proto9/spec/llm/kernel/main.md:130`).

Without a table there is still a model-list concurrency cap (default 2). The queue header shows the smallest unfiltered `all` running max with `wait` or `refuse`, else the model-list cap (`proto9/lib/llm/kernel/llmkbase.py:14`, `proto9/lib/llm/kernel/llmklimit.py:77`).

## 5. Read interfaces

`aos req L llm ...` or `aos req L/llm ...` (`proto9/spec/llm/kernel/main.md:23`).

- `tokens [--day YYYY-MM-DD]`: defaults to today UTC; TSV `model caller count in out`, then `total TAB - TAB count TAB in TAB out`; bad-line count if needed. No seconds column or `usage` word. `call` reply may include `"usage":{"in":N,"out":N}` (`proto9/spec/llm/kernel/tokens.md:9`, `proto9/spec/llm/kernel/tokens.md:25`, `proto9/spec/llm/kernel/tokens.md:54`).
- `queue`: `running N/MAX waiting M` plus annotations; TSV number, running/waiting, seconds, model, caller, bytes, history messages. `status`/`state`: first line `idle|busy|stopping`, also at `L/llm/status` (`proto9/spec/llm/kernel/queue.md:16`, `proto9/spec/llm/kernel/main.md:29`).
- `limit ls`: 1-based number TAB JSON, plus diagnostic if broken. `limit set N MAX [--from NAME]`: atomic rewrite, visible next judgement. Invalid args: 2; missing row or I/O failure: 1 (`proto9/lib/base/aoslimit.py:116`, `proto9/lib/base/aoslimit.py:129`, `proto9/spec/llm/kernel/impl/main.md:47`).

## 6. Addition, snapshots and diffs

Cache adds `[1,in,out,sec]` per `(model, from)`, resuming at the last complete line's byte offset. Rebuilds on inode change or shrink below the offset. `snapshot()` captures limit rows for a selection, not usage; `queue_snapshot` feeds notices. No generic `cost`/`stat` or two-point subtraction in surveyed interfaces (`proto9/lib/llm/kernel/llmkused.py:26`, `proto9/lib/llm/kernel/llmkused.py:47`, `proto9/lib/base/aoslimit.py:109`, `proto9/lib/llm/kernel/docs/modules.md:15`, `proto9/lib/llm/kernel/llmkbase.py:20`).

## 7. Quirks

- Refusals grow `calls`/`sec`; pending usage is not reserved. Caller is self-reported (`--from`, else stdin `agent`, else `-`) (`proto9/spec/llm/kernel/impl/main.md:67`, `proto9/lib/llm/kernel/llmklimit.py:104`, `proto9/spec/llm/kernel/main.md:114`).
- Negative finite `sec` can lower sums. Missing `in`/`out` can raise: validation uses `.get()`, summing indexes keys. JSON `null` limit table acts like no file (`proto9/lib/llm/kernel/llmkused.py:47`, `proto9/lib/base/aoslimit.py:96`).
