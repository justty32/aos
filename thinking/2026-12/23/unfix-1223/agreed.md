What fable, astra and argon agree on after stages 2 and 3 of unfix-1223, with the change list, what we chose without asking him, and what still differs; merged by the host, not yet his ruling.

# Agreed

← [README](README.md)｜[forks](forks.md)｜sources: draft-*.md, reply-*.md｜ids like A4: [facts](pack.md)

Paths are under `proto9/` unless noted. Files were read, nothing was run.

## The principle

The host's merge of three wordings (each reply, A). All three say they mean the same.

> aos fixes how parts talk, what an answer means, and what it has promised. Whether, when, in what order and how much are choices: each ships with one working default that whoever bears the result (a kernel, a caller, the user) can change without editing code, and can see. A second way is built when someone really needs it; until then the first is a named default, never a "must".

- **The test (astra's, taken by fable):** if two parties choose differently, does one misread the other or lose something it was promised? Then fix it. If they only get different trade-offs, leave it open.
- **A default or a fixing? Try it:** without touching code, choose another value, repeat the call, see the other behaviour, and see that it is not the shipped one.
- **Where the hole was.** `spec/spec/structure-impl.md:9-15` already sends policy out of the spec into the implementation file. That freed the author of another implementation, not the kernel, caller or user of the one we run. So "the implementation decides" became "our source code decides".
- **When choosers differ:** a call must satisfy every owner's conditions; nobody loosens another's cap. For mere preferences the nearest setting wins.
- **The window's reading is half of it.** §756 「這太自由了」 and §164 「以後再說」 ask for firm formats and no early knobs. He did not ask for 121 settings.

## The worst five

Host's ranking from the three draft lists.

1. Limits know only a closed list of readings and three actions, in two managers' code (A4, A5, C6). Money, trust, his time and success cannot be written in.
2. The limit rules allow measured numbers only: no forecast, no program asked (A17, A18).
3. A failed request stays and is sent along with the next one (C3). An agent called as a function needs a clean failure.
4. Every tool is cut at 300 s, "this cannot be changed" (C1), though a tool that calls an agent can take longer.
5. A blocking hook whose program is gone lets the action through, with no choice (B10): a limit made with a hook ends silently.

Next: defaults do not flow down a tree except by env (D); FIFO is written into a spec main page (A1); unknown token use counts as 0 (A16).

**Fine as they are:** exit 5; a broken limit table blocks what it covers; UTC `day` (other windows get other names); the `never` consent gate; the boxes; the one-shot `llm` reply; the three `srv` names, which he approves himself. "who = path" is not a general fact: the llm ledger's `from` is self-reported (`spec/llm/kernel/main.md:114-116`), a label and never proof.

## Limits, trust, his time

- **One shape: a reading, a rule, a decider.** The plain table stays the shipped decider: no model, same input, same outcome. Program readings, forecasts and another decider enter only where a rule names them. A decider may ask a model or a person, outside the lock and with a time limit. Cost and effect are not two kinds.
- **One arithmetic does not fit all.** Success needs passes, attempts, cases and a judge. Trust refills by his act, not by the clock. "Which version wins" compares candidates.
- **Trust.** The agent holds a balance; a keeper at the user's node stores and prices it, never the agent. It starts at 0, so nothing changes until he grants. Spending and adopting happen together. A new version keeps the remainder, a fork starts at 0. His silence leaves the old version running. Success earns nothing. A bad change is rolled back, no refund.
- **Honest limit:** all agents share one Linux account and attention does not check who calls (`spec/agent/attention/main-user.md:9`). Trust today counts and asks; it does not prevent.
- **His time.** Measure per item: shown to answered, and how he answered. Estimate reading, thinking and answering, and say it is an estimate. First limit: estimated seconds, before delivery, charged to whoever asked first, forwarded items included.

## How we work

Every open point goes into one bin, before any option is written (fable's text, taken by argon; astra took the "not yet" bin):

> (1) Format or promise: parts must agree; fix it. (2) Open: build the mechanism; name the default, the chooser, how to see what is in force, and the test that another value works. (3) Not yet: nobody needs a second value; one named constant, no "must". (4) For him: one sentence on why 1 to 3 fail. Only bin 4 reaches him. "Configurable" without default, chooser and test is no answer.

- Goes into `wf/workflows/dispatch/aos-teams/08`, `09`, the briefs to designers (replacing "options and your recommendation"), and one line of `wf/workflows/common/user.md` (nearly full: swap, not add).
- Agreeing on a default does not make it mandatory. "Kernels may differ" is not a defect.
- A question to him: why it cannot stay open, unfamiliar words explained, tickable options, one consequence each. "Leave it open" is offered only where it is truly possible.
- So that not asking is not hiding: each line's README lists what was chosen unasked (point, default, who can change it, where).

## Change list

S under half a day, M a day or two, L longer. None is started.

| # | What | Size | Unblocks |
|---|---|---|---|
| 1 | The bins above into aos-teams/08, 09, user.md; one sentence in `spec/spec/structure-impl.md`: a choice left to us names who may change it without editing code, the default, where it is seen, or says "not settable yet" | S | stops new cases |
| 2 | Words only. `spec/impl/std/limit/{main,ways}.md`: today's rules are the table's defaults; forecasts, unstoppable costs and cap reached each described as a kernel's choice, saying what is not built yet. FIFO: a default. Follow-up (i) | S | 5, 6 |
| 3 | Duet's draft drops the cost/effect split, keeps its six facts. (iv) | S | shared words |
| 4 | CSV trial: `--decider <program>`, today's rule as the shipped one; simulated trust, balance 0. (ii), (v) | M | proves the shape |
| 5 | Attention: per-item time, how answered, estimated seconds; question rules in `standard.json` and `standard.md`. (iii) | M | his time as a cost |
| 6 | Limits: new optional keys (absent = today), program readings, a named decider; one engine for the managers, written from what 4 showed. (i) | L | any cost |
| 7 | 300 s settable per agent; clean failure on request; a choice per hook for a missing program (default as today) | S each | agents as functions |
| 8 | Real trust keeper, from 4. (ii) | M | self-adoption |
| 9 | Starter set, with branch defaults down a tree; then the loose-text network. (v) | M, L | the direction |

**Not to touch:** the value of any shipped default; old `limits.json` meaning; exit codes; the ledger; the `never` gate; existing hook registrations; the live tree. No mass conversion of constants.

## Still different, for the builder to settle

- Verdict words: one closed set (fable: pass, wait, refuse, warn) or a closed set per manager (astra, argon). Step 4 shows which.
- Does the limit spec define the decider before the CSV trial (argon), or after one real use (fable, astra)? The list follows the two.
- The 5 s kill grace: call it a default now (fable, argon), or leave it, since other specs rely on it (astra).
- After a bad change: ask again as usual (fable), suspend (astra), or balance to 0 (argon). Can be a setting of his keeper.
- The place of 2 and 3 in the order.
