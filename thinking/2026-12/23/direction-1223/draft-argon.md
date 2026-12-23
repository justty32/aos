Argon's independent first draft (stage 2) on his 12-23 direction: proto9 fit, CSV prototype, edge cases, rulings.

# draft-argon

Unverified (pack.md): claim/relation.md, agent/fork.md, src/meweb, tool/lualib/, watch/aos-watch.

## Q1. Direction and ambiguities

1. Layer Unix basics, interfaces, declarations (kernel/proc/agent), costs toward aos-C (q768-769).
2. C/Python calls agents and users as plain functions via one aos lib (q770).
3. Calls add uncertainty, tokens, attention beyond CPU/RAM; any interfaced cost fits (q770-771).
4. Control (check pre-call; cap in-flight) and measure (total, live, effect/unit) (q771-772).
5. Flip coding: ask one general agent first, measure results, then optimise (q769, q773).
6. Optimise success, uncertainty, spend, grasp via prompts, tools, routing, code (q773, q742).
7. Ongoing optimisation is meta-programming: one node grows a tree like Lisp (q774).
8. Start with attention, tokens, success rate in one extensible kit (system+lang) (q775-776).
9. No fixed syntax: an agent network compiles notes/pseudo-code/Lua to aos procs (q758-761, q777).
10. Add a GDB-like debugger and a live active-cost panel (q778).

Ambiguities: garbles RA (q768), 生成助力 (q776), 訓動 p a n 口 (q777) unconfirmed (words.md); notes:107 say builder
or template vs q776 both; q778 "two final things" implicit; q771-772 merges estimate checks and runtime caps.

## Q2. Mapping onto proto9

1. **Agent/user functions.** Has: S agent ask (agent/source.md:49), X agent ask/say, attention ask/listen
(attention/main.md), aos_caller.py. Lacks: public lib -> (rc,out,err,cost). Misfit: ask_once (agent.py:145) runs
in-process (proc=None, no kernel/started hook.md:130, drops usage); aos_caller.py:26 merges stderr.
2. **Pre-call check & cap.** Has: claim/{main,function,risk}.md, limits.json (limit/main.md,
attention/limits.json), proc/ns. Lacks: cost.json, pre-run check, per-call caps. Misfit: limit/main.md:68 bans
estimate blocks; caps bind manager+window+unverified --from (ways.md:74); attention warns; hooks fail open (hook.md:79).
3. **Measure cost & effect.** Has: agent tokens (tokens.md), llm/eca readings, aos_stat*.py, attention cost
(standard.md:60). Lacks: outcome, effect/unit, agent/attention readings (RF4). Misfit: no per-call ledger
(tokens.md:60); llm.tokens/v1 drops cache/turns/ctx and null-poisons on fail/block; attention counts chars, not grasp.
4. **Optimise loop.** Has: goal, hook, tools add, sketches (resource-futures-1222/types.md). Lacks: eval runner,
outcome/rating/grasp types, forecast join, loop. Misfit: claim/main.md:11 bans long form, blocking ranges until
rf-plan S5.
5. **Node into tree.** Has: as-kernel.md, aos-fork, aos-blueprint (tool/blueprint/README.md), aos-lua. Lacks: live
split/wrap keeping outer interface. Misfit: aos-blueprint is uninstalled and static, not Lisp growth (q723, q774).
6. **Starter kit.** Has: src/ (fsm-text, eca-claude, human, kernel, llm, eca-kernel, meweb), blueprints. Lacks:
cohesive kit (kernel, worker, attention, eval, limits, guide; q776). Misfit: manual wiring, no cost.json.
7. **Loose-text compiler.** Has: claim/function.md, cost/concept/. Lacks: agent network, concept errors (q758
be_money), codegen. Misfit: takes/returns allows bare type names without a map (function.md:15).
8. **GDB debugger.** Has: history ls, logs, before_tool/before_llm hooks (hook.md:35,70), ctl pause/cancel. Lacks:
step/inspect CLI, replay. Misfit: blocking before_llm fails the round (hook.md:75), not pauses.
9. **Cost panel.** Has: lib/proc/top/aos-top (status, waits, goal, IN/OUT, --attention, --watch). Lacks: refresh,
rates, money/time, headroom, eca CPU/RAM, subtree sums. Misfit: one-shot dump ignoring typed readings.

## Q3. Week-one CSV prototype and next steps

