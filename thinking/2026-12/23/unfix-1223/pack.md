Fact pack for unfix-1223, stage 1: what he said, where aos fixes a policy today, how our own process produced it, and what the CSV trial offers; facts and pointers only, for the three designers.

# Pack

← [README](README.md)

Collected by reading, 12-23 ~11:30, from the working tree (kernel and eca files are being edited by other lines). Nothing was run. The fact sheets hold the tables; ids: A4 = row 4 of [facts/a](facts/a-limit-cost-llm.md) (limit, cost, llm), B = [kernel, proc, base](facts/b-kernel-proc.md), C = [agent, attention, eca](facts/c-agent.md), D = [shipped defaults, inheritance](facts/d-defaults.md), E = [process, his words, what he answered](facts/e-process.md), F = [CSV trial](facts/f-csv-trial.md). In the tables P = policy, F = format, S = safety; the collectors' marks are opinions, argue with them. 121 rows in all, not all of them faults.

## 1. His words that pull each way

Free: the 12-23 words in your request; §160 「額度這塊先只記不擋…可以加上hook機制，要擋的話自己設」; §57 「預設甲。但可以在.aosm中設置。這種東西可以通用於很多領域」; §173 「timeout這塊我希望可以設置，預設3秒」; §389 「我其實會希望自由概念貫穿一切…代價就是有些規範要求你必須全部遵循的時候，你最好有自知之名，不要在那邊宣稱你有」; §758 「aos的基礎就是千變萬化隨心所欲，只要符合界面那就啥都可以」.

The other way: §756, one breath, both sides: 「目前我們的spec格式只定義了最基礎最簡單的requires，但這太自由了。kernel或一些其他想要用的人不太方便用。所以spec格式這塊，也可以再去疊更嚴格一些的格式」, then 「換算匯率就自由一點，反正如果不服氣，那就自己弄自己的」「成本這塊就隨意，因爲kernel可能是判斷後選擇是否讓他跑」. §164 「有需要的話再去提供…以後再說」. §233 「着實有些複雜…雖然效能會有損失，但是簡單」. §457 「資訊量*理解難易度，你得幫我控管」. He often takes a recommendation whole (「都按推薦」). On asking the obvious: 「改意思這種東西他媽的還好意思問我，媽的蠢問題」.

## 2. What the specs already say

- `spec/impl/std/readme.md:7`: "Decisions about limits, costs, models, and order belong to the implementation." `spec/impl/std/limit/readme.md:11`: "The specs require none of this."
- So on paper the limit rules bind only "our" implementation. In practice it is the only one, and its tables are closed sets in code: `lib/llm/kernel/llmklimit.py:11-14` (readings, windows, actions), `lib/agent/attention/attention_limit.py:14-17` (a second copy of the logic), plus `lib/base/aos_limit.py`.
- `spec/impl/std/limit/main.md:69`: "Block using measured numbers and increases known beforehand, not estimated future usage." :63: "Ask no model and use no randomness". :56 `then` = wait, refuse, warn. :68 a used reading may not wait. `ways.md` gives hooks and a cost interface as advice; "A reading supplied by a program" exists there but no manager reads one.
- Hooks: a blocking hook can only say no (A2); if its program is gone the action goes through (B10), if it crashes or times out the action is blocked (B11). Neither can be chosen.
- Good examples to copy are at the foot of each sheet: watchdog timing (named defaults, a policy file over them), attention `standard.json` (laid over the shipped one key by key), `$AOS_SRV`.

## 3. Fixings met most often

A1 FIFO; A4-A5 closed readings and actions; A8-A9 no retry, no deadline for a waiting call; A15 UTC day; A18 forecasts never block. B1 kill after 5 s (a spec "must"); B4 kernel stop kills all, start wakes all; B10-B11 hook failure; B14 webchat synchronous only. C1/D1 every tool call cut at 300 s, "this cannot be changed"; C2 no cap on rounds; C3 a failed round merges into the next message; C5 queue order "Fixed rules, no model"; C6 attention readings are counts and sizes only; C7 one fixed danger list the user must confirm. D2 the shipped eca skips permissions; D4 vendor models in two sources; D14-D16 behaviour fixed in system texts.

**Inheritance (D, own section).** Down a tree of kernels only environment variables flow (`kernel exec --env`, fixed at start). Per-node files are not seen by children; no ancestor's `as/` or metatable is read. So today a choice made at the top cannot reach the tree below it, except by env.

## 4. Trust, his time, success today

- No notion of success, trust, approval or adoption in `lib/agent` or `spec/agent` (word search, C). The one related thing: `answer --recommended`, and the ledger does not record that it was used.
- His time: only wall clock from shown to answered, includes being away, a whole batch stamped at once, not limitable (C, "five questions"). Reading, thinking and answering are not told apart. `level` is claimed by the asker.
- At an attention limit: refuse or warn; `wait` is treated as refuse; the shipped table only warns.
- The question format: an item `decide` needs 2 to 4 options, each with key, text, then, **and a `recommend` that is one of the keys** (`spec/agent/attention/standard.md`). Answers in free text exist.
- Duet's report (ran it with a fake model, `~/aos/peer/duet/peer/repo/duet/reports/2026-12-23/cost/`): a claimed cost of a million dollars starts anyway, nobody reads claims; one call can pass a cap by any amount; a hook on money works from outside; a deleted hook silently ends the limit; an agent stopped by a cap can go on after the cap is raised. Its draft splits "cost" (want to pay less) from "effect" (want more), says the job decides which is which, and was written before he ruled that no split is needed. Its six facts per cost: unit, kind, conversion, who measures, what is known before, can it be stopped and with what overshoot.

## 5. The five follow-ups to cover (`direction-1223/rulings.md`, end)

(i) limit spec: forecasts, unstoppable costs, cap reached, all settable, each kernel picks. (ii) user trust as a cost: how it is granted, spent, asked for. (iii) attention: measure read, think, answer; the question format into the attention standard. (iv) Duet's draft follows these. (v) order: CSV trial, starter set, loose-text network.

## 6. How we ask

20 questions reached him from four lines today (E, section 2). "Each kernel or caller decides" was an option in 1; "both, with a default" in 0; designers recommended leaving it open in 0. On direction-1223 four of seven answers were "do not fix". Every request to the designers ends with options and "your recommendation"; none asks whether the thing can be left open. `forks.md` of that line lists freedom as a drawback: "free, but callers meet different rules in different places".

## 7. The CSV trial

Runs (`thinking/2026-12/23/csv-trial-1223/`). One JSON line per call: source, model, tools, version labels, outcome, seconds, model calls, tokens, check result (`agentcall.py:123`). Policy fixed in code: keep the new version when it passes more seen cases and no fewer unseen, or passes the same and saves 10% tokens (`table.py:142-161`); start gate (`trial.py:121`); cap on model calls per agent as a limit row, then refuse (`agentcall.py:55`). Caps are flags with defaults. No plug for a decider on the command line; in code, `check=` and `caller=` are.

## Not read

Most `lib/llm/kernel` code beyond the named files, webchat code, `spec/base` beyond grep, eca screen and a2a, `tool/`, tests. `wf/NORMS.md`, named in this line's order, does not exist; size rules are in `wf/STRUCTURE/02-結構整理原則.md`.
