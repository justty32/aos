This file records how aos refuses a call that needs a model or agent today (like a failed syscall), from proto9 spec and code, 2026-12-23; nothing was run.

Paths under proto9/: K=lib/llm/kernel, E=lib/agent/eca, A=lib/agent, M=spec/llm/kernel, G=spec/agent/main, EK=spec/agent/eca/kernel, S=spec, PK=lib/proc/kernel, LI=M/impl/main.md. [S]=spec only; other rows seen in code. Booked = llm ledger line (rc; `"sent": false` if never sent; no reason field, K/llmkledger.py:16-23).

## 1. Errno table

| Refuser: why | Caller sees | When; retry | Booked |
|---|---|---|---|
| llm limit `refuse` | 5, `llm kernel L: over limit 3 (out all day): used N, max M, resets T` K/llmklimit.py:128-132 | instant, or at queue head K/llmkline.py:151-177. day: after T; run: restart; total: `limit set`; stdin: shrink | 5, sent false K/llmkpart.py:220,245 |
| llm `wait` (`running` only) | nothing | waits, no timeout M/main.md:134 | later |
| llm `warn` | served, log line K/llmkpick.py:62 | - | normal |
| llm broken table | 1, `limit table broken…` K/llmklimit.py:102 | no retry until edited, though 1 means "may work" M/main.md:154 | 1, sent false |
| llm `before_call` hook | 5, `blocked by before_call hook N: reason` K/llmkpick.py:87 | when hook answers; unknown | 5, sent false |
| llm `hold` | nothing; holder, reason only in `llm queue` M/queue.md:38-46 | waits | later |
| llm `drop` | 5, `dropped by W: reason` M/queue.md:67 | any time | 5; sent false only if unsent K/llmkpart.py:261 |
| llm stopping | 1 `stopping` M/main.md:143 | after restart | 1 |
| caller hangs up (incl. agent time limit) | nothing | - | rc null K/llmkpart.py:237,257 |
| upstream HTTP error/429 | 1, `model "m" failed: …`; wait time only if upstream sent one lib/llm/oaicli.py:171-176 | after call; yes | 1, usage unknown |
| upstream unreachable/timeout | 1, `cannot reach…`/`no answer from…` oaicli.py:94-96 | 10 s connect or model timeout; maybe | same |
| model program won't start | 1 `could not be called` K/llmksend.py:83-85 | fix first | sent false |
| lower llm returns 2/3/5 | passed back LI:84, K/llmksend.py:94-96 | as lower | rc kept, no `sent` key |
| unknown model/preset/flag | 2 K/llmkpart.py:218 | instant; no | not booked M/tokens.md:18 |
| eca slots full (`wait`) | nothing; `X/eca/slot` says waiting EK/impl/run.md:66-74 | no K timeout EK/main.md:58; counts in agent's llm limit (3 h) A/agentbaseconst.py:19 | eca ledger when leaving |
| eca `refuse`/`drop` | K: 5, `over limit …: used, max` / `dropped by` E/kernel/ecakjudge.py:53-62, EK/queue.md:43 | instant/queued; no timing | eca ledger rc 5 |
| eca `--nowait`, stopping, broken table | K: 1 E/kernel/ecaktake.py:32-41, EK/impl/main.md:60 | later (broken: after fix) | eca ledger rc 1 |
| eca kernel unreachable | eca-run 125 EK/impl/run.md:25 | after 30 s | none |
| any eca refusal, seen by agent | eca-run 75 (K's 1) or 125 (K's 5, 2, unreachable) run.md:38-39 → adapter 1 `no eca slot: <text>` E/ecallmslot.py:22-27 | read text | not an llm kernel call |
| CLI account usage limit | no special handling: 1 `claude exited N: <CLI text>` E/ecallmclaude.py:80; eca kernel has no quota limit EK/impl/main.md:96 | after CLI run; CLI text only | not verified |
| eca screen open [S] | non-zero, one sentence S/agent/eca/main.md:35 | after close | - |
| agent: any failed model call | `ask` **3**, `llm failed: <llm stdout>`, message kept G/llm.md:39, A/agentask.py:58; `llm_failed` event has `exit`,`reason`,`sec` A/agentround.py:194 | at once; only `ctl retry`/next message, no auto G/llm.md:55 | by llm kernel |
| agent llm time limit (300 s) | 3; event exit 124 + `timeout` S/agent/timeout.md:25-28 | resend adds reminder | rc null |
| agent busy, with/without `--queue` | **not refused**: next step or own round G/main.md:59 | waits | - |
| agent paused | not refused, stays queued A/agentround.py:25 | until resume | - |
| `ask -t` (600 s) | not taken in: **124**, withdrawn; taken in or handed to CLI turn: **3**, id last line, still to be answered G/main.md:33-35, A/agentask.py:38-70 | 124: ask again; 3: `listen id` | - |
| agent stopping/stopped | 1 A/agenttalk.py:27; not running 126/127 lib/base/req/aos_req.py:38-42,138-153; waiting ask 3 A/agentask.py:53 | after start | - |
| `before_received` hook | 1 `not taken: …` A/agenttalk.py:33 | unknown | - |
| `kernel exec`: name taken, bad target, exits at once | 1, `kernel K: …` PK/kernexec.py:90-165, PK/kernlib.py:129 | instant/at startup; change name or `rm` | no ledger |
| `kernel add` | 1 `takes no requests`; no `--name`, so no clash PK/kerncalls.py:129-143 | when it listens | none |
| proc limits, nested kernels | **none built** for procs (spec idea: 5) S/impl/std/limit/ways.md:54. Stacked levels count separately, upper 5 unchanged ways.md:80-82. `ns` box limits lib/proc/ns/nsinner.py:11 (effect not verified) | - | - |
| temporary `S agent ask` S/agent/source.md:51 | model failure **1** A/agentround.py:260; `-t` **124** even if taken in A/agent.py:160; no count limit found | ask again, may redo work | llm only |
| `fork` [S] | 1: busy parent; eca without `--recap` S/agent/fork.md:21-23 | when idle | - |

