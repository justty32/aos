This file is part 2 of w3-plan.md: sections 3–7 of the wave 3 plan (lines, budgets and proof, what stays, questions for him, where fable's design was wrong).

← [w3-plan.md](w3-plan.md)

## 3. Lines

As plan.md §3 (one sonnet, ≤60 turns, ownership, never-edit list + step 0's files); tables `slow-<sub>.tsv`/`real-<sub>.tsv`, builders `tree-slow-<sub>.sh` (≤4 objects under the line's own nested kernel).

| # | Line | Folders | Objects | Slow budget |
|---|---|---|---|---|
| 1 | kernel-stop | `S/proc/kernel` restart pages, registry off (own NK; trap restores `conf.json`, starts children), kill timing, `--log` trim, rename, as-kernel (~20) | NK with two children, proc trapping TERM, added proc with hanging `ctl stop` | ~90 s + two 11 s long cells |
| 2 | proc-stop | `S/proc`, `S/proc/hook`, `S/base/ext` generic kept-across-restart (~9); ns/kernel.md:48-53 in `T/ns/proc.sh` | agent, holder that can fire | ~45 s |
| 3 | agent-stop | `S/agent/main` restart pages, `agent/mail` spool, park, timeout, tokens, 1 MiB / 2000-entry limits (~22) | 2 fake-llm agents, 1 with a full mailbox | ~95 s |
| 4 | ext-llm | `S/agent/compact`, goal, image (not image-gen), tools-call, aos-mcp (~6); `S/llm/kernel` stop, hold, as-llm (8); `S/agent/attention` butler (`butler_wait` 2 s, ~6); `S/webchat` limits (~5) | agent with those ext, llm kernel, attention agent + butler, page-less W | ~90 s |
| 5 | eca-stub | `S/agent/eca` stop, `open --wait`, timeout; `eca/kernel`; `eca-a2a`; `eca/claude` session and compact, all on the stub; leftovers the wave-2 notes name | eca, eca kernel | ~60 s + ~85 s long |
| 6 | peer | `T/base/peer-sync.sh`: second root, two fake-llm port agents, bare repo, short `wait`/`hold_max`/`tell_after`/`stuck_after` (peer impl.md:53-56); git as peer-link.sh:11-12; trap `aos-shutdown`s both roots (~17). Lead adds the `T/run` row and `T/README.md` row | in the harness | ~110 s default; 501 letters, `hold_max` with `--slow` |
| 7a | real-offscreen | `S/agent/eca`, `eca/claude` real `-p` turns: reply, same conversation, `--fresh`, ledger, events, guard, `/usage`, compact, session, `mem_peak` (`measured: false` accepted, ecakledger.py:22) | `tree-real-eca.sh`: own kernel, eca, eca kernel, haiku pinned | ≤6 min, ≤25 calls |
| 7b | real-screen | `S/agent/eca/eca-a2a` real: a2a, join turn, interrupt, hook events; screen turns counted (`usage.jsonl` misses them: ecallmscreen.py:38-39); 7b's first step picks a verified counter | second eca on the same builder | ≤6 min, ≤15 calls |

Real fixture rules: refuses to build when `CLAUDE_CONFIG_DIR` is unset or `$HOME/.claude` (unless 4b); passes it by `kernel exec --env`; ecas run with `--cwd` = the folder trusted once (question 4), else the screen waits on Claude Code's trust question (ecallmscreen.py:40-42); trap: `aos-shutdown`, then `tmux -L aos-eca-<sha1(root)[:10]> kill-server` per eca (ecascreen.py:12). Before 7a writes real tests, it runs the whole `agent/eca*` `test/` on the real eca with `cost` unset: a test that fails or adds a call gets a stub-only guard ("X's CLI answers `--version` → `exit 0`").

Order (two at once at most): **0 → 1+2 → 3+4 → 5+6 → 7a → 7b**, 7 only after question 4. Line 2 also waits for the `ns/proc.sh` hand-in. A failing rule is listed, not fixed in `L`. Notes as in wave 2, plus cell times, calls, USD.

## 4. Budgets and proof

| Run | Time | Cost |
|---|---|---|
| default fit-test | ≤5 min as wave 2 left it; a gated file < 1 s | 0 |
| default `test/run` | +~2 min (`peer-sync`), or 0 if 3b | 0 |
| `fit-test --slow` | ≤10 min; a slow cell ≤15 s; long cells ≤40 s, named | 0 |
| `fit-test --real` | ≤12 min | ≤40 haiku calls a run, < 0.5 USD |

Proof:
- Gated test: with its words, passes on its object and fails on `folder`, `stopped`, nearest other kind; without them, passes in < 1 s, X's pid unchanged. The lead checks each file's guard names the right words.
- Slow cell: three passes in a row; timing cells proved when the batch's other line is not testing.
- Real cell: structure only, never the model's text; two passes; fails on the stub eca with `cost` set; ≤2 reruns, then listed. Quota short: stop, tell him.
- `peer-sync`: two clean runs; `pgrep` before/after.
- Lead per batch: plan.md §5 plus `test/run --slow`. The window runs `--slow` before each install (lead adds that line to the install steps in `wf/`).

## 5. Stays as it is

As fable §5 (prose list; existing harnesses keep their rules); ns/kernel.md:48-53 joins `ns-proc`.

## 6. Questions for him (one box each)

1. **Build wave 3, how much?** a. All, line 7 last (recommended): ~110 more rules checked. b. Lines 0–6 now, real CLI later: no account question now; eca rounds stay unchecked. c. Lines 0–4: peer `sync` stays untested.
2. **The gate on `--test`** (the checker already passes the caller's environment; writing-decl changes three sentences, incl. "within 10 s").
   - a. A caller variable holding words `stop slow cost` (recommended): `--test` never restarts X or spends tokens unless asked; **a plain `--test` passes gated tests silently**, so a pass alone says nothing about restarts; the harness proves them. Name: `AOS_DECL_ALLOW` (beside your `AOS_DECL_CHECKER`/`BUSY`, though those the checker sets) or `AOS_TEST_ALLOW`. `scratch` clears `AOS_*`, so it never leaks in.
   - b. As a, and the report shows a passing require's reason with `-v` (`S/base/cmd/decl.md:33` and the checker change; a skip then reads `skip: needs stop`).
   - c. No gate, the harness picks rows: no name; `--test` on a running agent restarts it and calls its model.
   - d. These rules as scripts in `proto9/test`, not `test/`: no name, writing-decl unchanged; ~110 rules stay prose on the spec side.
3. **Default run length.** a. Default fit-test as now, `peer-sync`'s fast part by default (+~2 min every `test/run`), `--slow` per batch and before install (recommended). b. As a, but all of `peer-sync` under `--slow`: default unchanged; peer `sync` unchecked between batches. c. Everything by default: ~+10 min every line; timing cells flaky when two lines test at once. d. As a, waits over 10 s stay prose: ~6 rules unchecked.
4. **Claude account and trusted folder for real runs at work** (home: `~/.claude-alt` already allowed for eca). Any choice needs one folder trusted once by hand for screen tests.
   - a. A throwaway config dir he logs into once (recommended): his settings, hooks, transcripts stay out. user.md:41 forbids new folders under `~/` without asking: he names it (e.g. `~/.claude-test`; `~/.config/…` is still under `~/`). Not `~/aos/scratch` (cleared when idle).
   - b. His own `~/.claude`: no setup; his hooks shape results, the session test deletes a transcript there, `/usage` reads his quota.
   - c. Real cells only at home: nothing at work; never run there.
5. **Images out** (~5 rules). a. Prose until `openai-image-gen` exists (recommended). b. Build `openai-image-gen` as its own line, tested on a local HTTP stub. c. A `draw` word in fake-llm (installed code, a new name).

His names: the gate variable and words, the config dir and trusted folder (4), `draw` (5c). The rest is internal to `T`.

## 7. Where fable's design was wrong or thin

Line 6 beside any batch (three at once); real rows need `stop slow cost`; writing-decl needs three sentences; `fit --real` would cross a real eca; `agent/eca/claude` had two owners; nothing proved the gate opens; peer spec is `S/other/peer`; ns/kernel.md:48-53 fits `ns-proc`. From Argon (w3-review.md): restart trap has ~1 s, the tmux name, trust folder, config-dir guard, screen turns uncounted.
