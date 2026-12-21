This file is fable's design for decl-all wave 3 (the rest of T: stop/restart, long waits, peer round trip, eca on haiku); verdict: buildable as step 0 plus seven short lines once wave 2 has landed, default test time grows about 2 min, and it hinges on one new name that needs his word.

# decl-wave2-1221 / w3-fable

← [w3-summary](w3-summary.md)｜[plan](plan.md)｜[review](review.md)｜[decl-all fable](../../20/decl-all-1220/fable.md)

Parts: [w3-fable.md](w3-fable.md) (sections 1–7) ｜ [w3-fable-2.md](w3-fable-2.md) (sections 8–9)

Nothing was run; figures are the collectors' estimates (w3-summary §1). Kept: prose beside checks; all requires exit 0; webchat/wca send side prose only; real turns on haiku only, never the live tree; an expensive model needs his word.

## 1. The crux: one gate

Wave 3 tests stop X, take long, or need a model turn. A spec's `test/` runs whole on every row of that spec, and anyone may run `--test` on their own object: ungated, that restarts a live agent and calls its model (against "X as found" and "no cost").

Design: a wave-3 test file runs the kind's probe, then a guard that exits 0 unless the caller allows its class (fable §2 rule 3, "optional items pass empty"). One variable holding a word list, **`AOS_DECL_ALLOW`** [his word]: `stop` (stops or restarts X through its kernel), `slow` (over 10 s), `cost` (a model turn). The checker is not edited. fit-test sets it per row, by the table the row came from, never for the whole run. Writing-decl "Tests in test" gets one sentence on the gate.

## 2. What goes in

| Line | Content (rules) | Mode | Est. |
|---|---|---|---|
| 0 harness | §3; pilot: agent/timer kept/missed/skip across restart | — | — |
| 1 kernel-stop | proc/kernel restart pages, registry off, kill timing, `--log` trim, rename, as-kernel (~20) | slow | ~90 s + two 11 s cells |
| 2 proc-stop | proc `ctl stop`, hook kept, ns/kernel.md:48-53, base/ext kept across stop/start as a generic script (~9) | slow | ~45 s |
| 3 agent-stop | agent restart: carry-over, ids, callers at stop, timeout, park, tokens, mail spool, 1 MiB / 2000-entry limits (~22) | slow | ~95 s |
| 4 ext-llm | compact, goal, image, tools-call, aos-mcp, claude session on the stub (~8); llm/kernel stop, hold, as-llm (8) | slow | ~70 s |
| 5 eca-rest | eca / eca kernel / a2a on the stub: stop, `open --wait`, timeout (8); butler on a small `butler_wait` (~6); a2a T 30 s, K unreachable 30 s, NK-of-NK 20 s; wave-2 leftovers its notes list (webchat limits, shell.md) | slow; leftovers default | ~60 s + ~85 s long |
| 6 peer | round trip, two roots, fake-llm port agents, local bare git (~17) | own harness | ~110 s default; +~40 s slow (501 letters, `hold_max`) |
| 7 real-eca | eca rounds on `claude` haiku (~21) | `--real` | ≤35 calls, 5–8 min |

Order: 0 alone; then 1+2; 3+4; 5; 7 last and alone, after question 4 (w3-fable-2.md §9). Line 6 shares no file with the others and runs beside any batch. One opus lead, one sonnet per line, two at once. Start: wave 2 handed in, its notes read.

Overlaps: `open --wait`, eca timeout, eca kernel stop: stub only. claude/session: stop/start on the stub, the transcript rule real. Peer hold and port-agent-stopped: line 6 only.

Peer is a harness (`peer-sync`, beside `peer-link`), not spec `test/`: a round trip is a property of two roots, and a test of one X cannot bring its partner.

## 3. Harness support (step 0, then lead-owned)

