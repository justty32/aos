Round 1 brief for resource-futures-1222: imagine the resource framework in future scenarios, one topic per ask.

# resource-futures-1222, round 1

**This is a vision study, not a plan.** The user asked to "imagine the future": how the aos resource framework would look in concrete future situations. No implementation steps, no file lists to change, no tests. Write in English. Precedent (C, Unix, plan9, known research) is welcome, kept short.

## Read first (grep, don't read huge files whole)

- The user's words: `thinking/2026-12/22/resource-futures-1222/work/quotes.md` (Chinese; the whole ask).
- The framework as decided today: `thinking/2026-12/22/resource-framework-1222/README.md` and `design.md` sections 1, 2, 5, 6, 7 (cost type = a spec folder with `type.json` and optional ops `.add .sub .merge .compare .scalar .convert`; type names like `llm.tokens/v1`; `.compare` answers less / equal / greater / incomparable; money and time are the hubs, each type writes only its conversion to a hub; prices, exchange rates and "I'm in a hurry" are inputs, ops are pure; ledgers keep raw units; claims in `cost.json`; self-claims vs others' assessments; measurers, a human can be one).
- Background from yesterday (read only, do not edit): `thinking/2026-12/21/resource-framework-1221/survey/` (attention.md, llm-kernel.md, eca-kernel.md, proc-and-agent-usage.md).
- A fact sheet may appear at `thinking/2026-12/22/resource-futures-1222/work/facts.md` (repo facts + prior art). Use it if present; don't wait for it.

## The four topics (each gets its own ask; the ask names which one)

- **T1 the user's attention and understanding.** The user's day: weekday vs holiday, at work, in a meeting, in the toilet, out having fun, tired on the commute. To make the user understand a new concept: assume what concepts they already hold, find the gap from those to the new one, estimate how much focus they have left, measure how well they understand, and know their background.
- **T2 agent uncertainty and rating.** Will an agent fail a task? Predict it from test questions given in advance, or from scores recorded in real use. Rate single agents and whole agent networks (a lead plus workers, a design trio) so that ratings guide future dispatch.
- **T3 cost.** Both T1 and T2 spend agents. Money, tokens, many accounts, many providers, local models (free but slow and shared), kv cache, model latency: the combined picture.
- **T4 code impact.** An agent writes C code. Estimate its impact on a module and on the whole codebase (and the module's own impact on the codebase): safety (too many pointers), tidiness (dead statements or variables), coupling (references to too many others), structural strength (split into functions/modules where it should be; would a new requirement break it, how long would it take to add).

## What to write for your topic (about 6-8 KB, one file)

1. **Scenes.** 3-5 concrete future scenes, each a short story with times, devices, who/what acts, and what the resource framework sees and decides. For T1 cover several of the day situations named above.
2. **Resource types the scenes need.** Name them in the agreed style (`user.attention/v1`, ...). For each: fields and their kind (cumulative, current level, peak, estimate with confidence...), units, who measures (self-claim, other's assessment, a human, a probe), and how `.compare` behaves (when it returns incomparable), and the path to a hub (money or time), or why there is none.
3. **Measured vs estimated.** What can be measured directly, what can only be estimated or predicted, and how an estimate gets corrected later (recorded outcome vs prediction).
4. **Strains on today's design.** Where the decided framework bends or breaks in these scenes (e.g. uncertainty, distributions, per-person types, privacy, time-varying inputs). Say what would have to grow, not how to build it.
5. **Real forks for the user.** At most 3 direction questions with no obvious precedent answer, each with 2-3 options and your pick. Don't ask what precedent settles.

## Rules

- Write only your own file: `thinking/2026-12/22/resource-futures-1222/work/drafts/<you>-r1-<topic>.md` (e.g. `fable-r1-T1.md`). First line: one sentence saying what the file is. Edit nothing else.
- Don't run real-model calls, don't touch the live tree or the install. No tests.
- Reply with just the path and byte size.
