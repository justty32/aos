Design brief for rf-plan-1222: turn the user's rf-talk-1222 rulings into an ordered plan of small steps; for fable, astra and argon.

# Brief: plan the rf-talk rulings

You are designing and planning, not writing code or specs. English, plain, short. The user decides direction. Where C, Unix, plan9, JSON Schema or other clear precedent answers a question, decide by it and say which precedent. Where no precedent answers it, name it as a direction question with 2-3 options and their consequences, recommended first; do not pick for him.

## Read first

1. `thinking/2026-12/22/rf-talk-1222/README.md` ("他定的" = rulings; "他的話" = his words). Also `proposals.md`, `think.md`, `risk.md`, `function.md`, `variable.md`, `reference.md`, `next.md` (topics not yet discussed; do not decide them, only say which steps would wait on them).
2. `thinking/2026-12/22/rf-plan-1222/work/facts.md`: every ruling mapped to proto9 today, with file:line. Trust it; open the cited lines if you need more.
3. Shipped so far: `proto9/spec/cost/` (step 1), `proto9/spec/llm/costs/` (step 2). The plan they come from: `thinking/2026-12/22/resource-framework-1222/plan.md` (steps 3-5). Step 3 (eca readings + fixing the `cost.time/v1` `sec` merge hole) is being designed right now by line cost-step3-1222 with the rulings as premises: do not redesign step 3; only say if your plan needs something from it or changes it.

## What the user has ruled (do not reopen)

Concepts vs types (a type manifests concepts; both are specs with decl). Formal concepts (may carry extra keys; may expand/collapse) go in base; semantic ones (comparable, addable, quantity) stay per domain. "Changeable" = keys/shape change and values change over time. Quantity is one kind of final concept, ending in time and money; other kinds exist ("readable", a description). Composites are not one number. Relations: both claimed and measured, kept separately. Compare escalates formula -> agent -> user when the lower layer cannot decide. `ask_agent()` may be called inside an algorithm; the caller bears the risk; so `impl/std/limit/main.md:63` "Ask no model" is to be relaxed (he called it a detail). Acceptable risk can be set by the bearer, the calling algorithm, or the kernel (all three). Function = C model (a stack, inputs, run, read outputs, may touch outside things); what it takes and returns goes in the claim file, optional. Variable = an object; C address arithmetic becomes path walking `pos/N/M`; a local is `proc/func/var1`. Variables kept inside JSON or expanded into files: "detail, handle it yourselves". Section A-F of think.md: "feels right" (overall, not item by item).

## What we need from you

A plan of small ordered steps. Each step: what it adds (spec pages, lib, tests), files touched, what it must not change, tests, what it depends on (earlier steps, cost-step3, user rulings still open). Mark each step "doc only" or "behaviour". Prefer steps that change no existing behaviour first (as step 1 did). Keep human docs <= 8 KB.

Cover at least:

1. Formal concepts in base: one page (or folder) stating open objects (extra keys: ignore if unknown, pass through when relaying, lost when merging), owner-prefixed key names, short form vs long form with a main key (reuse `"."` from `.aosm`?), which tables stay strict (`limits.json`, ns, `type.json`) and why. Where exactly in base, and the spec-order consequence (base mentions nothing later).
2. Splitting `cost/type` into small concepts (comparable, addable/subtractable, scalar, reaches money/time). Does each become its own spec folder with a decl? How does a type show it fits (no self-declaration in aos)? Does this change step-1 files' meaning (if so, new version per precedent)?
3. Expandable stat values: relax "value is flat" so a field may be an object with a main key; old flat values stay valid (collapsed form). Which ops read only the main key. Effect on `aos_stat.py` (full; new module) and on steps 3/4.
4. Judgments (agent/human compare): a judgment record (who, when, which version of subject and judge, inputs seen, answer), stored and reused, expiry; how decl checks "a valid judgment exists" within its 2 s; the escalate signal vs `incomparable`; exit 3 for "not yet"; the self-deadlock (llm kernel asking an agent that needs the same llm kernel).
5. Relaxing limit Judging: exact replacement wording direction (formula layer stays deterministic; an algorithm may call ask_agent and must record it and bear risk).
6. Risk: where it lives (an expansion of a cost? a claim key?), three levels by recoverability, irreversible = gate not price, propagation up the call chain, combining settings from bearer/algorithm/kernel (strictest wins like cgroup?).
7. Functions: optional `takes`/`returns` in `cost.json` (point to a spec address? JSON Schema like tooldef `inputSchema`?), plus "touches outside" (read/write) and "holds" (stack size). Key names: decide by precedent where possible.
8. Relations in claims (claimed) and in measurer output (measured): minimal shape.
9. Variables and references: one walker over folders and JSON keys; references by place / by copy / by name; relative-to rule. Is this a spec page now or later?
10. Order: what must wait for next.md topics (concurrency, cleanup, errors, flow), for step 3, step 4, step 5.

## Format

Round 1: your own draft, <= 8 KB. Round 2: reply point by point to the other's draft, <= 4 KB. Argon: one short review (<= 3 KB) of both, at the end.
