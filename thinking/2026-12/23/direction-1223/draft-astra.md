Astra's independent first draft (stage 2) on his 12-23 direction: keep the function callers see stable while changing its innards.
(Saved by the host verbatim from astra's reply; astra has no file-writing tool. astra shortened it itself to fit 8 KB.)

# draft-astra

## Q1. The direction in ten lines

1. Unix and aos give us the base; interfaces connect unlike things (768).
2. Declare kernel, proc and agent, then costs, then behaviour (768, 777).
3. Let ordinary programs call agents and people like functions (770).
4. Assess cost before starting; constrain it while running (771).
5. Also let people try first and measure cost and effect afterwards (772).
6. Start with one general agent given the desired result, not the steps (773).
7. Improve success, predictability, consumption and user understanding (773).
8. Grow that function into a tree of agents, people, tools and code (774).
9. Give others a working language-and-system example they can adapt (776).
10. Let an aos program turn loose text into another aos program; inspect both (777-778).

I read "continuous" as sequential, not persistent. RA, LSD, assembly, Lua and the training/writing verb remain guesses. Unlike the notes, 776 leaves building a template maker first open. The "two final things" are unnamed. 761 defines aos-C by its possible output, not a required agent compiler.

## Q2. What fits and what doesn't

Paths under `proto9/`. I checked files, not live behaviour. Repo-wide absences rely on the pack's search.

- **Functions.** `spec/agent/source.md` and `lib/agent/agent.py:144` offer one-shot ask, ending even on timeout without returning usage. Running ask can return a pending ID; messages can share an answer (`spec/agent/main/main.md`). `spec/agent/attention/main.md` has ask/check/listen, expiry and corrections. A Python wrapper should return a result or handle, not always a string.
- **Control.** `spec/claim/main.md` separates forecasts, unknowns and measurements. `spec/impl/std/limit/main.md` excludes forecasts. Keep measured limits; add a separate admission decision. Per-call limits exist, not whole-function budgets. Used readings block only once already over: no hard token ceiling.
- **Measurement.** `spec/agent/tokens.md` counts successful calls, sometimes missing usage. Neither completion nor tokens say what changed. Keep before/after evidence and a task check per attempt. Coupling may be measurable after a change but uncontrollable during it. Distinguish reading, forecasting and enforcing any cost.
- **Optimisation.** `spec/agent/hook.md` supplies events, not experiments. Compare revisions on identical cases: pass fraction, variation on repeats, cost per accepted result, and whether users can predict or explain results. Brevity doesn't prove understanding.
- **Growth.** `spec/proc/kernel/as-kernel.md` gives ownership, not the program tree or call record: two branches can share an agent. Keep the outer contract (`spec/claim/function.md`), version the recipe, record actual calls separately. Allow folding branches into plain code.
- **Starter set.** `src/` has components; `tool/blueprint/README.md` describes Python tree construction and readback. Supply one working caller, sources, managers, checks and a worked substitution. Reading back deployed procs won't recover why a branch exists.
- **Language.** Blueprint is a possible output, not a loose-text reader. Try a reader agent and checker producing reviewable source plus unresolved choices. Missing money conversion means a question or error, not invented prices (758). Charge compilation separately.
- **Debugger.** Blocking `before_tool` changes model input; blocking `before_llm` stops the round; uncallable hooks pass (`spec/agent/hook.md`). None is a breakpoint. Stop the caller before dispatch, inspect arguments, budget and children, then step once. Replay recorded replies without repeating writes.
- **Panel.** `lib/proc/top/aos-top` prints waits, attention items and token totals. Add changes since last sample, remaining allowance, commitments and evidence age. Provider silence isn't zero consumption.

## Q3. This week's smallest experiment

Give one fresh running `src/fsm-text` agent a tiny inline CSV: "Return totals in cents by customer, sorted by name." Include a quoted comma, duplicate customer and refund. Hide expected rows. A Python caller starts it via `kernel exec`, asks, reads `agent tokens -j`, checks parsed rows and records time, questions, answer and verdict before stopping it.

Run three times. Show him failures and cost. Change one thing he chooses: teach the refund rule if wrong, or request rows only if right but verbose. Repeat with fresh agents and one unseen CSV. Keep the original if nothing improves. That's development by measurement (773).

Three steps after:

1. Add a deterministic CSV tool; compare whole-call results including tool cost.
2. Add ambiguous currency, one bounded user question and a pending handle. Try refusing a second question.
3. Give the loose-text reader the request and observed failure. Inspect its replacement subtree, step through it and compare against saved cases.

## Q4. Where experiments fool us

- **Success:** agree on checks before optimisation. Count refusal, timeout, wrong and unjudged separately. Hide held-out cases from the optimiser. Sample subjective agent judgments against his decisions.
- **Uncertainty:** three repeats expose variation, not reliability. Even 30 independent passes leave roughly a 10% upper failure bound at 95% confidence. Repeat inputs for instability; vary them for coverage. Record model, revision and starting context.
- **Attention:** `spec/agent/attention/standard.md` counts code as zero characters! Count interruptions shown, decisions requested and sampled active minutes separately. Overnight waiting isn't eight hours of attention. Budget judging and measuring too.
- **Trees:** give each spend one owner and call ID. Sum unique spends, not parent totals plus children. Parallel elapsed time isn't summed; peaks need simultaneous samples. Reserve shared allowance atomically before siblings start. Shared rounds need an allocation rule.
- **Unknown:** no claim differs from known use of unknown size. Neither means free. A bounded probe reconciles 771 with 772 only where the bound is enforceable. Otherwise disclose possible overshoot.
- **Half done:** stop new work, preserve evidence and staged output, report external writes. Never automatically repeat uncertain writes unless safe. Reserve cleanup capacity.
- **Human:** release scarce slots while waiting. Expire or defer, don't infer consent. Validate answers; corrections can invalidate downstream work. Show what relied on the old answer before rerunning.

## Q5. His rulings

1. **What survives growth?** (a) Same input/output: easy replacement. (b) Same effects allowed and ceilings too: trusted substitution. (c) Approved changes: more freedom. Recommend (b), with (c) for new revisions.
2. **Unknown cost?** (a) Refuse: no exploration. (b) Bounded trial: learn within real limits. (c) Observe only: accept overshoot. Recommend (b), explicit (c) without enforceable limits.
3. **Which improvement wins?** (a) Weighted score: automatic, hides trades. (b) His success and understanding minima, then cheapest: predictable. (c) Show competing versions: costs attention. Recommend (b), use (c) to set thresholds.
4. **Scarce attention unit?** (a) Interruptions: encourages batching. (b) Decisions: encourages delegation. (c) Active minutes: closer to burden but intrusive. Recommend (b), show (a), sample (c).
5. **Who changes programs?** (a) Agent proposes only: inspect every change. (b) Auto-adopt checked changes within contract: faster growth. (c) Optimiser changes checks too: moving goalposts. Recommend (a) first, then (b).
6. **What ships first (776-778)?** (a) Editable complete example: learn by substitution. (b) System maker: settle choices earlier. (c) Both: proves generation but obscures which half failed. Recommend (a), then make (b) reproduce it.
