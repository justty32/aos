Argon's independent first draft (stage 2) for tree-text-1223: layered tree-to-text interfaces, executable process with pre-run estimate, ask_agent(), growth path, and structured refusals.

# draft-argon

**Pushback on readings and proto9:** (1) `R3` treats asking live agents as routine, but `facts/tree-numbers.md` shows asking 33 model agents burns **2.2M-4.8M tokens** (17-48x the 100k-129k digest), pollutes live histories (`agent ask` always writes history, `facts/mechanisms.md` 5), and relies on unverified self-reports; `ask_agent()` belongs off by default. (2) `W1` points at `~/aos/mnt`, yet `aos-mount` exposes only child names, `@state`, and `meta.json`; deeper reads jump through `@real` into writable folders (`tree-numbers.md` 5), so read-only discipline is required. (3) `R6`'s `malloc` analogy breaks on mid-flight side effects (`exit 3`/`125`), stacked kernels, and human escalation (Q7).

**Where aos-C interfaces are not enough:** Reuse `claim.json`, `calls.jsonl` (`aos-c1-1223/record-format.md`), `trial-1`, and `read(root)`. Three gaps require additive extensions (not replacement): (a) `calls.jsonl` `refused` is a plain string and `spent` omits callee-side tokens/interruptions -- add optional `refusal` object and `callee_spent`; (b) `read(root)` covers static shape only -- add layered `tree-card/v1` with per-field origin and age; (c) `claim.json` needs read-only/ask-policy fields plus a pre-run estimate step. Comparing two descriptions or process versions delegates to `compare-noq-1223`.

Bins: **1** Format/promise (only Bin 1 uses "must"); **2** Open (`default / chooser / seen / test`); **3** Not yet; **4** For him (1-line why 1-3 fail).

## Q1. The live tree as text (layered output interface)

Split the output into five explicit layers inside one machine record (`tree-map.json`, Bin 1):
- **L1 Shape (`program`, `aos-blueprint read` + `kernel ls -j`):** hierarchy, id, kind, target, cwd, env *names*, ext. **Round-trips** (same shape promise as `aos-c` 5).
- **L2 Config (`program`, `save.json` config keys, `timers`, `srv` role, `src diff`):** model, tools, hooks, timers, goal, system-text hash. Descriptive (partially rebuildable via `src()`).
- **L3 Purpose (`program` if `goal`/`srv` states it, else `model` on digest, else `self` only if escalated):** 1-3 sentences + `grounded_in` + `contradicts`. Descriptive only.
- **L4 Live state (`program`, `@state`/`aos-top`/`agent status`):** running/stopped, idle/busy, 24h call count. Ephemeral.
- **L5 Past digest (`program` cap):** last `<=8 KB` history, `<=2 KB` mail, ledger counts. Descriptive only.

**One text for all readers?** No -- one `tree-map.json` (Bin 1), rendered via `--view` (Bin 2): `blueprint` (L1 only, for rebuilding), `summary` (L1-L4, 1-4 lines/node, ~5-8 KB for 45 nodes, for his review), `node <id>` (L1-L5 for one subtree, for a joining agent). **Bin 2:** `default` `summary`; `chooser` reader (`--view`); `seen` line 1; `test` render all 3 views from one `tree-map.json` and check L1 rebuild matches.

**Literal invented node** (showing source `program`/`model`/`self` and age):
```text
node: root/work/intake-1  (kind: fsm-agent)
  [program at 12:48:48Z, age 0s]   L1: target=$AOS_HOME/src/fsm-text, cwd=/work, ext=[agent], state=running(idle)
  [program at 12:48:48Z, age 0s]   L2: model=api-local/fast, tools=[read_file,mail_send,json_get], timers=1, goal=none, 24h_calls=14
  [model   at 12:47:10Z, age 98s]  L3(digest, luna): Sorts mail into open inbox items; grounded_in=[tools:mail_send/json_get, history:8KB(18), mail:2KB]
  [self    at 12:40:00Z, age 528s] L3(ask_agent): "Watches build failures and alerts ops" [CONTRADICTS: 0 build tools, 0 alerts in 24h ledger]
  [program at 12:48:48Z, age 0s]   gaps: [env_values, secret/, full_history(734KB omitted)]
```

## Q2. The process as a program (text, costs, estimate, caps)

**Why structured pseudo-code (16 lines):** Pure prose hides loop/call counts, breaking pre-run cost estimation; full Python locks implementation. Pseudo-code keeps call edges countable while leaving every function body swappable (agent or program) behind `claim.json`.

