Fable's independent first draft (stage 2) on not fixing policy in aos: the ten worst fixings, a rule, effects including trust, our process, and the change list.

# draft-fable

Read: pack, sheets, ~20 files by excerpt. [U]: Duet's report, queue and hook code. Nothing run.

Where I disagree:
- Pack §2: "the implementation decides" became "the code decides"; his chooser is a running kernel, not the author of a new one.
- The window's reading is half: he also said 「這太自由了」 (§756). He is angry at being asked to pick one policy for all; he wants no 121 knobs.

## Q1 Inventory

Each: fixed; free; chooser.
1. A4, C6, C29: readings closed in code; any reading a program supplies (`ways.md:35`, unread); the row's writer.
2. A5, A17, A18: verdicts only from measured numbers; forecast or decider per row; kernel.
3. A16: unknown usage counts as 0; per row; kernel.
4. B10, B11: which way a hook fails; per hook; its registrant.
5. C1: tools cut at 300 s, "cannot be changed" (`spec/agent/impl.md:43`); per call; caller.
6. C3, A9, C2: a call has no deadline or round cap, a failed round leaks into the next; per call; caller.
7. Sheet D: a kernel's default stops at its own node; reaching the subtree; nearest kernel above.
8. A1, C5: FIFO, a spec rule (`spec/llm/kernel/main.md:130`) against `structure-impl.md:15`; kernel, user.
9. CSV `table.py:142-161`, C18: "better" and "progress" are code; a decider; the caller.
10. C7, D2, D14-D16: choices only in prose or an install flag; settings; installer, user.

The test: a format is what both sides of a call must hold to understand each other. A policy is what one side could change with every call still understood: who gets what, when, or whether.

- Exit 5: format, fine; add a machine-readable `resets`.
- Broken table blocks all: fine; a broken file cannot say what it wants.
- Uncallable hook passes: policy, harmful (Duet's deleted hook); per hook, default as today.
- No model when judging: right for the table, wrong as a rule on all judging (`ways.md:61`).
- Closed `then`: the verdict words are format; that only the table may produce them is policy.
- UTC days: format (ledger file names).
- FIFO: fine as a default, wrong as a spec rule.
- who = path: format; one identity joins ledger, mailbox, limits.

Also fine: A11, A27, A28, A23, B6, B22, C27, D22.

## Q2 The principle

1. aos fixes only what two parts must share to understand each other: calls, what answers mean, formats, names.
2. Whether, when, in what order and how much are choices: aos builds the place to choose and ships one named default.
3. Whoever bears the effect chooses: a kernel for what passes through it, a caller for its own call, the user for his time and trust; when they differ, the call must pass each.
4. Any choice in force can be read from the running tree, with its origin.
5. A thing becomes choosable when someone wants a second value; until then it is one named constant, and no page says "must" about it.

"Policy in settings" is right; "in the implementation" is what failed. "Never the choice" is too strong: a spec must fix the verdict words and what happens when a choice cannot be read. Unix fixed bytes, exit 0, uncatchable SIGKILL; for policy, one scheduler plus `nice`, umask, rlimit: few knobs, inherited, tightened not loosened.

Expressed: a file laid key by key over the shipped one (as `standard.json`), or a flag on the call. Seen: `status` lists key, value, origin. Inherited: defaults by lookup (own folder, a folder named in env, shipped); limits need none: a call passes every manager above it (`ways.md:72`).

Against "nothing dependable": sentence 5; one mechanism for all domains; defaults work untouched; a refusal names its rule.

Runnable test: without editing code or spec, set another value by file or flag, repeat the call, see the other behaviour, and `status` shows it as not shipped: a default.

## Q3 Effects, trust included

One shape holds: a reading (a named number and who says so: manager, program, caller's claim), a row (reading, who, window, max, then), a decider (the table, or a program the row names). Success: a checker's `fails`. His time: seconds, estimated before (chars at his rate), measured after.

It breaks three times:
- Trust refills by his act, not the clock: `per: total`, `max` raised only by him.
- "Which version wins" chooses among candidates: the general shape is readings, decider, verdict; the table is one decider.
- Reading and thinking look alike from outside: measure the sum while he is present, estimate the split.

Missing: Q1 rows 1 to 3; three copies of the tables; attention stamps a batch at once and omits how he answered.

Pricing: never the agent; a price file he owns, applied by the manager to facts it measures (what changed, its `spec/claim/risk.md` level); `never` stays a gate. Minting: agents share one Linux account, so a shell can forge the balance; rule and ledger now, a namespace later. Trust binds only where adopting is a call the agent cannot skip.

Smallest proof, CSV trial: `--decider <program>` reads both summaries, prints keep, drop or ask; default: today's rule. `trust.json`, max 0; a kept change costs a price from a table over the `worker.toml` diff; over max, one item in his format; his answer raises max.

## Q4 Our process

The flow has two exits: a plain answer or a fork for him. Sheet E: "the real forks… a recommendation each"; forks.md lists freedom as a drawback; `decide` needs a `recommend`. This request's RULES paragraph is the third exit; keep it.

For briefs and aos-teams/08:20:
> Sort every open point into one bin. (1) Format: parts must agree; fix it. (2) Open: build the mechanism; name the default, the chooser, the call that shows what is in force, the test that another value works. (3) Not yet: nobody needs a second value; one named constant, say where. (4) Fork for him: one sentence on why 1 to 3 fail. Only bin 4 reaches him. "Configurable" without default, chooser and test is no answer.

forks.md header: "Each fork says 'cannot be left open because…'; the host drops one that does not."

user.md:21 (the file is full: swap, not add): 「能不訂死的自己定、說預設是什麼；只問留不開的，並寫為什麼。」

To him: every `decide` gets a last tick 「不訂死，預設照推薦」, a key in his `standard.json`.

Must not: ask him "which default"; open formats; add a knob nobody asked for; ship a default other than our recommendation.

## Q5 Changes

1. Process wording above. S. Stops new cases.
2. `spec/spec/structure-impl.md`: a "must" carries no number, order or fail direction unless parts need it; FIFO, kill 5 s, tool 300 s become impl defaults. S.
3. CSV trial: decider plug, trust. S to M. Proves (ii).
4. (i) `spec/impl/std/limit/main.md:63,69`, `ways.md:61`: rules become the table's defaults. Optional row keys, absent means today: the number judged (measured, known, forecast), what unknown counts as, a `then` naming a decider (missing: refuse). Cap reached: refuse, warn, ask are rows. Unstoppable: legal; the row acts on the next call and states overshoot. Spec M, code M to L (one judge in `lib/base/aos_limit.py`). Unblocks ii to iv.
5. Hook `add` gains the fail choice (`spec/proc/hook/main.md:94`). S.
6. (iii) `spec/agent/attention/standard.md` and code: stamp per item; record how answered; readings for estimated and measured seconds; question rules (length, gloss for unfamiliar terms, ticks) as standard keys. M.
7. (ii) in proto9: trust as a reading at his node, after 3. M.
8. (iv) Duet: drop the cost/effect kind; its other five facts declare a reading. S.
9. As the starter set needs: tool time, call deadline, clean failure. S each.
10. Defaults down a tree, origin in `status`. M.

Order (v) stands: trial, starter set, network.

Not to touch: shipped defaults' values; old `limits.json` meaning; exit codes; broken table; `never` gate; the trial's cases and checker; live tree; files other lines edit.

Needs him: nothing. Trust opens at 0, so nothing changes until he grants; prices and the open tick are his files; flag names follow precedent. He is told, not asked.