**Week-one CSV slice (q773; ~200 lines in scratch, no kernel edits):**
- call_agent(src, prompt, max_tok): kernel execs temp agent in scratch kernel (fixing ask_once), checks cost.json,
enforces before_llm cap, diffs agent tokens -j + wall sec -> (rc,out,cost).
- eval_csv.py: 10 messy CSVs + checker (q427), N=5 -> (pass_rate, tokens, USD via aos_stat+llm.price/v1, sec).
- Iterate: v0 raw fsm-text -> v1 add Python CSV tool+rule -> v2 deterministic parser on clean rows + agent on
anomalies (~100% pass, ~0 tokens, readable; q742, q774).

**Next three steps:**
1. **Call lib + budget:** Public Python lib; per-call/tree caps, pre-run cost.json check.
2. **Kit + panel + stepper:** Kernel, worker, eval, attention, live aos-top (rates/money/headroom), hook stepper.
3. **aos-C compiler v0:** Agent network taking pseudo-code (q758, q777), checking claim/concept fit, emitting
source+eval.

## Q4. Edge cases

1. **Judging success:** Checkers fit CSV (q427); open tasks need agent judges (bias, drift, human sampling) or humans
(attention); small sets Goodhart.
2. **Uncertain runs:** 1/1 spans ~0.21-1.00 (95% CI); 80% vs 95% needs ~60-100 runs. Model drift stales scores; side
effects need scratch clones that diverge.
3. **Attention units:** chars/lines (standard.md:60) miss focus depth, stakes, fatigue, grasp; terse jargon cuts
chars while raising load.
4. **Measurement cost:** 20 runs + judge + audit can cost 50x one call; needs breakeven rule (future runs x savings >
eval+rewrite) + observer overhead.
5. **Nested tree costs:** Summing stacked kernels double-counts (claim/main.md:55); children calling shared llm-kernel
under own --from hide spend (ways.md:74). Needs task-id or scoped managers.
6. **Unknown estimate:** New agents lack cost.json or give null. Refusing breaks "run then measure" (q772-773);
allowing freely risks runaway spend. Require runtime cap.
7. **Half-done at cap:** Hard kill wastes spend and leaves dirty state (claim/function.md:29 bars auto-retry unless
idempotent). Needs soft checkpoint + atomic staging.
8. **User as function:** Absent hours (exit 3, attention/main.md:49), stale state, drop/expire, or late correction
(main.md:86). Needs async continuations, timeouts, stale checks.

## Q5. Questions only he can rule

1. **Pre-run check on unknown cost (cost.json absent/null):**
 (a) Refuse unless overridden -> safe, slows "run then measure" (q772-773).
 (b) Allow only with in-flight cap; else refuse -> fast exploration, bounded loss; needs per-call caps.
 (c) Allow and warn -> zero friction, no guard. Rec: (b).
2. **Per-call/tree budgets:**
 (a) Task-id in shared managers (llm-kernel, attention, eca-kernel) -> clean roll-up + shared quotas; new flag.
 (b) Child manager per tree -> fits ways.md:74 now; heavier procs, split pools.
 (c) Wrapper + before_llm hooks -> ships now; hooks fail open (hook.md:79), miss children. Rec: (c) now, then (a).
3. **First build target (q776-778):**
 (a) CSV slice first, then extract kit -> grounds design in real friction.
 (b) Full starter kit (templates, panel, debugger) first -> upfront kit, wrong-shape risk.
 (c) Loose-text compiler first -> demo on unproven base. Rec: (a).
4. **In-flight cap hit mid-task:**
 (a) Hard stop (exit 5/kill), keep folder -> exact bound, wastes work, dirty state.
 (b) Soft wrap-up/checkpoint, then hard kill -> salvages work; adds one knob.
 (c) Pause (sleep), ask parent/user -> no waste; piles procs, spends attention. Rec: (b) loops, (c) opt-in.
5. **First GDB debugger scope (q778):**
 (a) Hook stepper (before_llm/before_tool pause, inspect, step, replay) -> small, fits primitives.
 (b) Full tree time-travel (procs, files, mail) -> true distributed GDB, heavy cost.
 (c) Defer until eval+panel mature -> lean scope, logs/aos-top meanwhile. Rec: (a) after CSV slice+panel.
6. **Confirm words.md garbles (RA q768, 生成助力 q776, 兩個最終的東西 q778):**
 (a) Accept words.md (aoslua, generator/assistant agents, template+compiler) -> proceed as drafted.
 (b) Correct meanings now -> avoids wrong starter pieces. Rec: (a) if close, else one-line fixes.