```text
program: describe_live_tree(root, on_refusal="degrade", allow_ask=false)
  claim: read_only=true, forbid=[secret, env_values], max_tokens=200k, max_sec=180
  nodes = list_nodes(root)                           # program: kernel ls -j + mount
  for n in nodes:
    meta[n] = read_meta(n)                           # program: @state, meta, save.json config, ledgers
    if meta[n].kind in (kernel, llm_kernel, service) or meta[n].goal != "":
      card[n] = merge_program(meta[n]); continue     # 0 tokens; goal/srv suffices
    dig[n] = digest_history(n, hist=8KB, mail=2KB)   # program: bounded tail of save.json
    r = llm_summarize(meta[n], dig[n], model="luna") # 1-shot llm call; zero writes to n
    if r.outcome == "refused":
      card[n] = mark_partial(meta[n], r.refusal); continue
    if r.unclear and allow_ask:
      a = ask_agent(n, "State role and active tasks in <=2 sentences; no tools.")
      if a.outcome == "refused":
        if a.refusal.code == "E_CAPACITY" and (a.refusal.after_sec or 99) <= 15: retry once
        else: card[n] = merge(meta[n], r, gap=a.refusal)
      else: card[n] = merge(meta[n], r, self_claim=a)
    else: card[n] = merge(meta[n], r)
  return merge(card, gaps_summary, calls_jsonl)
```

**Step breakdown today:**
- `list_nodes()`: program (`kernel ls -j` + mount); `0` tok, `0.11-0.2s`; emits 45 node shapes.
- `read_meta(n)`: program (`@real` `save.json` config keys, `registry.json` target/cwd/env-names, ledger line counts); `0` tok, `~0.3s`; `30,271 B`.
- `digest_history(n, 8KB, 2KB)`: program; `0` tok, `~0.5s`; total `345,013 B` (`30,271` config + `65,259` system + `218,930` history tail + `30,553` mail tail; max node `16,232 B`).
- `llm_summarize`: 1-shot `llm call` on ~34 unclear agent nodes (36 agents minus 2 with goals; 45 worst-case); `103k-132k` in + `10.2k-13.5k` out; zero live interruption.
- `ask_agent(n, q)`: `agent ask`/`aos-fork`; off by default; each asked model agent costs `~400` visible tok plus `~67k-145k` hidden callee re-read (`2.2M-4.8M / 33` avg) and interrupts/pollutes history.
- `merge()`: program; `0` tok, `<0.1s`; emits `tree-map.json`, view, `calls.jsonl`.

**Pre-run estimate printed before running (pack arithmetic, `tree-numbers.md` 6):**
```text
ESTIMATE (45 nodes, 43 running; 3-4 B/tok; no price file -> USD=null)
  program steps (list/meta/digest/merge): 345,013 B -> 0 tokens, ~1 s
  llm_summarize (34-45 nodes):
    in  = 345,013 B / (4..3) = 86,253..115,004 + ~17,000 prompts = 103k..132k tok
    out = 34..45 x 300 = 10.2k..13.5k tok
    subtotal = 113k..146k tokens (vs 3.9M..5.2M full read: ~35x smaller)
  ask_agent (allow_ask=false, k=0): 0 tokens (all 33 model agents would add 2.2M..4.8M!)
  caps: max_tokens=200k, max_sec=180 (chooser: caller --set; checked via trial-1 go_on)
```
After running, each step writes a `calls.jsonl` row (`spent` + `callee_spent`; `at_least` when eca CLI usage is outside the llm ledger). Caller caps via `claim.json` `limits` and `trial-1` `go_on` before each model call.

## Q3. `ask_agent()` as an interface

**Bounds & truth check:** Ask only <=2 sentences with `max_reply_chars: 400`, `timeout_sec: 30`, no tools. Caller cross-checks the reply against program-read ground truth (`tools`, `cwd`, 24h ledger counts, recent history keys) and fills `grounded_in[]` and `contradicts[]` so self-misdescription cannot pass silently.

**Cost & rules:** Live `agent ask` appends to history, re-reads 20k-200k callee tokens, and can block/share a busy round (`mechanisms.md` 5). **Bin 1:** never call non-model nodes (kernels/services/human desks) or stopped nodes (return `E_DOWN`). **Bin 2:** `default` `allow_ask=false`, `mode=fork_or_digest` (`chooser` caller `--ask off|ambiguous|all`, `--ask-mode digest|fork|live_queue`; `seen` output header + `calls.jsonl`; `test` run with `off` [0 asks] vs `ambiguous` on a scratch agent with empty goal).

