This file is opus's implementation plan for decl-all wave 3, refined from fable's design (w3-fable.md) and revised after Argon's review (w3-review.md); nothing is built until he answers §6 (w3-plan-2.md).

# decl-wave2-1221 / w3-plan

← [w3-fable](w3-fable.md)｜[w3-review](w3-review.md)｜[plan](plan.md)｜[review](review.md)

Parts: [w3-plan.md](w3-plan.md) (sections 1–2) ｜ [w3-plan-2.md](w3-plan-2.md) (sections 3–7)

Nothing was run. `S=proto9/spec`, `T=proto9/test`, `L=proto9/lib`. Wave 2 rules carry over (plan.md §3–§5).

## 1. Fable's requests, answered

| Request | Answer |
|---|---|
| Does a require get the caller's environment? | **Yes, both ways.** `aos` passes `os.environ` (`L/base/cmd/aos:152`, aoschecker.py:38); the checker uses `dict(os.environ, AOS_OBJ=…, AOS_SPEC=…)` + file `envs` (decl-check:124-127, decl.md:88-93); `aos-inst` starts from `os.environ` (aos-inst:65). Sub-checks inherit it. |
| A new `AOS_DECL_*` name? | The spec freezes nothing: decl.md:95-100 lists the two names **the checker sets**. "frozen" is the decl-all review's word (20/decl-all-1220/review.md:25) for `AOS_DECL_AT`. A caller-set gate needs no checker edit. Both `AOS_DECL_` names were his picks (decl-require-1220/README.md:37-38): his name. |
| Can a plain `--test` show a skip? | **No.** On exit 0 the checker prints only `ok … exit 0 …ms` (decl-check:157-159), as the spec says (`S/base/cmd/decl.md:33`: reason only on `fail`). Gated tests pass silently unless the checker changes (question 2b, w3-plan-2.md §6). |
| What may a test do to X? | Anything (decl.md:125), only with `--test` (:126; his ruling 2 "明下才跑"). writing-decl.md:57 "as found, within 10 s" both change (§2.6). |
| Wave-2 notes | None yet. Wave 3 starts after the last wave-2 hand-in; the lead reads all twelve notes. |
| Stub `claude` | Answers nothing: exits 1 (tree-eca.sh:7). None of the 21 real rules moves. |
| Peer spec | `S/other/peer`, X a hand-built `N/peer` (tree-proc-peer.sh:2): round trip needs two roots → harness `T/base/peer-sync.sh` beside `peer-link.sh`. |
| `butler_wait` | Per object, the attention agent's `conf.json`, default 600 (`L/agent/attention/attention_fwd.py:21-27`). |
| ns/kernel.md:48-53 | No ns harness stops/starts; needs the kernel's shared lists changed → harness `ns-proc` (`T/ns/proc.sh`, now being edited by another line). |

## 2. Step 0 (one sonnet, alone; opus lead reviews)

1. `T/fit/fitlib.sh`: `fit` skips `tree-slow-*` and `tree-real-*` (fitlib.sh:37 sources `tree-real-*` in `fit --real` today; a real eca there would be an unlisted fitting pair). `fit-test --slow` builds core + `tree-slow-*`; `--real` builds core + `tree-real-*`; neither builds `tree-test-*`.
2. `T/fit/fit-test.sh`:
   - Modes: default = `tests-*.tsv` as now; `--slow` = only `slow-*.tsv`; `--real` = only `real-*.tsv`. `--spec` limits every table.
   - Gate per row by table class: default none, slow `stop slow`, real `stop slow cost`; set on the command only, never exported. Dedupe key (spec, object, class).
   - **Canary** first in every mode: a spec folder inside `T/fit/` (not `S`) with one gated require per word that exits 1 after the guard: with each word set it must not fit, with none it must fit.
   - After each slow/real cell: `aos-decl-check X --spec Y` (read-only) must fit, then the "as found" lists compare (id, conf, ext, hook, timer lists; pid and `started` may differ); else FAIL and that object's later rows are skipped.
   - Static: the variable's name appears in `S/**/test/` only inside the guard script.
   - `--real`: calls counted after each cell (`usage.jsonl` plus the screen-turn source of w3-plan-2.md §3 line 7a), abort at 40 per run; print calls and USD.
3. `T/run`: `--slow` runs default fit-test, then `fit-test --slow`, and passes `--slow` to `peer-sync`; `--real` never.
4. `S/proc/kernel/test/`: owner helper (prints K and id from `$AOS_OBJ`; exit 1 unless `K/kernel/procs/<id>`); restart helper: stop, wait, start, wait for the probe, with its own deadline 3 s inside the require's `timeout_ms` (the checker kills the group ~1 s after: declrun.py:57-62, aos-inst:96-99); its trap starts X **detached** (`setsid … &`, decl-detail.md:81).
5. Guard script there: `<guard> <word>…` exits 0 when a word is absent, else returns.
6. `S/spec/writing-decl.md` "Tests in test": (a) a test that stops X, takes over 10 s or spends a model turn runs the probe, then the guard; (b) it may take up to the cell limit in fit/README.md, inst way with `timeout_ms`; (c) "as found" after a stop as in item 2. English only (AGENTS.md:21: no Chinese pages).
7. Pilot: `S/agent/timer/test/` restart test (kept / missed / skip), `T/fit/tree-slow-pilot.sh` (one agent under its own nested kernel), `T/fit/slow-pilot.tsv`. Proves gate, helpers, re-probe, and that a restarted X outlives the cell.
8. `T/fit/README.md`: modes, tables, gate, canary, budgets, long cells by name.

After step 0, only the lead edits items 1–3, 5, 8, `T/README.md`.
