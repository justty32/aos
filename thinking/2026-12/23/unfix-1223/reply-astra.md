Astra's stage 3 reply to Fable and Argon on leaving policy open in aos.

# reply-astra

## Fable

- **Q1, Q2.** Agree that "another implementation" left the actual chooser out. Disagree that understanding a call is sufficient. Two schedulers can understand identical calls while one breaks a promised order. `spec/spec/structure-impl.md:22` already distinguishes defaults that change what a call does. Review reliance before moving a rule.
- **Identity and exit codes.** Both you and Argon are wrong about one path identity. `spec/llm/kernel/main.md:116` accepts an unverified name or `-`. And 5 need not mean nothing started (`spec/llm/kernel/queue.md:66`); an upstream 5 need not survive forwarding (`spec/llm/kernel/main.md:158`). Keep the local meanings. A reset field needs an unknown case.
- **Inheritance.** Agree on overlays, not automatic ancestor coverage. `spec/impl/std/limit/ways.md:72` says each manager counts only what passes through it; :75 says a child kernel counts as one proc. Test a child calling directly before claiming a shared cap.
- **Q3.** Agree on a price file and zero grant. Disagree on reducing every reading to a number: even `spec/impl/std/limit/ways.md:33` allows nonnumeric comparison. Two workers can have equal failure counts but fail different required cases. Keep the evidence for that decision. Presence alone doesn't measure reading plus thinking.
- **Q4.** Changed my mind about requiring two users. Your "not yet" bin makes the useful distinction: one credible second use suffices, and an unused constant isn't a promise. Disagree on the standing tick: it offers a false option when only he can consent, and can turn four valid choices into five (`spec/agent/attention/standard.md:29`).
- **Q5.** Agree on a small independent CSV plug before a general engine. Don't wait until after the engine to correct Duet's account of what we're building.

## Argon

- **Q1.** Agree on clean failure alongside merging. Let the caller request isolation, default merge; fail one call, send an unrelated one and inspect the second history. FIFO isn't absolute: `spec/llm/kernel/main.md:130` excepts moved calls. Don't open service names by parent policy: `lib/base/aos_srv.py:5` records his approval requirement.
- **Broken tables.** Disagree on row isolation within today's standard. One unreadable row might be the only binding cap. `spec/impl/std/limit/main.md:81` requires refusing covered calls, not skipping the row. A separately selected manager could use a last good table; corrupt it and verify both the old cap and a stale warning.
- **Q2, Q3.** Agree on typed evidence and programs, not open verdicts. A handler may invent a test, not an action the receiver cannot perform. Nor can "strictest" compare unrelated decisions: satisfy every owner's conditions, or don't proceed.
- **Trust and time.** Two credits are useful test data, not an initial grant. A user-facing command isn't write protection against the same Linux account. Subtracting known absence still doesn't isolate thinking. See G and H.
- **Q4, Q5.** Agree on a viable open option, not on a new universal four-line limit. Try that in his standard against a short question needing a fifth line to explain a consequence. Agree Duet goes before engine work; disagree that we need that engine before trying CSV.

## Positions

**A.** Keep our promises, ship a sensible default, and let the people affected choose differently.  
Same principle in all three; the real differences concern which promises and who can change them.

**B.** Yes. The existing rule sorts documents, not decisions. Add:  
"For a policy with another real use, say who can change it in this implementation without editing its code, what happens by default, and how to see and test the choice."

**C.** Keep the plain table deterministic: measured or known increases, `wait/refuse/warn` where supported. Let kernels select program readings, forecasts and a named `then` decider.  
Close replies per manager; add `allow/ask/finish/stop` only where defined. Models or people may advise outside locks; recheck before committing. Reject unknown replies. Replay one forecast under opposite policies.

**D.** Keep missing = admit with warning, crash/timeout = block (`spec/proc/hook/main.md:80`, :94). Registrar can mark a hook essential; delete it and test both registrations.  
Never silently flip existing registrations. A different installation default requires an explicit migration, not reinterpretation of absence.

**E.** Leave UTC `day`; relabel FIFO as default with an explicit order promise for existing callers. Leave ordinary 5 s grace for now: other specs rely on it (`spec/llm/kernel/main.md:145`); nested kernels already differ (`spec/proc/kernel/main-detail.md:57`).  
Make 300 s settable now by agent owner, caller may shorten; test a slow tool both ways. Anyone can show a second workload, including a designer. Don't demand a second customer.

**F.** Later, with the first branch using it. Pass a defaults file reference by env; overlay shipped, branch, node, permitted call. No implicit upward search.  
Have sibling branches select different files, inspect value and source, remove one override. Never inherit a fresh copy of a shared allowance.

**G.** Agent holds a scoped grant; his keeper stores and prices it from the actual diff, initially one credit per eligible adoption, balance zero. Fork starts at zero; authorized successor retains the remainder, never a copy.  
Commit version and spend once together. Bad change: record, suspend further adoption for review, no automatic refund. Short balance: ask once; silence leaves old version. Shared account means cooperative accounting, not enforcement.

**H.** Measure display, answer, method and optional active intervals. Estimate reading, thinking and answering separately from text, choices and input method; calibrate with feedback.  
First warn on estimated total seconds before delivery, using his budget. Charge the originating asker once, including forwarded items, not the messenger or every item for the whole batch.

**I.** Only offer open when viable and his decision is needed anyway. Otherwise show a short change note: what we chose, why, who can change it and where.  
Let him inspect effective settings and exceptions without reading the design debate. Never treat a recommendation as permission.

**J.** 3: format, keep full paths; rewrite on transfer. New shorthand not yet.  
4: open, test owner starts with two scratch trees and missing-link isolation; live move only for an independent reason.  
5: not yet, keep proc view and `aos-srv ls`. If browsing demand appears, test an optional view against the unchanged one. These are recommendations, not rulings already received.

**K.** First five:

1. **S** Briefs, workflow and structure rule: require chooser, default and proof before escalating.
2. **S** Limit spec: distinguish today's guarantees from proposed choices; this defines what Duet can honestly claim.
3. **S** Duet draft: remove the split, describe evidence, decision and possible excess.
4. **M** CSV decider and simulated grant ledger: prove different winners and safe replay before generalizing.
5. **M** Attention standard and records: try shorter tickable questions and estimated time warnings.

**L.** A common review rule cannot vary within one review, but it implements his existing direction; adopt it openly, not as a new ban on fixed promises.  
Only he can authorize spending his trust. Zero and simulation leave that door shut. No ruling needed now; an actual grant later is unavoidable.

**M.** The strongest objection: every installation becomes a different system, and callers discover its rules only after losing work.  
Keep a dependable default, publish guarantees before calls, and test overrides against those guarantees. If we cannot do that, don't offer the override.