**Exact input & output JSON (showing Q7 iv refused case):**
```json
// input (1 JSON object)
{"node": "root/work/eca-agent-3", "question": "State role and active tasks in <=2 sentences; no tools.",
 "mode": "live_queue", "max_reply_chars": 400, "timeout_sec": 30,
 "budget_left": {"tokens": 80000, "seconds": 90}, "on_busy": "refuse"}
// output -- refused case (for outcome:"done", answer/grounded_in/contradicts fill and refusal is null)
{"outcome": "refused", "node": "root/work/eca-agent-3", "at": "2026-12-23T12:49:02Z",
 "answer": null, "grounded_in": [], "contradicts": [],
 "refusal": {"code": "E_CAPACITY", "who": "kernel/srv/eca-kernel", "limit": "eca_slots",
  "asked": {"slots": 1}, "left": {"slots": 0}, "retry": "wait", "after_sec": null,
  "detail": "all eca slots held; waiting would exceed timeout_sec=30"},
 "spent": {"model_calls": 0, "tokens_in": 0, "tokens_out": 0, "usd": null, "seconds": 0.04, "asks": 0},
 "callee_spent": {"tokens_in": 0, "tokens_out": 0, "history_written": false, "interrupted": false}}
```

## Q4. The growth path and how interfaces appear

**Policy-free moves:** Each change runs on paired snapshots behind unchanged `claim.json`, judged by `trial-1` `winner` (cost/speed) + `compare-noq-1223` (description quality); adoption spends `trust` (`0` at start).

**How an interface is born:** (1) Starts informal inside 1 agent. (2) When `calls.jsonl` shows a repeatable bottleneck, extract a tool or temporary sub-task (`S agent ask`), writing its JSON contract in the trial folder (`thinking/.../iface/`) -- Bin 2/3, easy to change. (3) Only when a second caller adopts it and a `decl/` check passes does it become a Bin 1 promise under `proto9/spec/`.

| State of process | What does each step | Measured reason for move | Interface appeared (name & file) | Cost now (45 nodes) |
|---|---|---|---|---|
| 0. Agent only | 1 `fsm` agent reads `@real` files and writes text | Baseline (W1) | Existing `claim.json`, `calls.jsonl` (`aos-c1-1223/record-format.md`) | `3.9M-5.2M` tok (20-27 windows), blows cap |
| 1. +Tool 1 (`tree-digest`) | Program runs `list_nodes`, `read_meta`, `digest_history(8KB/2KB)`; 1 agent summarizes 45 | `calls.jsonl`: 85% tokens were raw `fsm` history (`13.3 MB`) | `node-digest/v1` (`thinking/.../iface/node-digest.md`: per-node JSONL + gaps) | `100k-129k` tok (~35x drop), ~90 s |
| 2. +Tool 2 (`tree-card-merge`) | Program builds L1+L2 for 45 + full cards for 11 non-model/goal nodes; agent writes L3 for 34 | `calls.jsonl`: agent mistyped paths on 3/45 nodes & spent ~25k tok copying facts | `tree-card/v1` (`thinking/.../iface/tree-card.md`: L1-L5 + origin/age + gaps) | `85k-110k` tok, 0 path typos, ~60 s |
| 3. +Sub-task (`batch-l3`) | Throwaway `S agent ask` chunks (6 nodes/call, cheapest model `luna`/`haiku`) write L3; main agent only handles unclear/escalations | `calls.jsonl`: serial agent took 60-90 s; `compare-noq` showed cheap model tied on paired review | `summarize-batch/v1` + `refusal/v1` (`thinking/.../iface/refusal.md`) | `90k-115k` tok on cheap model, ~18 s wall |

## Q5. Impossible or unwise

- **Never in the text (Bin 1):** `registry.json` env *values* (`kernreg.py:2`), anything under `secret/` (`tree-numbers.md` 5), `X/eca/usage.jsonl` tool inputs, `X/eca/claude/` private memory, full histories/mail/attention contents, external CLI transcripts.
- **Stale at once:** `@state`, running round phase, queue depths, history byte size (`+0.1 MB/min`). Stamp `at` UTC on every L4/L3 field and keep L1 rebuildable blueprint separate.
- **Useful length:** ~4-8 KB (1-3 lines/node) for default review; deep cards via `--view node <id>`. **Bin 2:** `default` 3 lines/node; `chooser` reader `--max-lines`; `seen` header; `test` `--max-lines 1` emits 45 lines.
- **Trusting text over the tree:** Always print `at`/age and `gaps[]`, and let a cheap program diff L1 against live `kernel ls -j` on open, warning `STALE: N nodes changed since <at>`.

## Q6. Objection and first step this week

**Strongest objection:** With 15 `fsm` agents sharing one `cwd`, 0 `purpose` fields, and only 2 goals set (`tree-numbers.md` 2, 4), L3 summaries from `system` + 8 KB history may yield vague boilerplate ("a text agent in the repo") -- slower and less useful than adding an optional 1-line `purpose` field to node config! **Changes my mind if** he reviews the week-one output on the real 45-node tree and ticks >=80% of the 34 agent cards as accurate and faster than checking `aos-top` + folders.

