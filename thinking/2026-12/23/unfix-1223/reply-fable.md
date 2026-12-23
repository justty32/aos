Fable's stage-3 reply on unfix-1223: answers to astra's and argon's drafts point by point, then final positions A to M.

# reply-fable

Checked this round: `spec/llm/kernel/queue.md:62-68`, `spec/agent/attention/main-user.md:9`, csv-trial `trial.py:121-151`. Nothing run.

## To astra

- Test "a meaning or a promise someone relies on": changed my mind, yours is better. My "format" could not place the `never` gate or the broken table. Guard: a promise counts only if the page states it to the caller and a caller can test it.
- "who = path is false for llm": right, I was wrong. `--from` is self-reported (`spec/llm/kernel/main.md:116`); attention demands an absolute root. A label for accounting, never proof.
- Exit 5 after `drop` of a sent call: right. `queue.md:66-67`: the upstream may have counted it, and the ledger writes `in`, `out` null. So 5 means "stopped by a decision", not "nothing was spent".
- Broken table, "keep the last valid table and report its age": agree, a second safe way; my "only one direction" was too strong.
- No model call under the accounting lock: agree.
- Trust as a grant; spend and version committed together; no copy on fork; no earning by success: agree. Your "class of changes" and my single balance live together: the price table prices by class, default class "any".
- `trial.py` keeps the first usable run unasked; `:121` is a start gate, not a total: both true.
- No standing tick: you moved me, see I.

## To argon

- Open verdict list (`ask_user`, `wrap_up`): disagree. A caller must know what an exit means. Asking is what a decider does before it answers; wrapping up is a warn the caller is told. See C.
- Hook default closed: agree on a choice per hook, disagree on the default. See D.
- Broken table "row isolation": disagree. Nobody can tell which calls a broken row covered; skipping it drops a cap silently (`limit/main.md:84`). Astra's last-valid table is the safe alternative.
- Trust ledger "writable only via user calls… no self-mint": not true today. `main-user.md:9`: "attention does not check who calls them"; any agent with a shell can call `me` or edit the file.
- Open the three `ROLES`: no. He closed that list himself (fixed-addr fork 1: he approves each name).
- Order plug and tree overlay now: against your own q164. Relabel now, build at the second real use.
- Trust starting at 2: fine as a trial flag; shipped it must be 0, or we granted ourselves his trust.
- Limit spec, engine and hooks as one M: the relabel is S; one engine over three managers is L (astra's 6). Split them.
- Typed reading record; strictest cap wins, nearest scope wins for preferences; "never call 'kernels differ' a defect": agree.

## Positions

**A.** "aos fixes only how parts talk and what an answer means; whether, when and how much each get a working default that whoever bears the result may change." On the principle the three differ in words. In substance only on when to build: argon builds general plugs early, astra and I at the second real use.

**B.** Yes. The page sorts text between spec and impl.md, then asks nothing of impl.md. Add: "A choice left to the implementation is not finished until impl.md says who may choose otherwise without editing code (kernel, caller, user), the shipped default, and where it is set; or says 'not settable yet'." Second hole: nothing checks main pages, so numbers went in anyway (`llm/kernel/main.md:130`, `proc/kernel/main.md:78`).

**C.** Verdict words closed: pass, wait, refuse, warn; each manager says which it supports (already so, `llmklimit.py:13`). One gap: a warn must reach the caller; today only the log. A decider may ask a model or a person: outside the lock, with a time limit, its own spend accounted; missing or late means refuse. The plain table stays: no model, measured and known numbers, same input same outcome. Forecasts and program readings enter only through rows that name them.

**D.** Existing registrations never change meaning. `hook add` takes the choice; unstated stays "let through", because hooks also guard mail and tools, where a lost file must not stop a kernel; `hook ls` shows the mode. A decider named by a limit row refuses when missing: closed where money is at stake, and no shipped default changed.

**E.** UTC day: leave (ledger file names); other windows get other names. FIFO: relabel, out of the spec main page; no plug yet. 5 s kill: relabel; code already holds a second value (20 s for a sub-kernel, `kernlib.py:23`). 300 s: settable now, and delete "this cannot be changed"; a tool that calls an agent is the second user. The brake is right: "not yet" ends in a named default with no "must", so the old habit has nowhere to write. Who may say a second value is wanted: he, in any words; a caller or kernel owner in a real run (the trial, Duet); a designer naming a concrete user. Never "someone might". Nobody asks him.

**F.** Astra's form: a defaults file named in exec env; overlay shipped, branch, node, call; no search upward. Later: the starter set is the first user.

**G.** The agent holds a balance under its root; the keeper at his node keeps the book and prices by a table he owns. Starts at 0. It survives the agent's own adopted versions; a fork starts at 0. A change proved bad: restore, no refund, shown to him with the next request. Silence: the change stays pending, the old version runs, time grants nothing. Honest claim today: it counts and asks; it does not prevent.

**H.** Measured: shown to answered per item while he is present, and how he answered (tick, recommended, typed). Estimated: reading from chars and unfamiliar terms, thinking from the number of options, answering from the method; the remainder is not measured thought (astra). Limited first: estimated seconds per asker per day, known before the item is taken. Charged: the origin asker, forwarded work included (unjudged today, sheet C).

**I.** Changed my mind: no standing tick. Under the bin rule a question that could be left open never reaches him, so the tick is dead weight or an excuse. Each question instead carries one line, "cannot be left open because…". Against hiding: each line's README lists what was decided unasked (point, default, chooser, how to change); the window's report gives the count.

**J.** Q3: a format, ours: full path now; a short spelling is "not yet", and only then a new name for him. Q4: no fork: run the scratch trial (needs no authority); the live move waits until he has a reason to move `api-local`. Q5: open with a default: his view, default as today (procs only, `aos-srv ls`), built when he says he misses it. None needs his answer; tell him in three lines.

**K.** 1 process wording and B's sentence (S). 2 Duet letter (S): cheapest, and Duet sets words others copy. 3 limit spec relabel only, with the 300 s sentence and FIFO (S). 4 CSV decider and simulated trust (M). 5 the limit spec's new keys and one engine (L), written from what 4 showed. The decider goes before new spec text: specifying its interface before one use would be the same fault.

**L.** Zero now. The standing rule comes from his own words, is reversible wording in `wf/`, and he reads it on the Chinese page. Trust: shipped at 0, so no door opens until he grants; that is his act later, not a ruling now. Later: the word he types to grant trust is a new name he sees.

**M.** Against: agents cannot ask around; "it depends on the kernel" makes every caller less sure, and one implementation with one user will carry seams nobody uses, each one more to test. Answer: a caller is sure when it is told (status, check, a refusal naming its rule), not when all kernels are alike; the brake builds a seam only at a second real use.