- **Modes**: `fit-test --slow` = default rows + `slow-*.tsv` rows on `tree-slow-<sub>.sh` objects (built only then, like `tree-real-*` at fitlib.sh:37). `--real` = `real-*.tsv` rows on `tree-real-eca.sh` only. `slow-*` rows get `AOS_DECL_ALLOW="stop slow"`, `real-*` rows `cost`, others nothing. `proto9/test/run <home> --slow` passes it on; `test/run` never passes `--real`.
- **Owner helper**: one shared `proc/kernel/test/owner.sh`: prints K and id from `$AOS_OBJ`, exit 1 unless X is `K/kernel/procs/<id>`; first line after the guard. A second shared script stops X, waits, starts it, waits for the probe; its trap starts X again.
- **Disposable objects**: up to 4 per line in its `tree-slow-<sub>.sh`, under that line's own nested kernel, so one line's kernel restart cannot touch another's. Kinds: agent, plain proc trapping TERM, added proc with a hanging `ctl stop`, NK with two children, llm kernel, eca, eca kernel, attention with a small `butler_wait`.
- **"X as found" for stop tests**: X runs again with the same id, conf, ext, hook and timer lists (compared by read-only words before and after); pid and `started` may differ. fit-test re-probes the object after every slow row; not running = FAIL, later rows on it are not run.
- **Timing**: tolerance windows (kill 5 s: accept 4.5–8 s); over 1.5 s by the inst way with `timeout_ms`; never in default mode.
- **Real fixture**: `tree-real-eca.sh`: own kernel, two eca agents (a2a), eca kernel (`mem_peak`), model pinned to haiku with no flag to change it, own tmux server per run (`tmux -L fit-real-<pid>`, never his default server; my call). The config dir comes from the caller's environment and is written to no file or log. The trap ends tmux, eca, kernel.
- **Peer fixture**, inside the harness: second root, two fake-llm port agents, bare repo, short `wait`/`hold_max`/`tell_after`/`stuck_after`; asserts on files in both roots; torn down by `rec_pid`.

## 4. Budgets

| Run | Time | Cost |
|---|---|---|
| default fit-test | ≤5 min as now (a gated file passes in under 1 s) | 0 |
| default `test/run` | +~2 min (`peer-sync`) | 0 |
| `--slow` | ≤15 min whole; slow cell ≤15 s; long cells named in fit/README.md, ≤40 s each | 0 |
| `--real` | ≤10 min; FAIL at 40 calls (from `usage.jsonl`); prints calls and USD | haiku, expected under 1 USD (see w3-fable-2.md §8) |

`--slow` is run by each wave-3 lead per batch, by any lead whose line touches start/stop code in `proto9/lib`, and by the window before each install; `--real` by the line-7 lead and on request. Quota short: stop, tell him.

## 5. Stays as it is

- Prose only: image-gen (question 5, w3-fable-2.md §9); webchat send side; wca adapter; peer cross-machine paths, trust, push key, 30 min clock, died-mid-sync; the real small-model port wall (flaky to test on a model; my call); impl.md defaults; N rules.
- Existing harnesses keep their rules, no copy into `test/`: all of w3-summary §2.

## 6. Proof standards

- Gated test, word allowed: passes on its own object; fails on `folder`, `stopped` and the nearest other kind. Without the word: passes in under 1 s, X's pid unchanged.
- Slow cell: three passes in a row on a quiet machine; the lead reruns `test/run --slow` per batch.
- Real cell: asserts structure (a reply exists, same conversation id, a ledger line), never the model's text; two passes in a row; fails on the stub eca with `cost` allowed; a failure gets at most two reruns, then is listed.
- A rule our implementation fails: not bent, not committed, listed. What cannot be run here is not written.

## 7. New names

His word: `AOS_DECL_ALLOW` with words `stop`, `slow`, `cost`; the location of a throwaway Claude config dir if question 4a (a new folder under `~/`); `draw` if question 5c (questions 4a and 5c are in w3-fable-2.md §9).

Internal to proto9/test, by precedent, no word: `--slow`, `slow-*.tsv`, `real-*.tsv`, `tree-slow-<sub>.sh`, `tree-real-eca.sh`, harness `peer-sync`, scripts in `test/`, the tmux server name.
