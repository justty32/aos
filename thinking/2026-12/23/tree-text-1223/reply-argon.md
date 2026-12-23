Argon's stage-3 cross-reading for tree-text-1223: replies to fable and astra, self-corrections, and final positions A-K.

# reply-argon

## Cross-reading

### On fable

- **Changed my mind (free steps first, config/history split, `U` mark, upstream = `failed`, objection):** Doing free steps 1-2 first to price steps 4-6 from real byte counts (Q2) beats blind pre-estimates. Splitting `digest_config` (reusable while hash holds, foldable across identical short system texts per host facts) from ephemeral `digest_history`, adding source mark `U` (confirmed by him), treating upstream errors as `failed` (not refusal), adding `"guessed": true` while parsing English, and warning never to feed old descriptions back to a node (Q5) are sharp upgrades I adopt. Fable's Q6 objection (a creation-time purpose line vs re-guessing) is stronger than mine.
- **Agree:** Listing the asked node in `touched`, booking `paid_by`, 5-in-a-row refusal circuit-breaker, never resending on exit 3, and keeping descriptive lines ignored by `build`.
- **Disagree (week-one step, `pending` as refusal, auto-retry, tool 1):** (1) Fable's default & week-one step (`--steps shape,config --model haiku`) sends real system texts to paid `haiku`, which today's permission ruling does NOT cover yet (Position B). (2) Putting `pending` inside `refusal.kind` conflates "nothing done" with "accepted, may still run" -- astra is right to keep `pending` as an outer `outcome` (Position C). (3) Default 1 retry on `no_room` is noisier than 0; *one interface (Bin 2):* default `retries: 0`, caller opts into `--retries 1` for unsent `no_room` within remaining time, test with tiny scratch limit. (4) `list_nodes` alone as Tool 1 understates the main move (local field reader `read_meta` is where the 0-token win starts), though fable's "brought in" vs "created" distinction is exact (Position G).

### On astra

