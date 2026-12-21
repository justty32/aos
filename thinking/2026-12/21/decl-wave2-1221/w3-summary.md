This file is opus's summary of the two wave-3 collections (w3-collect-a.md, w3-collect-b.md) for fable to plan decl-all wave 3 from; it states scope, costs, options and the user's questions, and decides nothing.

# decl-wave2-1221 / w3-summary

← [plan](plan.md)｜[review](review.md)｜[collect-a](w3-collect-a.md)｜[collect-b](w3-collect-b.md)｜[fable.md](../../20/decl-all-1220/fable.md) §4–§7

Parts: [w3-summary.md](w3-summary.md) (sections 1–3) ｜ [w3-summary-2.md](w3-summary-2.md) (sections 4–5)

Costs are the collectors' estimates; nothing was run. A cell = every test file of a spec on one object. `S=proto9/spec`.

## 1. What wave 3 would cover

| Group | Rules | Cells | Cost (default run) | Source |
|---|---|---|---|---|
| Stop/restart/sleep, proc side (proc/kernel restart, registry off, kill timing, `--log` trim, rename, as-kernel; proc `ctl stop`; ns reread; hook kept) | ~24 | ~14 | ~110 s, +22 s for two 11 s cells (kill on a hanging added proc) | A §1 |
| base/ext kept across stop/start (generic script on a disposable object) | 4 | 3 | 15 s | A |
| agent restart (carry-over, ids, callers at stop, timeout, park, tokens/`started`, timer kept/missed/skip, mail spool at start, 1 MiB / 2000-entry limits) | ~22 | ~14 | ~95 s | A |
| Extensions "stop and start again" (compact, goal, image, tools-call, aos-mcp, claude session on stub) | ~8 | 4 | 40 s | A |
| llm/kernel stop, hold across restart, as-llm | 8 | 4 | 32 s | A |
| eca / eca kernel / a2a on the stub CLI (stop, `open --wait`, timeout) | 8 | 5 | 40 s, +35 s opt-in (K unreachable, impl 30 s) | A |
| webchat page-less limits (`max_sends`, named sessions, `limit`) | ~5 | ~3 | ~15 s | A |
| Peer round trip on one machine (two roots, fake-llm port agents, local bare git) | ~17 | — | ~90 s + 10–20 s fixture; 501-letter bundle >10 s | B §1 (A has one 15 s peer row, overlapping) |
| eca rounds on a real CLI (`claude` on haiku): reply, same conversation, join turn, images, `--fresh`, ledger, events, guard, `/usage`; a2a, interrupt, claude compact/session/hook events; eca-kernel `mem_peak` | ~21 | — | ~28 calls (B: 25–35), 5–8 min | B §2 (w3-collect-b-2.md) |
| Long waits (>10 s): a2a T 30 s, peer `hold_max`, K unreachable 30 s, 501 letters, two 11 s cells, NK-of-NK 20 s | ~6 | — | ~60 s+ | A §2.4 (w3-collect-a-2.md), B Q7 (w3-collect-b-2.md) |
| Wave-2 drop-outs | | | | |
| · proc/ns | ns/kernel.md:48-53 (1 restart rule) | 1 | 8 s | rest already in the five ns harnesses |
| · image-gen (`S/llm/image-gen.md`, agent/image image-gen.md, compact media :62) | ~5 | — | needs code first (no fake returns media; `lib/llm` has `openai-image`, no `openai-image-gen`) | B §0 |
| · attention butler | butler.md (~6 T) | — | 600 s shipped wait; a fixture could set `butler_wait` (impl.md:19 conf key) small | not collected in detail |
| · webchat page-bound send side | ≈63% of webchat | — | prose by ruling (plan §1; fable §5 option a) | B §3 (w3-collect-b-2.md) |
| · wca beyond layout/exit codes | main, session, long, scope | — | prose | B §3 (w3-collect-b-2.md) |
| · base/cmd shell.md (14) | only if wave 2 notes it unbuilt (zsh + pty) | 1 | ~5 s | plan §3 row 3 |

Totals: A ~83 rules / ~50 cells / ~365 s default + ~60 s slow-only; B ~17 peer rules (~1.5 min) + ~21 real-CLI rules (~28 calls). Overlaps to dedupe: eca main-screen `open --wait` and timeout (A stub vs B stub-that-sleeps), eca kernel stop, claude/session.md (A on stub, B real and deletes a transcript), peer hold/port-agent-stopped (A row vs B main.md:89,108).

Stays prose (B): peer cross-machine paths, trust, push key, real small-model port wall, 30 min clock, died-mid-sync; webchat send side; wca adapter; impl.md defaults (writing-decl: not requires).

## 2. Already covered by existing harnesses (keep there)

- Whole-root moves: `portable-move`, `updatable-follow` (~1–2 min each, own roots): wave 3 at most adds a note or a narrow cell.
- `kernel-race` (start vs kill, stop while waking), `agent-save` (`--queue`, kill -9, listen), `hook-robust` (unreadable hook file, blocking hooks end on kill).
- The five ns harnesses (`ns-exec-link`, `ns-sock`, `ns-nest-ro`, `ns-widen`, `ns-proc`).
- eca on stub: `eca-peek-llm`, `eca-kernel-line`, `eca-usage-mask`, `eca-guard`; `audit-misc` parts `p-eca`, `p-timer`, `p-webchat`.
- `mail` (no restart), `audit-tails` (1 MiB json_get, unreadable outbox), `peer-link` (hostile commit; no `sync` anywhere), `webchat-http`.
- base/home, proc/portable, proc/updatable: own harnesses (plan §1).

## 3. Support the harness would need (options)

- **Owner helper**: a script printing K and id from `$AOS_OBJ` (exit 1 if X is not `K/kernel/procs/<id>`), first line after the probe. Option: one shared script under `S/proc/kernel/test/`, or each test derives it inline.
- **Disposable objects (D)**: ~8 (D-agent, D-plain trapping TERM, D-added with hanging `ctl stop`, NK with 2 children, D-llm, D-eca, D-eca-kernel, D-wc). Options: own `tree-test-restart.sh` + `tests-restart.tsv`; or spread over each sub-line's `tree-test-<sub>.sh` (exceeds plan §4's 4 per line); or reuse wave-2 objects (breaks "never on core or wave-1 objects"). Open point: a stopped-and-restarted D counts as "X as found" only if it is the test's own.
- **Peer fixture**: `tree-test-peer.sh` with a second root, two fake-llm port agents, bare repo, short `wait`/`hold_max`/`tell_after`/`stuck_after` (peer impl.md:53-56); torn down via `rec_pid`.
- **Slow / long mode**: options: `fit-test --slow` + `slow-*.tsv`; a separate "long" harness; leave >10 s rules prose. Default fit-test would grow from ≤5 min (plan §4) by ~6 min if all of A runs by default.
- **Real mode**: `tree-real-eca.sh` (plumbing exists: fitlib.sh:37 skips `tree-real-*` unless `--real`; `test/run` never passes it). Rows in a `--real`-only table (a listed unknown object FAILs). Trap kills own tmux server, eca, kernel; print a call count from `usage.jsonl`. Options for when it runs: only `--real`, or also by default.
- **Images out**: options: a `draw` word in fake-llm (code in `lib/llm`), a local HTTP stub behind `openai-image` `--url`, or prose until `openai-image-gen` ships.
- Timing tests: tolerance windows (kill 5 s → accept ~4.5–8 s), `date +%s.%N` as `late.sh`; >1.5 s requires via inst way + `timeout_ms`.
