Argon's stage-3 reply on unfix-1223: responses to Fable and Astra, and final positions A-M.

# reply-argon

## On Fable

- **Running kernel vs second codebase (intro, Q2):** Agree -- explains why `structure-impl.md:9-15` failed: it freed a second author while locking the sole kernel.
- **4-bin sort with "Not yet" (Q2 #5, Q4):** Changed my mind. Adding "Not yet" (one named constant, no spec "must") beats my 3-way filter and honors q164.
- **Closed verdict words, open decider (Q1 A5, Q5 #4):** Changed my mind. Closing verdicts per manager while opening the decider reconciles our A5 views.
- **Hook fail-open default (Q1 B10, Q5 #5):** Changed my mind. Flipping a shipped default breaks callers; coexist via per-hook `on_missing=allow|block` (default `allow`; quota hooks set `block`).
- **UTC days (A15) & `who = path`:** Disagree on A15 (coexist: keep UTC filenames and `day=UTC`, allow other named windows). On `who`, we both missed `spec/llm/kernel/main.md:114-116`: llm `from` is self-reported.
- **Trust starts at 0 & shared-uid honesty (Q3, Q5):** Changed my mind on starting at `0` (no self-adoption until granted); agree shared uid is audit-only until boxed.
- **Standing "don't fix" tick on every `decide` (Q4):** Disagree on "every": on formats or authority grants it is a false tick; offer only when open-with-default is viable.

## On Astra

- **`who = path` (`spec/llm/kernel/main.md:116`):** Agree, changed my mind: llm `from` is a self-reported accounting label, never proof of authority.
- **No recursive model calls under accounting lock (Q1 A17):** Agree -- essential guard for external deciders.
- **Per-manager action closure & UTC `day` compat (Q1 A5, A15):** Agree; lets old `limits.json` and new policies coexist cleanly.
- **Trust as scoped grant, atomic spend+commit, reset on fork, no self-earning (Q3):** Changed my mind on fork/earning -- trust is delegated authority, not a competence score.
- **CSV `trial.py:121` start gate & split compare/store/adopt (Q3, Q5 #4):** Agree; parallel calls book on finish and `trial.py:139` auto-keeps the first usable run.
- **Env-passed defaults file, no ancestor walk (Q2):** Changed my mind. Overlaying `shipped -> env file -> node -> call` uses `kernlib.py:253` and avoids upward scans across boxes.
- **Zero "open" tick on user asks (Q4):** Mostly agree (no bogus tick on format/authority forks), but keep it when a real tradeoff could stay open.

## Positions

- **A.** "aos fixes only what parts must agree on to talk or stay safe; every policy choice ships with one clear default any kernel, caller, or user can change without editing code." No substantive split across the three drafts -- only wording and secondary mechanisms (tick rule, tree lookup, trust lifecycle).
- **B.** Yes, that is the hole (`structure-impl.md:9-15` freed a second codebase, not the running kernel). Add: "Implementation choices belong in `impl.md` as named defaults, never spec 'must' rules; once a second policy is needed, a running kernel, caller, or user must be able to override or plug in another without editing code or `$AOS_HOME`."
- **C.** Verdict words are closed per manager interface (each manager declares executable actions: `refuse`, `warn`, `wait`, `ask`, `wrap_up`); readings, forecasts, predicates, and deciders are open. A decider may call a model or person outside the accounting lock with a timeout and fail mode. The plain table stays as the fast, deterministic shipped default.
- **D.** Keep today's `allow` default on existing hooks; add per-hook `on_missing=allow|block` and `on_error=block|allow` (quota hooks register `on_missing=block`). Flipping a shipped default silently IS a breaking fixing; keep old defaults stable, expose the choice, and let new templates opt into stricter modes explicitly.
- **E.** `day`: keep UTC (`day`/filenames) for compat, allow other named windows (`local_day`, `rolling_24h`, `run`). FIFO (`A1`) and 5 s kill (`B1`): relabel as impl defaults now, settable on second need. 300 s tool cut (`C1`): settable now (long builds vs short function agents already want two values). The "second value" brake works if "not yet" drops spec "must"; any real caller, kernel, blueprint, or trial may declare that need.
- **F.** Env pointing at a defaults file overlaid key-by-key (`shipped -> branch -> node -> call`, `kernlib.py:253`; no ancestor walk across boxes). Build later, once the starter set spawns multi-node trees needing branch defaults.
- **G.** The agent holds a scoped trust balance stored outside its write path (user node/keeper), priced by user/keeper rules on diff/risk (never the agent), starting at `0`. Fork resets to `0`; a self-adopted new version keeps remaining balance after atomic spend+commit; a bad change revokes to `0` and rolls back; silence stays pending (no auto-adopt). Under one Linux uid this is audit/convention only, enforced technically once boxed (`--ns`).
- **H.** Measure active interaction time (where fronts like `meweb` see it), per-item wall-clock minus AFK (stop batch-stamping), and answer method (tick vs typing). Estimate read (text + new terms), think (options), and answer (ticks vs typing) separately. Limit estimated attention seconds first (pre-delivery cap), charged to `--origin` (or asker), including forwarded mail/talk.
- **I.** Offer "leave open with default X" only when viable (never on formats or authority grants -- and if clearly openable, don't ask at all). Keep unasked choices visible via a short "Defaults chosen (not fixed)" block in each line's handoff/README plus `status` showing value and origin (`default`/`inherited`/`local`).
- **J.** `fixed-addr` Q3 (root spelling): **Not yet** -- keep full paths until a store is shared across machines; don't ask. Q4 (try first): **Open/execution order** -- both are cheap/reversible; run two scratch trees first (zero live risk), then move `api-local`; don't ask. Q5 (`srv` in `~/aos/mnt`): **Not yet / open with default** -- keep `~/aos/mnt` proc-only (`aos-srv ls` for roles), opt-in `p9ft` view if wanted; don't ask.
- **K.** (1) Process & `structure-impl.md` wording (S); (2) Duet's cost draft -> unified effect (S); (3) Limit spec: defaults, forecasts, unstoppable, deciders, fail-mode (S-M); (4) CSV trial `--decider` + simulated trust at 0 (M); (5) Attention per-item time & tickable standard (M). Duet (S) settles unified "effect" terms first; limit spec (S-M) defines the reading/decider contract so CSV (M) tests the real shape instead of throwaway JSON.
- **L.** One quick tick IS worth asking: **adopting the standing principle + process rule** (reversing prior `user.md`/`aos-teams` habit and dropping `fixed-addr` Q3-Q5 from his queue) cannot be left per-kernel because it governs how we write specs and what reaches him. Trust needs **no** ruling now to build because it opens at `0` (nothing self-adopts until his later grant, which is an authority decision).
- **M.** *Against:* Varying limits, scheduling, fail modes, and adoption rules across kernels splinters tests and debugging so callers cannot predict behavior. *Answer:* A strict tiny waist (formats, exit codes, safety floors), one working default, visible `status` origins, and the "second real user" brake keep behavior predictable by default without blocking real differences.
