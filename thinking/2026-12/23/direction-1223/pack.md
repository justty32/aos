Fact pack for direction-1223, stage 1: pointers to his words, to what proto9 has today, and to earlier threads, for the three designers; facts only, no design.

# Pack

← [README](README.md)｜subject: [aos-direction-1223](../aos-direction-1223.md)

Quotes: `proto9/tool/quotes/quotes get <n>`, or `thinking/quotes/aos-原話/`. Paths are under `proto9/` unless they start with `thinking/`. "Not found" means a grep on 12-23 found none; nothing was run.

## a. His words

The call: 768 layers, declarations first, then cost. 769 all of it prepares aos-C. 770 agent and user calls as ordinary functions; special costs; a Python library. 771 any cost behind an interface; check before, cap during. 772 measure: total, along the way, effect per unit. 773 the CSV example; what to optimise. 774 meta programming; one node grows into a tree; Lisp. 775 first goals: attention, tokens, success rate. 776 a starter template others extend. 777 order of building; an agent network that eats loose text. 778 GDB-like tool, cost panel.

Earlier, same themes:

| Theme | Quotes |
|---|---|
| aos-C | 385 (C, gcc, gdb come last; an agent as a function loses the sequential, deterministic view), 725 (toolchain: a Python lib, or natural language compiled to an agent network; usage history as source), 758-762 (text files that converters turn into something aos can exec; everyone assembles their own C; the five basics are optional), 237 (a spec is like a `.h`) |
| Meta programming, success | 426 (an agent is a compiler that may fail), 427 (success rate only exists against a checkable standard), 722 (state difference = effect of the proc, not only cost; run several times and count), 742 (end goal: distil the LLM into understandable, controllable, cheap programs) |
| Cost | 502 (cost = difference of two states), 749 (cost and stat interfaces), 755-756 (compare, scalar, convert; converge on money and time; judge before running, or measure during, or book after) |
| Attention | 559-560 (his attention and time are limited, so they are a cost), 585 (making him choose costs attention), 724 (stacked kernels for tokens, attention), 748 (requests for attention pass through a kernel first), 763 (three headline results: user, tokens, self-growing agents) |
| Growing, Lisp | 723 (expand and fold, like Lisp, addressed by paths), 744 (why folders and not Lisp or Python objects) |

## b. What exists

| Element | Today | Where |
|---|---|---|
| Agent as a function | `S agent ask` starts a temporary agent, answers on stdout, ends it. In-process: no proc, no kernel over it, and the caller gets text and exit code, not usage | `spec/agent/source.md` "One-shot agent ask"; `lib/agent/agent.py` `ask_once` |
| Asking a running agent | `X agent ask`, `say`, `listen`; exit 3 = accepted, not finished | `spec/agent/main/main.md` |
| User as a function | the user node is an agent source; `attention ask`, `notify`, a queue, batches, answers sent back; page `meweb` | `src/human`, `src/meweb`, `spec/agent/attention/`, `lib/agent/attention/` |
| Callable from Python | internal modules only: `run_capture`, `req_capture`, `capture`. No public library | `lib/base/req/aos_caller.py`, `aos_req.py` |
| Declaring a function | claim: `takes`, `returns`, `touches`, `cost`, `risks`, `traits.idempotent` | `spec/claim/` (function, risk, relation, write) |
| Cost types | types with operations, concepts (comparable, scalar, be-money...), money, time, tokens and price, eca load and scope | `spec/cost/`, `spec/llm/costs/`, `spec/agent/eca/kernel/costs/`; `lib/base/aos_stat*.py` |
| Check before a run | claims can be written, but no `cost.json` exists in proto9 and only tests use `aos_stat_claim.py` | `spec/claim/main.md`; `test/misc/p-claim.sh` |
| Cap during a run | `limits.json`: wait, refuse (exit 5), warn. In the llm kernel (running, calls, in, out, sec, stdin), the eca-kernel and attention (shipped rows all `warn`). `mem`, `cpu` through a namespace | `spec/impl/std/limit/`; `llmklimit.py`, `ecaklimit.py`, `lib/agent/attention/limits.json`; `spec/proc/ns/` |
| Measure | `X agent tokens` (last, total), `llm tokens` and ledger, `llm readings`, `eca-kernel readings` (snapshots to diff) | `spec/agent/tokens.md`, `spec/llm/kernel/tokens.md`, `spec/cost/type/stat.md` |
| Success rate, effect, understandability | not found in spec or lib; only named as future types | `thinking/2026-12/22/resource-futures-1222/types.md` T1, T2 |
| Optimise loop | not found. Parts: goal (reminds until done), hooks, tools added to a running agent | `spec/agent/goal/`, `hook.md` |
| One node into a tree | an agent can also be a kernel with child agents; `aos-fork` copies an fsm agent (eca needs `--recap`) | `spec/proc/kernel/as-kernel.md`, `spec/agent/fork.md` |
| Tree as text | `aos-blueprint` show, build, destroy, read, from a Python file; `aos-lua` writes folders from lua tables. Both run from the repo, not installed | `tool/blueprint/`, `blueprints/example/`, `tool/lualib/` |
| Templates | source folders: fsm-text, fsm-image(-gen), eca-claude, eca-butler, eca-translator, human, kernel, llm, meweb, eca-kernel | `src/` |
| Loose text to an aos program | not found | |
| Debugger | not found as such. Near: history, proc logs, `before_tool` and `before_llm` blocking hooks, `aos-top` | `spec/agent/hook.md` |
| Cost panel | `aos-top`: status, waits, goal, held, tokens in and out, `--attention`; a one-time print, no money. `aos-watch` keeps services up, not costs | `lib/proc/top/aos-top`, `lib/proc/watch/aos-watch` |
| Does X fit its spec | decl checks and the `test/fit` run | `spec/base/decl.md`, `test/fit/` |