## 2. Five wanted fields (English text only; no JSON refusal found)

| Refuser | who | which limit | asked | left | wait helps/when |
|---|---|---|---|---|---|
| llm limit | yes | yes | partly (stdin only; `calls`,`running` include this call) | partly (max−used) | partly (day `resets` only) |
| llm broken/hook/drop | yes | partly | no | no | no |
| upstream error | yes | partly | no | no | partly (429) |
| eca kernel | yes | yes | no | partly | no |
| CLI quota | partly | CLI text | no | no | CLI text |
| agent `ask` | partly | relays text | no | no | no |
| kernel exec/add | yes | cause | - | - | no |

## 3. Asking beforehand
- No dry run of a call. `limit status`/`limit check` are not built S/impl/std/limit/ways.md:73.
- llm: `limit ls` (max only), `llm queue` (`running n/limit waiting m`, hold) M/queue.md:16-30, `llm tokens`/`readings` (totals to subtract by hand) M/tokens.md. Snapshots, no promise, no reservation. `tokens` count and readings `calls` include refused lines M/tokens.md:60,82; the `calls` limit does not LI:71.
- eca: `eca-kernel queue` held/limit EK/queue.md:23. `take --nowait` is a real reservation while connected; `adopt` hands it on EK/main.md:52-60,77. `eca-usage` reads account quota, no model call S/agent/eca/eca-usage.md:7.
- `exec --stopped --name` reserves a name S/proc/kernel/exec.md:39; `fork` without `--apply` is a dry run S/agent/fork.md:27.

## 4. Cost of refusal and retry
- Door refusal: no tokens, slot or queue time; a ledger and a log line.
- Head-of-queue refusal costs queue time; dropping a sent call may have spent tokens.
- `wait` eats the caller's time budget.
- eca refusal: no CLI, no tokens. A time-limit-killed round is resent whole; work may repeat.
- Retries: llm kernel none M/main.md:171; agent none G/llm.md:55; eca-run reconnects each 1 s up to 30 s, `take --again` each 3 s run.md:25,29; webchat exit 6 → compact, retry A/agentround.py:198. CLI internal retries not verified.

## 5. Mistakable
- llm **1**: 429, upstream error, timeout, unreachable, stopping, broken table.
- llm **5**: limit, hook, drop, lower 5; only text differs; drop may have cost tokens. A lower 5 is booked without `sent: false`.
- agent **3**: refused, parked, still running, stopped. A refusal reads "accepted, don't resend"; agent ignores 1 vs 5 G/llm.md:57.
- eca **75/125**→**1**: full/stopping/broken/blocked/dropped/unreachable all become a failed model call.
- **124**: withdrawn ask, model time limit (event), one-shot that may have done work.
- kernel exec/add: **1** for every refusal; common code 2 also says "refused call" S/base/call.md:78.
- Unknown outcome, not refusal: **125** incomplete reply S/base/req/main.md:88 (`exec`/`say` may have happened); upstream never connected still counts as `unknown` usage.