**Smallest step this week** (read-only on real tree via `@real`, cheapest model, `ask=off`, zero live agent asks, zero repo/tree writes):
- **Proposed command:** `thinking/2026-12/23/tree-text-1223/try-describe.py --root ~/aos/mnt --model luna --ask off --max-tokens 150000`
- **What he sees:**
```text
tree-text (read-only, view=summary, model=luna, ask=off, cap=150k tok)
ESTIMATE: 45 nodes (43 up, 2 down) | digest=345KB -> 103k-132k in, 10k-14k out | USD=null | asks=0
DONE 24s | cards: 45/45 (34 model, 11 program, 0 asked, 0 refused) | spent: 112k in, 9.4k out, USD=null
root/kernel-1/fsm-agent-1  [running]  tools=7  24h=12  (model 2s ago) Sorts open inbox items...
... (45 lines; full JSON: /tmp/tree-text-r1/tree-map.json; calls.jsonl written)
gaps: env_values, secret/, full_history(14.5MB), eca_cli_transcripts
```

## Q7. Refusal (W2)

**(i) Minimal errno list (6 codes, mapping `facts/refusals.md`):**

| Code | Today's failures (`facts/refusals.md`) | Retry? | When |
|---|---|---|---|
| `E_BUDGET` | llm limit `refuse` (5), CLI quota (1), caller cap | After reset/raise | `after_sec` (day reset) or cap raised |
| `E_CAPACITY` | eca slots full (5/75/`--nowait`), llm `running` wait, HTTP 429 | Yes (bounded) | `after_sec` or slot frees |
| `E_POLICY` | `before_call`/`before_received` hook (5/1), `llm drop` (5), `ask=off` | No | After policy/hook edit |
| `E_DOWN` | stopped/stopping/unreachable (1/125/126/127), eca screen open | After start/close | Target up / screen closed |
| `E_BAD` | unknown model/flag (2), broken limit table (1), bad target (1) | No | Fix config/input |
| `E_UNKNOWN` | `agent ask` exit 3 (taken/parked/failed), 124/125 timeout/partial | **No blind retry** | Inspect (`listen id`/`status`) first |

**(ii) Program behavior on refusal (Bin 2):** Options: `fail`, `skip`, `degrade` (keep L1+L2 + gap), `retry`, `ask_payer`, `ask_user`. `default`: `degrade` per node (1 short retry on `E_CAPACITY` if `after_sec <= 15`), `fail` only if `list_nodes` fails; `chooser`: caller `--on-refusal`; `seen`: output header + `calls.jsonl`; `test`: inject `E_CAPACITY` on 2 nodes -> 43 complete, 2 partial. **Partial marking (Bin 1):** header + `gaps[]` state exact count and refuser, e.g. `partial: 12 of 45 nodes not asked (E_CAPACITY from kernel/srv/eca-kernel: eca_slots 0 left)`.

**(iii) Pre-check / reservation:** Today (`refusals.md` 3) has no dry-run; `limit ls`/`llm queue`/`eca-usage` are raceable snapshots; only `eca-kernel take --nowait` reserves a slot while connected. **Bin 1 promise:** a pre-check promises only "fit at snapshot `at`", never execution success; even a slot lease cannot promise upstream API quota.

**(iv) Wire format (Bin 1) & proto9 gaps:** Fixed `refusal` keys (Q3 JSON): `code`, `who`, `limit`, `asked`, `left`, `retry` (`no|wait|after_reset|inspect`), `after_sec`, `detail`. Today's gaps (`refusals.md` 2, 5): English text only (no JSON); `agent ask` collapses 4 states into exit `3`; `eca-run` collapses 6 into exit `1`; `asked` and `after_sec` are mostly absent. Wrapper translates current exits/stderr into this object (`null` where absent).

**(v) Cost of refusals & where the syscall analogy breaks:** Door refusals cost `0` tok + `~0.01s` + 1 ledger/log row; waits burn wall time; dropped/`E_UNKNOWN` calls may burn tokens (`at_least` set) and retries duplicate work. Every attempt writes a `calls.jsonl` row. **Where `malloc` breaks:** (1) `malloc` fails atomically at the door with zero side effects and exact `ENOMEM`; aos spans stacked kernels (`proc -> agent -> llm/eca -> upstream`) and returns `E_UNKNOWN` (3/125) mid-flight where work may continue; (2) no single kernel owns slots, tokens, CLI quota, and trust together; (3) an aos refusal can escalate to a **person** to raise a cap or grant trust.

**Bin 3 (Not yet):** `purpose` field in `meta.json`; structured JSON refusals inside `proto9/lib/`; llm-kernel leases; reading CLI transcripts. **Bin 4 (For him):** None (running the week-one trial or asking live agents is a go-ahead, not a design question).

*Unverified: live history/mail/system/secret contents; eca CLI transcript sizes (20k-200k assumed); `ns` box limits; finished `aos-c2-1223` code (read half-built).*