## Where the notes and proto9 pull apart

1. He wants the cost looked at before a run and refused if too high (771). The limit spec says "Block using measured numbers, not estimated future usage" (`spec/impl/std/limit/main.md`, "Judging"), and nothing reads claims.
2. Caps belong to a manager and a time window (now, call, day, run, total), counted per caller name. None is per function call or per task tree. The llm kernel spec itself does not require enforcement (`tokens.md`); the standard one does it.
3. The one-shot ask is the closest thing to his function, yet it is outside the kernel and drops its usage.
4. He says any cost is manageable; a manager limits only the readings it measures itself. Others go through a hook, and a hook that cannot be called lets the call pass (`limit/ways.md`).
5. Judging "asks no model" (`limit/main.md`). He wanted that loosened on 12-22: rf-plan step S7, not done.

## c. Earlier threads

- `thinking/2026-12/22/rf-talk-1222/`: his talk on functions, flow, errors, risk, concurrency. `function.md` (an agent, a person, a kernel are all functions; how attributes combine; a function grows from a file into a folder) and `flow.md` are the nearest to this direction. `proposals.md` is not his ruling.
- `thinking/2026-12/22/rf-plan-1222/`: ten steps; S1-S4 done, S5 (values with ranges) and S6 (judgments) can start when he says; S8, S9 change behaviour.
- `thinking/2026-12/22/resource-futures-1222/`: ratings, attention, C code impact; eight rulings, among them: ratings come with ranges, work no test can check gets an agent judge sampled against him.
- `thinking/2026-12/21/resource-framework-1221/`, `22/resource-framework-1222/`: the cost and stat design. `22/cost-step1..3-1222`: built.
- `thinking/2026-12/22/agent-ops-1222/`: top, watch, fork.
- `thinking/2026-12/17/old-ideas-1217/`: 01 row 1 (a grown network, optimising the optimiser), 02 row 6 (growing development), 03 row 3 (aos's own C, gcc, gdb), 04 (repeat runs; measuring costs too).
- `thinking/2026-12/17/user-attention-1217/02-資源與讀數.md`: units of attention. `17/template-portable-1217/`: blueprints.
- Progress: `resource-framework` (step 4, attention costs, waits for his word), `agent-top`, `watchdog`, `agent-fork` (code handed in; each has live or eca steps left).

## d. The "？" words

All in [words.md](words.md), with reasons. The ones that change meaning: 持續性 = 時序性 (sequential); 組合拳 = 組合語言 (assembly); aos 函數 = aos 樹 (tree); VLOA = Lua; the two missing things = template and language.
