# Eca kernel and CLI usage

Source prefixes: S = `proto9/spec/agent/eca/kernel/`; L = `proto9/lib/agent/eca/kernel/`; U = `proto9/lib/agent/eca/ecallmusage.py`. K is the kernel endpoint; X is the eca proc.

## 1. What is counted

- One slot per participating CLI process, including an idle screen or a turn that takes another message midway. The eca's llm line names K by absolute path; no K named means no request or count. Other CLIs do not count. (S/main.md:27, :62)
- `running`: held slots including orphans, plus one for the candidate when judging. `mem`: latest current bytes across measured slots. `cpu`: cores used over the last sampling interval. Per slot, the ledger records wait and hold in seconds, peak bytes, and CPU seconds. (S/impl/main.md:42, :80)
- eca-run supplies the CLI's systemd scope cgroup under `aos-eca.slice`. K reads `memory.current`, `memory.peak`, and `cpu.stat`'s `usage_usec` on receipt, every 10 s, and at release if the scope still exists. Totals cover K's slots, not the whole slice. (S/impl/main.md:63)
- Claude reply `usage`: token counts `fresh`, `cache_read`, `cache_write`, `in` (their sum), and `out`; optional `turns` comes from `num_turns`, optional `ctx` is the last API trip's input prefix in tokens. (U:18)

## 2. Where it is stored

- `K/eca-kernel/ledger/<UTC date>`: append-only JSONL, one record on slot return or when a caller leaves without a slot. `sec` is null if never granted; `rc` is K's code or null for a returned slot or disconnected waiter. Unmeasured values are null, with `measured:false` only if a slot was granted but never measured. Seconds are rounded to three decimals. Spec example (S/impl/main.md:116; L/ecakledger.py:14):
  `{"t":"2026-12-19T09:30:00Z","from":"/home/u/aos/run/root/kernel/procs/opus","cli":"claude","how":"turn","wait":48.2,"sec":612.0,"mem_peak":913000000,"cpu_sec":88.1,"rc":null}`
- `X/eca/usage.jsonl`: one JSON line per CLI result with a usage object, with `at` (UTC), `sec` (elapsed seconds), `kind` (`round` or `compact`), and `cli` (CLI JSON minus `result`; denied tool inputs masked and bounded). This is not the normalized reply `usage`. (U:1, :49, :61)
- `K/eca-kernel/status` is text; `limits.json` beside it is a JSON array of rules. eca-run also writes `X/eca/slot` as one JSON object: `state`, `number` (null while waiting), `since` (Unix seconds), `cli`, `how`, `kernel`, `pid`, `start`. It removes its own record on exit. (S/impl/main.md:16, :102; L/docs/02-choices.md:14)

## 3. Counters, gauges, restart and rollover

- Scope `usage_usec` is a cumulative CPU counter; scope `memory.peak` is a lifetime high-water mark. Current memory, held/waiting counts and interval CPU cores are gauges. Claude token counts are per result, not lifetime counters; `ctx` is a point reading. (S/queue.md:16; S/impl/main.md:63, :90; U:18)
- Stop closes held requests and rejects waiters/new takes/adopts with 1; CLIs keep running and orphans are booked as-is. Restart clears live slots and queue and restarts numbering at 1. Live holders retry `take --again` every 3 s; it gives a new number/key, but `X/eca/slot` keeps `since`. UTC midnight changes the ledger file selected at booking, not the live readings. The CLI ledger has no daily rollover: before an append, a file already over 1 MiB replaces `.1`. (S/main.md:103; S/impl/main.md:29; L/docs/02-choices.md:23, :32; L/ecakledger.py:26; U:69)

## 4. Limits and slot lifecycle

- Rule keys: `cost`, `who`, `per:"now"`, `max`, `then`, optional `cli` and `how`. `running` allows `all`, `each` or a self-reported name, max >= 1, and `refuse`, `wait`, or `warn`. `mem` and `cpu` require `who:"all"`, max >= 0, and allow only `wait` or `warn`; unsampled slots and the new caller contribute zero. No table means no limits; no account/provider quota or hard CPU/memory cap. (L/ecaklimit.py:15; S/impl/main.md:36, :72, :92, :110)
- Refuse is checked before wait; refusal returns 5. Wait is FIFO within a blocking rule, not across unrelated rules; `--nowait` returns 1. Warnings log once per caller/rule. A broken table returns 1; malformed calls return 2. Changes in queue, slot release, `limit set`, and the 10 s sample trigger rejudging. `--again` bypasses all limits. `drop` returns 5 to a waiting caller; `move_to` reorders waiters. (L/docs/01-modules.md:14; S/impl/main.md:53; S/main.md:122; S/queue.md:37)
- Grant is `slot <number> <key>` on an open `take` connection. Disconnect releases it unless scoped processes remain; an orphan holds its slot until the one-second `cgroup.procs` check finds it empty. `adopt <number> <key>` transfers a held slot without releasing it (old connection exits 0); a wrong key or an unheld slot returns 1. K never kills a CLI. (S/main.md:48, :70; S/impl/main.md:68)

## 5. Read interfaces

- `K eca-kernel <word>` or `K/eca-kernel <word>`. `status`: `idle`, `busy`, or `stopping`. `queue`: `running <held>[/<limit>] waiting <waiting>; ...` with `mem <bytes>` and `cpu <cores>`; then TSV `number state seconds cli how from memory-bytes cpu-seconds`, held/orphan before waiting, with `-` for missing readings. `limit ls`: number TAB JSON rule; `limit set <number> <max>` edits that rule. eca-llm supplies the reply's `usage` object; the listed sources show no separate usage query. (S/main.md:21, :36; S/queue.md:16; S/impl/main.md:34; L/ecaklimit.py:11; U:18)

## 6. Existing sums and differences

- CPU cores are interval usage; after `--again`, slot CPU seconds subtract the first reading, leaving downtime unbooked. Peak memory is not rebased. `added()` sums result keys across a run except `ctx`, which takes the last supplied value. (S/impl/main.md:42, :90; U:40)

## 7. Quirks

- A scope often vanishes before the final read, missing the tail of CPU usage; Windows or a failed scope can still take a slot. A forced kill may leave stale `status`. The limit table reader is already shared with the llm kernel. (S/impl/main.md:67; S/main.md:116; L/docs/02-choices.md:37; S/main-detail.md:21; L/docs/01-modules.md:17)