- **Changed my mind (outer `pending` vs inner `refusal`, 0 retries, local field reader, root & `since`):** Separating delivery `outcome` (`pending` + message id) from an inner `refusal` cleanly solves exit 3 and downstream slot refusals. Default 0 automatic retries, using a local approved field reader (matching today's ruling!), describing the root itself, pairing path with `since` (path alone misses restarts), noting 45 seen / 43 running, and noting an `eca` line need not name a slot kernel (`proto9/spec/agent/eca/kernel/main.md`) are concrete fixes I adopt.
- **Agree:** Distinguishing live self-report from fresh `S agent ask` on supplied evidence; never auto-escalating to the user or swapping payers; keeping `UNKNOWN`/transport crashes as `failed`.
- **Disagree (mount-only + model step, missing `unavailable`, 4 heavy row keys):** (1) Per host facts, mount-only sees only name, place, kind, and state -- calling `luna` on 3 masked names/states proves nothing, whereas a 0-token local field-reader run (`Rung 1`) is already permitted and immediately useful (Position B). (2) Astra's 4 refusal codes (`BUSY`/`LIMIT`/`DENIED`/`INVALID`) lack a slot for stopped/paused/screen-open nodes; merging `BUSY`+`LIMIT` into `no_room` frees a slot for `unavailable` while keeping 4 codes (Position C). (3) Adding `estimate`, `observations`, `attempt`, `coverage` bloats `calls.jsonl`; keep node observations in `tree-map.json` (Position D).

### Self-corrections

- My week-one step sent real `system`/`history`/`mail` to `luna`, which violates today's permission ruling (fixed in Position B).
- Host confirmed `llm call --from <tag>` is stored in the ledger and `--max-tokens` exists, so one-shot calls book exact (only live `agent ask` and eca CLI stay `estimated`).
- Collapsed my 6 errno codes to 4 by moving `E_UNKNOWN` to `outcome: "pending"/"failed"` and merging budget+capacity into `no_room`; dropped `grounded_in`/`contradicts` from `calls.jsonl` (keep on node cards).

## Positions

**A. Layers and source marks.** Five layers in one canonical `tree-map.json` (Bin 1): `shape` (incl. root, stopped, `since`; builds back), `config` (target/cwd/env-names/ext build back; tools/model/timers/goal/`src diff`/config-hashes descriptive), `purpose` (descriptive), `state` (ephemeral), `past` (bounded tail, descriptive). Four source marks (Bin 1, every claim + `at` UTC): `P` (program), `M` (model + source hash, `unchecked` until verified), `N` (node's own words), `U` (confirmed by him). One row set, three views agreed (Bin 2 `--view`: default `him` 1-screen with equal hashes folded; `agent` blueprint+gaps only; `joiner` subtree; chooser reader; seen line 1; test `agent` builds back with 0 purpose text).

**B. Depth ladder and first step.** One ladder (Bin 2 `--depth`; chooser caller; seen header; test Rung 1 vs Rung 2 in scratch):
- **Rung 0 (`mount`):** name, place, kind, `@state` (`0` tok, `0.1s`, allowed) -- too thin for a model.
- **Rung 1 (`meta`, default & THIS WEEK'S FIRST STEP):** local field reader gives shape, settings, tools, sizes, ledger counts, grouped system-text hashes (`0` tok, `<1s`, **allowed now**).
- **Rung 2 (`config-llm`):** 1-shot `llm call --from <tag>` on unique system texts + tools (`<=35k-43k` tok, far less after hash folding; local model or `luna`; **needs go-ahead 1**).
- **Rung 3 (`digest-llm`):** adds bounded `8 KB` history + `2 KB` mail (`108k-137k` tok; **needs go-ahead 2**).
- **Rung 4 (`ask-live`):** live `ask_agent()` on unclear nodes (`+67k-145k` hidden tok/node; **needs go-ahead 3**).
Program-only Rung 1 IS worth showing him: 0 tokens, allowed now, shows shared cwds, exact system-hash folding, and real byte estimates for Rung 2.

**C. Refusal (4 kinds + fixed fields).** Four kinds (Bin 1): `no_room` (limit/slot/quota/size full), `forbidden` (hook/drop/grant/unaskable kind), `unavailable` (stopped/paused/unreachable/screen open), `invalid` (bad args/target/broken table). Fixed `refusal` keys: `kind, by, limit, asked, left, retry_after, sent, guessed, raw`. "Taken, not answered" (`exit 3`, uncertain `124`/`125`) is a separate outer `outcome: "pending"` (with `left_behind`, never resend; may hold an inner `refusal`). Upstream HTTP/CLI crash is `outcome: "failed"`, not a refusal.

**D. Call row extras (4 optional keys over `record-format.md`'s 13).** Add `refusal` (C's object), `left_behind` (msg id on `pending`), `callee_spent` (`tokens_in/out, history_written, interrupted, paid_by` on live asks), and `spent_max` (paired with existing `estimated: true` on estimate rows). Dropped from my draft: `grounded_in`, `contradicts`, `answer` (keep on `tree-map.json` cards, not `calls.jsonl`).

**E. `ask_agent()`.** Default `off` (`asks_live: 0`, Bin 2; chooser caller; seen header; test `0` vs `1` in scratch). Three modes (Bin 1): `fresh` (1-shot `llm call`/`S agent ask` on supplied digest, exact `--from`, not self-report), `fork` (`aos-fork`, parent untouched), `live` (`agent ask --queue`, writes live history). Never asked by default: kernels, llm-kernel, services, human desks, remote doors, stopped/paused/busy agents, parked rounds. *Worth 67k-145k hidden tokens only when config, tools, and bounded digest still leave a high-value node's purpose unknown or contradicted AND the live agent holds unlogged context only it can explain.*

**F. Behavior on refusal.** Default (Bin 2): skip refused step for that node, keep earlier layers, log row, go on; fail whole run only on `list_nodes` or `<out>` failure; stop that step after 5 equal refusals in a row from one refuser (chooser caller `--on-refusal`; seen header; test tiny scratch limit). Retry default: **0** (opt-in `--retries 1` only for unsent `no_room` inside budget; never resend `pending`). Exact partial mark (Bin 1): `partial: <done>/<total> <step>; <n> skipped (<kind> by <by>, limit <limit>, left <left>, retry_after <t>)`.

**G. Interfaces brought in vs created + worked table.** Rule: (1) An interface gets a name when a second caller or swappable tool/sub-task must exchange structured data. (2) It is written first as `claim.json` + JSON schema in the line folder (Bin 2/3). (3) It becomes a Bin 1 promise under `proto9/spec/` only when two independent parts depend on it and a `decl/` check passes. **Brought in** = binding an existing aos contract (`read(root)`, `calls.jsonl`, `trial-1`) in the names file; **created** = defining a new contract (`node-sheet`, `digest-slice`, `refusal`).

| State | What does each step | Measured reason | Interface (name & file) | Cost now (45 nodes) |
|---|---|---|---|---|
| 0. Agent only | 1 agent reads `@real` and writes text | Baseline (W1) | Brought in: `claim.json`, `calls.jsonl` (`aos-c1-1223/record-format.md`) | `3.9M-5.2M` tok (20-27 windows) |
| 1. +Tool 1 (`read-meta`) | Local field reader gets shape, settings, sizes, hashes; agent summarizes | 85% of 15.6 MB is `fsm` history; local parser permitted & 0 tok; hash folding | Brought in: `read(root)`; Created: `node-sheet/v1` (`thinking/.../iface/node-sheet.md`) | Rung 1 `0` tok (`<1s`); Rung 2 `<=35k-43k` tok |
| 2. +Tool 2 (`digest-slice`) | Local cutter takes `<=8 KB` history, `<=2 KB` mail; agent summarizes | Drops 15.6 MB to `345 KB` (~35x) without giving raw `save.json` to models | Created: `digest-slice/v1` (`thinking/.../iface/digest-slice.md`) | `100k-129k` tok (~90 s serial) |
| 3. +Sub-task (`batch-l3`) | Temp 1-shot `llm call --from <tag>` (local/`luna`) per chunk; main agent checks & merges | Max node `16.2 KB` fits cheap model; exact `--from` tag; refusal isolates 1 node | Created: `ask-refusal/v1` (`thinking/.../iface/refusal.md`) | `108k-137k` tok cheap model (less folded), ~20 s |

**H. The estimate.** Yes: **"do the free steps (Rung 1), then price the rest"** from measured bytes and unique hash counts. The range promises 3-4 B/tok arithmetic over actual input bytes (excluding cache/prompt overhead, `USD=null` without a price file), not a remote ceiling. The cap (`limits` + `trial-1` `go_on`) promises no new call starts once hit; an in-flight call can still finish past it.

**I. Creation-time purpose line.** It **feeds** L2 (as a creator/node `N` field, 0 tokens to read) and does **not** replace this work: labels go stale as prompts and tools evolve, while this describer checks declared purpose against observed tools, cwds, and ledgers to catch drift. Tell him: *"Add an optional 1-line `purpose` to node config so Rung 1 is near-instant and free; keep this describer to fill missing ones and catch drift."*

**J. Strongest objection & fast stop rule.** *A live describer risks becoming a costly, stale second directory rebuilding what the creator already knew, adding nothing over a 0-token Rung 1 sheet plus an optional `purpose` line.* Stop rule (3-minute review): run Rung 1 (0 tok, <1 s) and, if approved, Rung 2 on unique system texts (`<=43k` tok on local/`luna`); stop before Rung 3/4 if `<60%` of model sentences add useful facts beyond Rung 1's sheet.

**K. Bin 4 & ordered go-aheads.** Bin 4 design questions: **none**. Ordered go-aheads: (0, allowed now) run Rung 1 local field reader on `~/aos/mnt` and show the 1-screen sheet + estimate; (1) allow local model or `luna` to read real `system` texts (Rung 2); (2) allow bounded `history`/`mail` tails (Rung 3); (3) allow `ask_agent()` on named live agents (Rung 4).
